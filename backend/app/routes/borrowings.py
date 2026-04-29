from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from ..extensions import db
from ..models import AuditLog, Book, Borrowing, Reservation, User, SystemSetting
from ..schemas import BorrowingSchema
from ..utils import current_user
from ..reservation_notify import auto_notify_when_in_stock

borrowings_bp = Blueprint("borrowings", __name__)
borrowings_schema = BorrowingSchema(many=True)


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _get_setting_int(key: str, default: int, library_id: int | None = None, min_value: int = 0) -> int:
    keys = []
    if library_id is not None:
        keys.append(f"{key}@library:{library_id}")
    keys.append(key)
    for item_key in keys:
        setting = SystemSetting.query.filter_by(key=item_key).first()
        if not setting:
            continue
        try:
            return max(min_value, int(str(setting.value).strip()))
        except (TypeError, ValueError):
            continue
    return default


def _calc_overdue_penalty(
    due_at: datetime, now: datetime, library_id: int | None = None
) -> tuple[int, int]:
    due_at_utc = _to_utc(due_at)
    now_utc = _to_utc(now) or datetime.now(timezone.utc)
    if not due_at_utc or now_utc <= due_at_utc:
        return 0, 0
    delta = now_utc - due_at_utc
    overdue_days = delta.days
    if delta.seconds > 0:
        overdue_days += 1
    overdue_days = max(1, overdue_days)
    points_per_day = _get_setting_int(
        "fine_points_per_day", 2, library_id=library_id, min_value=0
    )
    penalty_points = min(30, overdue_days * points_per_day)
    return overdue_days, penalty_points


@borrowings_bp.get("")
@jwt_required()
def list_borrowings():
    user = current_user()
    library_id = (request.args.get("library_id") or "").strip()
    keyword = (request.args.get("keyword") or "").strip()
    user_id = (request.args.get("user_id") or "").strip()
    student_only = (request.args.get("student_only", "1") or "1").strip() in (
        "1",
        "true",
        "True",
    )
    query = Borrowing.query.join(Book, Borrowing.book_id == Book.id)
    if library_id:
        try:
            query = query.filter(Book.library_id == int(library_id))
        except ValueError:
            return jsonify({"message": "library_id 不合法"}), 400

    if user.role == "admin":
        query = query.join(User, Borrowing.user_id == User.id)
        if student_only:
            query = query.filter(User.role == "student")
        if user_id:
            try:
                query = query.filter(Borrowing.user_id == int(user_id))
            except ValueError:
                return jsonify({"message": "user_id 不合法"}), 400
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                or_(User.username.ilike(like), User.full_name.ilike(like))
            )
        items = query.order_by(Borrowing.created_at.desc()).all()
    else:
        items = query.filter(Borrowing.user_id == user.id).order_by(Borrowing.created_at.desc()).all()
    return jsonify(borrowings_schema.dump(items))


