from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from ..extensions import db
from ..models import Book, Category
from ..utils import admin_required

categories_bp = Blueprint("categories", __name__)


@categories_bp.get("")
@jwt_required()
def list_categories():
    keyword = (request.args.get("keyword") or "").strip()
    library_id = (request.args.get("library_id") or "").strip()
    query = Category.query
    if keyword:
        query = query.filter(Category.name.ilike(f"%{keyword}%"))

    join_condition = Book.category_id == Category.id
    if library_id:
        try:
            library_id_val = int(library_id)
            join_condition = (Book.category_id == Category.id) & (
                Book.library_id == library_id_val
            )
        except ValueError:
            return jsonify({"message": "library_id 不合法"}), 400

    rows_query = (
        query.outerjoin(Book, join_condition)
        .with_entities(
            Category.id,
            Category.name,
            Category.created_at,
            func.count(Book.id).label("book_count"),
        )
        .group_by(Category.id, Category.name, Category.created_at)
    )
    # 指定馆区时，仅返回该馆区下实际有图书的分类，避免馆区间相互干扰
    if library_id:
        rows_query = rows_query.having(func.count(Book.id) > 0)

    rows = rows_query.order_by(Category.name.asc()).all()
    return jsonify(
        [
            {
                "id": row.id,
                "name": row.name,
                "book_count": row.book_count,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ]
    )


@categories_bp.post("")
@admin_required
def create_category():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"message": "分类名不能为空"}), 400
    if Category.query.filter(func.lower(Category.name) == name.lower()).first():
        return jsonify({"message": "分类已存在"}), 400

    item = Category(name=name)
    db.session.add(item)
    db.session.commit()
    return jsonify({"id": item.id, "name": item.name}), 201


@categories_bp.put("/<int:category_id>")
@admin_required
def update_category(category_id: int):
    item = Category.query.get_or_404(category_id)
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"message": "分类名不能为空"}), 400

    duplicate = Category.query.filter(
        func.lower(Category.name) == name.lower(), Category.id != category_id
    ).first()
    if duplicate:
        return jsonify({"message": "分类已存在"}), 400

    item.name = name
    db.session.commit()
    return jsonify({"id": item.id, "name": item.name})


@categories_bp.delete("/<int:category_id>")
@admin_required
def delete_category(category_id: int):
    item = Category.query.get_or_404(category_id)

    related_books = Book.query.filter_by(category_id=item.id).count()
    if related_books > 0:
        return jsonify({"message": f"该分类下还有 {related_books} 本图书，不能删除"}), 400

    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "删除成功"})
