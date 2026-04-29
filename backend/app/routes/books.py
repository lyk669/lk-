import os
import uuid
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from werkzeug.utils import secure_filename
from ..extensions import db
from ..models import AuditLog, Book, Category
from ..schemas import BookSchema
from ..utils import admin_required, current_user
from ..reservation_notify import auto_notify_when_in_stock

books_bp = Blueprint("books", __name__)
book_schema = BookSchema()
books_schema = BookSchema(many=True)


@books_bp.get("")
@jwt_required()
def list_books():
    keyword = request.args.get("keyword", "").strip()
    category_name = request.args.get("category", "").strip()
    category_keyword = request.args.get("category_keyword", "").strip()
    isbn = request.args.get("isbn", "").strip()
    only_available = (request.args.get("only_available", "0") or "0").strip() in (
        "1",
        "true",
        "True",
    )
    min_available = request.args.get("min_available", "").strip()
    library_id = request.args.get("library_id", "").strip()
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    query = Book.query
    if library_id:
        try:
            query = query.filter(Book.library_id == int(library_id))
        except ValueError:
            return jsonify({"message": "library_id 不合法"}), 400
    if keyword:
        keyword_like = f"%{keyword}%"
        query = query.filter(
            or_(
                Book.title.ilike(keyword_like),
                Book.author.ilike(keyword_like),
                Book.isbn.ilike(keyword_like),
            )
        )
    if isbn:
        query = query.filter(Book.isbn.ilike(f"%{isbn}%"))
    if category_name:
        query = query.join(Category).filter(Category.name == category_name)
    elif category_keyword:
        query = query.join(Category).filter(Category.name.ilike(f"%{category_keyword}%"))
    if only_available:
        query = query.filter(Book.available_copies > 0)
    if min_available:
        try:
            query = query.filter(Book.available_copies >= int(min_available))
        except ValueError:
            return jsonify({"message": "min_available 不合法"}), 400

    pagination = query.order_by(Book.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    return jsonify(
        {
            "items": books_schema.dump(pagination.items),
            "total": pagination.total,
            "page": pagination.page,
            "pages": pagination.pages,
        }
    )


@books_bp.post("")
@admin_required
def create_book():
    data = request.get_json() or {}
    required_fields = ["title", "author", "isbn", "total_copies", "library_id"]
    if any(field not in data for field in required_fields):
        return jsonify({"message": "缺少必填字段"}), 400

    if Book.query.filter_by(isbn=data["isbn"]).first():
        return jsonify({"message": "ISBN 已存在"}), 400

    category = None
    if data.get("category"):
        category = Category.query.filter_by(name=data["category"]).first()
        if not category:
            category = Category(name=data["category"])
            db.session.add(category)
            db.session.flush()

    total_copies = max(1, int(data["total_copies"]))
    try:
        library_id = int(data["library_id"])
    except (TypeError, ValueError):
        return jsonify({"message": "library_id 不合法"}), 400
    book = Book(
        title=data["title"],
        author=data["author"],
        isbn=data["isbn"],
        publisher=data.get("publisher"),
        publish_year=data.get("publish_year"),
        description=data.get("description"),
        shelf_location=(data.get("shelf_location") or "").strip() or None,
        total_copies=total_copies,
        available_copies=total_copies,
        category_id=category.id if category else None,
        library_id=library_id,
    )
    db.session.add(book)
    db.session.flush()
    db.session.add(
        AuditLog(
            actor_id=current_user().id,
            action="CREATE_BOOK",
            target_type="book",
            target_id=book.id,
            details=f"创建图书：{book.title}",
        )
    )
    db.session.commit()
    return jsonify(book_schema.dump(book)), 201


@books_bp.put("/<int:book_id>")
@admin_required
def update_book(book_id: int):
    book = Book.query.get_or_404(book_id)
    data = request.get_json() or {}

    for field in ["title", "author", "publisher", "publish_year", "description"]:
        if field in data:
            setattr(book, field, data[field])
    if "shelf_location" in data:
        book.shelf_location = (data.get("shelf_location") or "").strip() or None

    if "total_copies" in data:
        new_total = max(1, int(data["total_copies"]))
        diff = new_total - book.total_copies
        book.total_copies = new_total
        book.available_copies = max(0, book.available_copies + diff)

    if "category" in data:
        category_name = data["category"]
        category = Category.query.filter_by(name=category_name).first()
        if not category:
            category = Category(name=category_name)
            db.session.add(category)
            db.session.flush()
        book.category_id = category.id

    if "library_id" in data:
        try:
            book.library_id = int(data["library_id"])
        except (TypeError, ValueError):
            return jsonify({"message": "library_id 不合法"}), 400

    db.session.add(
        AuditLog(
            actor_id=current_user().id,
            action="UPDATE_BOOK",
            target_type="book",
            target_id=book.id,
            details=f"更新图书：{book.title}",
        )
    )
    db.session.commit()
    return jsonify(book_schema.dump(book))


@books_bp.delete("/<int:book_id>")
@admin_required
def delete_book(book_id: int):
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    return jsonify({"message": "删除成功"})


@books_bp.post("/<int:book_id>/stock-adjust")
@admin_required
def adjust_stock(book_id: int):
    book = Book.query.get_or_404(book_id)
    data = request.get_json() or {}
    try:
        delta = int(data.get("delta", 0))
    except (TypeError, ValueError):
        return jsonify({"message": "delta 必须是整数"}), 400
    if delta == 0:
        return jsonify({"message": "调整值不能为 0"}), 400

    new_total = book.total_copies + delta
    if new_total < 1:
        return jsonify({"message": "库存总数不能小于 1"}), 400
    borrowed_count = max(0, book.total_copies - book.available_copies)
    if new_total < borrowed_count:
        return jsonify({"message": "调整后库存不足以覆盖已借出数量"}), 400

    book.total_copies = new_total
    book.available_copies = max(0, new_total - borrowed_count)
    auto_notified = auto_notify_when_in_stock(book) if delta > 0 else 0
    db.session.add(
        AuditLog(
            actor_id=current_user().id,
            action="ADJUST_STOCK",
            target_type="book",
            target_id=book.id,
            details=f"库存调整 {delta:+d}，现库存 {book.total_copies}",
        )
    )
    db.session.commit()
    payload = book_schema.dump(book)
    if auto_notified:
        payload["auto_notified_reservations"] = auto_notified
    return jsonify(payload)


@books_bp.post("/<int:book_id>/cover")
@admin_required
def upload_cover(book_id: int):
    book = Book.query.get_or_404(book_id)
    file = request.files.get("file")
    if not file:
        return jsonify({"message": "请上传文件"}), 400

    original_name = secure_filename(file.filename or "")
    if not original_name:
        return jsonify({"message": "文件名无效"}), 400

    extension = os.path.splitext(original_name)[1].lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
        return jsonify({"message": "仅支持 jpg/jpeg/png/webp"}), 400

    filename = f"covers/{uuid.uuid4().hex}{extension}"
    upload_root = os.path.join(current_app.root_path, "..", "uploads")
    save_path = os.path.join(upload_root, filename)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    file.save(save_path)

    book.cover_url = f"/uploads/{filename}"
    db.session.add(
        AuditLog(
            actor_id=current_user().id,
            action="UPLOAD_COVER",
            target_type="book",
            target_id=book.id,
            details=f"上传封面：{book.title}",
        )
    )
    db.session.commit()
    return jsonify({"message": "封面上传成功", "cover_url": book.cover_url})