@borrowings_bp.post("/borrow")
@jwt_required()
def borrow_book():
    user = current_user()
    if user.role == "admin":
        return jsonify({"message": "管理员不可执行借阅操作"}), 403
    if not user.can_borrow:
        return jsonify({"message": "当前账号借阅权限已关闭"}), 403

    data = request.get_json() or {}
    book_id = data.get("book_id")
    if not book_id:
        return jsonify({"message": "book_id 必填"}), 400

    book = Book.query.get_or_404(book_id)
    max_borrow_count = _get_setting_int(
        "max_borrow_count", 5, library_id=book.library_id, min_value=1
    )
    if max_borrow_count:
        active_count = (
            Borrowing.query.join(Book, Borrowing.book_id == Book.id)
            .filter(
                Borrowing.user_id == user.id,
                Borrowing.status.in_(["borrowed", "overdue"]),
                Borrowing.returned_at.is_(None),
                Book.library_id == book.library_id,
            )
            .count()
        )
        if active_count >= max_borrow_count:
            return (
                jsonify(
                    {
                        "message": f"你在当前馆区已借 {active_count} 本，已达到上限（最多 {max_borrow_count} 本），请先归还后再借",
                    }
                ),
                400,
            )
    if book.available_copies <= 0:
        existing = Reservation.query.filter_by(user_id=user.id, book_id=book.id).first()
        if existing:
            return jsonify({"message": "库存不足，你已在预约队列"}), 400

        active_borrowings = Borrowing.query.filter(
            Borrowing.book_id == book.id,
            Borrowing.status.in_(["borrowed", "overdue"]),
            Borrowing.returned_at.is_(None),
        ).all()
        estimate_message = ""
        if active_borrowings:
            due_list = [x.due_at for x in active_borrowings if x.due_at]
            if due_list:
                earliest_due_at = min(due_list)
                earliest_count = sum(1 for x in active_borrowings if x.due_at == earliest_due_at)
                estimate_message = (
                    f"，预计最早 {earliest_due_at.strftime('%Y-%m-%d %H:%M:%S')} 可归还约 {earliest_count} 本"
                )

        reservation = Reservation(user_id=user.id, book_id=book.id)
        db.session.add(reservation)
        db.session.commit()
        return (
            jsonify(
                {
                    "message": f"库存不足，已加入预约队列{estimate_message}",
                }
            ),
            202,
        )

    book.available_copies -= 1
    # 若学生已处于该书的“预约成功/已通知”队列，借阅成功后自动标记该预约完成。
    matched_reservation = (
        Reservation.query.filter(
            Reservation.user_id == user.id,
            Reservation.book_id == book.id,
            Reservation.status.in_(["approved", "notified"]),
        )
        .order_by(Reservation.created_at.asc())
        .first()
    )
    if matched_reservation:
        matched_reservation.status = "fulfilled"

    borrow_days = _get_setting_int("borrow_days", 10, library_id=book.library_id, min_value=1)
    borrowing = Borrowing(
        user_id=user.id,
        book_id=book.id,
        due_at=datetime.now(timezone.utc) + timedelta(days=borrow_days),
    )
    db.session.add(borrowing)
    db.session.add(
        AuditLog(
            actor_id=user.id,
            action="BORROW_BOOK",
            target_type="book",
            target_id=book.id,
            details=f"借阅图书：{book.title}",
        )
    )
    db.session.commit()
    return jsonify({"message": "借阅成功", "borrowing_id": borrowing.id}), 201


@borrowings_bp.post("/<int:borrowing_id>/return")
@jwt_required()
def return_book(borrowing_id: int):
    user = current_user()
    borrowing = Borrowing.query.get_or_404(borrowing_id)
    if user.role != "admin" and borrowing.user_id != user.id:
        return jsonify({"message": "无权操作"}), 403

    if borrowing.status == "returned":
        return jsonify({"message": "该记录已归还"}), 400

    now = datetime.now(timezone.utc)
    borrowing.returned_at = now
    borrowing.status = "returned"
    book = borrowing.book
    book.available_copies += 1
    penalty_message = None

    if not borrowing.overdue_penalty_applied:
        overdue_days, penalty_points = _calc_overdue_penalty(
            borrowing.due_at, now, library_id=book.library_id if book else None
        )
        if penalty_points > 0:
            borrowing.user.credit_score = max(0, borrowing.user.credit_score - penalty_points)
            borrowing.overdue_penalty_applied = True
            borrowing.overdue_penalty_points = penalty_points
            penalty_message = f"逾期 {overdue_days} 天，已扣除信誉分 {penalty_points} 分"

    # 归还入库后自动通知预约成功队列（按可借库存数量通知）
    auto_notified = auto_notify_when_in_stock(book)
    notify_message = f"已自动通知 {auto_notified} 位预约同学取书" if auto_notified else None

    db.session.add(
        AuditLog(
            actor_id=user.id,
            action="RETURN_BOOK",
            target_type="book",
            target_id=book.id,
            details=f"归还图书：{book.title}",
        )
    )
    db.session.commit()
    return jsonify(
        {
            "message": "归还成功",
            "reservation_notice": notify_message,
            "penalty_notice": penalty_message,
        }
    )


@borrowings_bp.post("/batch-return")
@jwt_required()
def batch_return():
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403
    data = request.get_json() or {}
    ids = data.get("ids") or []
    if not isinstance(ids, list) or not ids:
        return jsonify({"message": "ids 不能为空"}), 400
    parsed_ids = []
    for x in ids:
        try:
            parsed_ids.append(int(x))
        except (TypeError, ValueError):
            return jsonify({"message": "ids 包含不合法值"}), 400

    items = Borrowing.query.filter(Borrowing.id.in_(parsed_ids)).all()
    if not items:
        return jsonify({"message": "未找到可归还记录"}), 404

    returned_count = 0
    skipped_count = 0
    total_auto_notified = 0
    total_penalty_points = 0
    now = datetime.now(timezone.utc)

    for borrowing in items:
        if borrowing.status == "returned":
            skipped_count += 1
            continue
        borrowing.returned_at = now
        borrowing.status = "returned"
        book = borrowing.book
        if book:
            book.available_copies += 1

        if not borrowing.overdue_penalty_applied:
            overdue_days, penalty_points = _calc_overdue_penalty(
                borrowing.due_at, now, library_id=book.library_id if book else None
            )
            if penalty_points > 0:
                borrowing.user.credit_score = max(
                    0, borrowing.user.credit_score - penalty_points
                )
                borrowing.overdue_penalty_applied = True
                borrowing.overdue_penalty_points = penalty_points
                total_penalty_points += penalty_points

        if book:
            total_auto_notified += auto_notify_when_in_stock(book)
            db.session.add(
                AuditLog(
                    actor_id=user.id,
                    action="RETURN_BOOK",
                    target_type="book",
                    target_id=book.id,
                    details=f"归还图书：{book.title}",
                )
            )
        returned_count += 1

    db.session.commit()
    return jsonify(
        {
            "message": "批量归还完成",
            "returned": returned_count,
            "skipped": skipped_count,
            "auto_notified": total_auto_notified,
            "total_penalty_points": total_penalty_points,
        }
    )


@borrowings_bp.post("/<int:borrowing_id>/renew")
@jwt_required()
def renew_borrowing(borrowing_id: int):
    user = current_user()
    borrowing = Borrowing.query.get_or_404(borrowing_id)
    if borrowing.user_id != user.id:
        return jsonify({"message": "只能续借自己的记录"}), 403
    if borrowing.status != "borrowed":
        return jsonify({"message": "仅借阅中记录可续借"}), 400
    now = datetime.now(timezone.utc)
    due_at_utc = _to_utc(borrowing.due_at)
    if due_at_utc and due_at_utc <= now:
        return jsonify({"message": "已逾期记录不可续借"}), 400
    if borrowing.renew_count >= 1:
        return jsonify({"message": "每条借阅仅可续借一次"}), 400

    borrow_days = _get_setting_int(
        "borrow_days",
        10,
        library_id=borrowing.book.library_id if borrowing.book else None,
        min_value=1,
    )

    borrowing.due_at = (borrowing.due_at or now) + timedelta(days=borrow_days)
    borrowing.renew_count += 1
    db.session.commit()
    return jsonify({"message": f"续借成功，延长 {borrow_days} 天", "due_at": borrowing.due_at.isoformat()})


@borrowings_bp.post("/refresh-overdue")
@jwt_required()
def refresh_overdue():
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403

    now = datetime.now(timezone.utc)
    library_id = (request.args.get("library_id") or "").strip()
    query = Borrowing.query.join(Book, Borrowing.book_id == Book.id).filter(
        Borrowing.status == "borrowed", Borrowing.due_at < now
    )
    if library_id:
        try:
            query = query.filter(Book.library_id == int(library_id))
        except ValueError:
            return jsonify({"message": "library_id 不合法"}), 400

    overdue_items = query.all()
    penalty_count = 0
    for item in overdue_items:
        item.status = "overdue"
        if not item.overdue_penalty_applied:
            _, penalty_points = _calc_overdue_penalty(
                item.due_at,
                now,
                library_id=item.book.library_id if item.book else None,
            )
            if penalty_points > 0:
                item.user.credit_score = max(0, item.user.credit_score - penalty_points)
                item.overdue_penalty_applied = True
                item.overdue_penalty_points = penalty_points
                penalty_count += 1

    db.session.commit()
    return jsonify(
        {
            "message": "更新完成",
            "overdue_count": len(overdue_items),
            "penalty_applied_count": penalty_count,
        }
    )
