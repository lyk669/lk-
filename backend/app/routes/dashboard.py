from datetime import datetime, timedelta, timezone
from io import BytesIO
from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import jwt_required
from openpyxl import Workbook
from sqlalchemy import func, or_
from ..extensions import db
from ..models import Book, Borrowing, Reservation, User, UserMessage
from ..utils import current_user

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/stats")
@jwt_required()
def stats():
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403

    library_id = _parse_library_id()
    now = datetime.now(timezone.utc)

    book_query = Book.query
    if library_id is not None:
        book_query = book_query.filter(Book.library_id == library_id)
    total_books = book_query.count()

    if library_id is None:
        total_users = User.query.filter(User.role == "student").count()
    else:
        total_users = User.query.filter(
            User.role == "student", User.library_id == library_id
        ).count()

    borrowing_query = Borrowing.query.join(Book, Borrowing.book_id == Book.id)
    if library_id is not None:
        borrowing_query = borrowing_query.filter(Book.library_id == library_id)
    active_borrowings = borrowing_query.filter(Borrowing.status == "borrowed").count()
    overdue_count = borrowing_query.filter(
        Borrowing.status.in_(["borrowed", "overdue"]), Borrowing.due_at < now
    ).count()

    reservation_query = Reservation.query.join(Book, Reservation.book_id == Book.id).filter(
        Reservation.status == "waiting"
    )
    if library_id is not None:
        reservation_query = reservation_query.filter(Book.library_id == library_id)
    waiting_reservations = reservation_query.count()
    top_books = _get_top_borrowed(limit=5, library_id=library_id)

    return jsonify(
        {
            "total_books": total_books,
            "total_users": total_users,
            "active_borrowings": active_borrowings,
            "overdue_count": overdue_count,
            "waiting_reservations": waiting_reservations,
            "top_books": top_books,
        }
    )


@dashboard_bp.get("/reservation-queue")
@jwt_required()
def reservation_queue():
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403

    library_id = _parse_library_id()
    status = (request.args.get("status") or "all").strip()
    if status not in ("waiting", "approved", "rejected", "notified", "fulfilled", "all"):
        return jsonify({"message": "status 不合法"}), 400

    query = (
        Reservation.query.join(Book, Reservation.book_id == Book.id)
        .join(User, Reservation.user_id == User.id)
        .with_entities(
            Reservation.id,
            Reservation.status,
            Reservation.created_at,
            Reservation.updated_at,
            Reservation.book_id,
            Book.title,
            Book.isbn,
            User.username,
            User.full_name,
            User.library_id,
        )
    )
    if library_id is not None:
        query = query.filter(Book.library_id == library_id)
    if status != "all":
        query = query.filter(Reservation.status == status)
    rows = query.order_by(Reservation.created_at.asc()).limit(500).all()

    queue_rank_by_book = {}
    result = []
    for row in rows:
        key = str(row.book_id)
        queue_rank_by_book[key] = queue_rank_by_book.get(key, 0) + 1
        result.append(
            {
                "id": row.id,
                "status": row.status,
                "queue_rank": queue_rank_by_book[key],
                "book_id": row.book_id,
                "title": row.title,
                "isbn": row.isbn,
                "student_username": row.username,
                "student_name": row.full_name,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "updated_at": row.updated_at.isoformat() if row.updated_at else None,
            }
        )
    return jsonify(result)


def _ensure_first_in_queue(reservation: Reservation, allowed_statuses: list[str]):
    first_item = (
        Reservation.query.filter(
            Reservation.book_id == reservation.book_id,
            Reservation.status.in_(allowed_statuses),
        )
        .order_by(Reservation.created_at.asc())
        .first()
    )
    return first_item and first_item.id == reservation.id


def _push_message(user_id: int, title: str, content: str):
    db.session.add(UserMessage(user_id=user_id, title=title, content=content, is_read=False))


@dashboard_bp.post("/reservation-queue/<int:reservation_id>/approve")
@jwt_required()
def approve_reservation(reservation_id: int):
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403

    library_id = _parse_library_id()
    target = Reservation.query.join(Book, Reservation.book_id == Book.id).filter(
        Reservation.id == reservation_id
    )
    if library_id is not None:
        target = target.filter(Book.library_id == library_id)
    reservation = target.first()
    if not reservation:
        return jsonify({"message": "预约记录不存在"}), 404
    if reservation.status != "waiting":
        return jsonify({"message": "仅待处理预约可通过"}), 400
    if not _ensure_first_in_queue(reservation, ["waiting"]):
        return jsonify({"message": "只能优先通过该图书排队第一位同学"}), 400

    reservation.status = "approved"
    _push_message(
        reservation.user_id,
        "预约申请已通过",
        f"你预约的《{reservation.book.title}》申请已通过，请留意后续“通知取书”消息。",
    )
    db.session.commit()
    return jsonify({"message": f"已通过 {reservation.user.username} 的预约申请"})


@dashboard_bp.post("/reservation-queue/<int:reservation_id>/reject")
@jwt_required()
def reject_reservation(reservation_id: int):
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403
    reason = (request.get_json(silent=True) or {}).get("reason", "")
    reason = (reason or "").strip()
    if not reason:
        return jsonify({"message": "请填写拒绝原因"}), 400

    library_id = _parse_library_id()
    target = Reservation.query.join(Book, Reservation.book_id == Book.id).filter(
        Reservation.id == reservation_id
    )
    if library_id is not None:
        target = target.filter(Book.library_id == library_id)
    reservation = target.first()
    if not reservation:
        return jsonify({"message": "预约记录不存在"}), 404
    if reservation.status not in ("waiting", "approved"):
        return jsonify({"message": "当前状态不可拒绝"}), 400

    reservation.status = "rejected"
    _push_message(
        reservation.user_id,
        "预约申请被拒绝",
        f"你预约的《{reservation.book.title}》未通过。原因：{reason}",
    )
    db.session.commit()
    return jsonify({"message": "已拒绝该预约申请"})


@dashboard_bp.post("/reservation-queue/batch-approve")
@jwt_required()
def batch_approve_reservations():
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

    library_id = _parse_library_id()
    query = Reservation.query.join(Book, Reservation.book_id == Book.id).filter(
        Reservation.id.in_(parsed_ids)
    )
    if library_id is not None:
        query = query.filter(Book.library_id == library_id)
    items = query.order_by(Reservation.created_at.asc()).all()
    if not items:
        return jsonify({"message": "未找到可处理预约"}), 404

    approved = 0
    skipped = 0
    for item in items:
        if item.status != "waiting":
            skipped += 1
            continue
        if not _ensure_first_in_queue(item, ["waiting"]):
            skipped += 1
            continue
        item.status = "approved"
        _push_message(
            item.user_id,
            "预约申请已通过",
            f"你预约的《{item.book.title}》申请已通过，系统会在归还/入库后自动通知取书。",
        )
        approved += 1

    db.session.commit()
    return jsonify({"message": "批量通过完成", "approved": approved, "skipped": skipped})


@dashboard_bp.post("/reservation-queue/batch-reject")
@jwt_required()
def batch_reject_reservations():
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403
    payload = request.get_json(silent=True) or {}
    ids = payload.get("ids") or []
    reason = (payload.get("reason") or "").strip()
    if not isinstance(ids, list) or not ids:
        return jsonify({"message": "ids 不能为空"}), 400
    if not reason:
        return jsonify({"message": "请填写拒绝原因"}), 400
    parsed_ids = []
    for x in ids:
        try:
            parsed_ids.append(int(x))
        except (TypeError, ValueError):
            return jsonify({"message": "ids 包含不合法值"}), 400

    library_id = _parse_library_id()
    query = Reservation.query.join(Book, Reservation.book_id == Book.id).filter(
        Reservation.id.in_(parsed_ids)
    )
    if library_id is not None:
        query = query.filter(Book.library_id == library_id)
    items = query.order_by(Reservation.created_at.asc()).all()
    if not items:
        return jsonify({"message": "未找到可处理预约"}), 404

    rejected = 0
    skipped = 0
    for item in items:
        if item.status != "waiting":
            skipped += 1
            continue
        item.status = "rejected"
        _push_message(
            item.user_id,
            "预约申请被拒绝",
            f"你预约的《{item.book.title}》未通过。原因：{reason}",
        )
        rejected += 1

    db.session.commit()
    return jsonify({"message": "批量拒绝完成", "rejected": rejected, "skipped": skipped})


def _parse_days(default_days: int = 30):
    raw_days = request.args.get("days")
    if not raw_days:
        return default_days
    try:
        days = int(raw_days)
    except ValueError:
        return default_days
    return days if days in (7, 30) else default_days


def _parse_keyword():
    return request.args.get("keyword", "").strip()


def _parse_library_id():
    raw = (request.args.get("library_id") or "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _filtered_borrowing_detail_query(days: int = 30, keyword: str = "", library_id: int | None = None):
    query = Borrowing.query.join(Book, Borrowing.book_id == Book.id).join(
        User, Borrowing.user_id == User.id
    )
    if library_id is not None:
        query = query.filter(Book.library_id == library_id)
    if days:
        query = query.filter(
            Borrowing.borrowed_at >= datetime.now(timezone.utc) - timedelta(days=days)
        )
    if keyword:
        keyword_like = f"%{keyword}%"
        query = query.filter(
            or_(User.username.ilike(keyword_like), Book.title.ilike(keyword_like))
        )
    return query


def _get_top_borrowed(limit: int = 10, days: int = 30, library_id: int | None = None):
    query = Borrowing.query.join(Book, Borrowing.book_id == Book.id)
    if library_id is not None:
        query = query.filter(Book.library_id == library_id)
    if days:
        start_time = datetime.now(timezone.utc) - timedelta(days=days)
        query = query.filter(Borrowing.borrowed_at >= start_time)

    rows = (
        query.with_entities(
            Book.id,
            Book.title,
            Book.author,
            func.count(Borrowing.id).label("borrow_count"),
        )
        .group_by(Book.id, Book.title, Book.author)
        .order_by(func.count(Borrowing.id).desc(), Book.id.asc())
        .limit(limit)
        .all()
    )
    return [
        {
            "book_id": row.id,
            "title": row.title,
            "author": row.author,
            "borrow_count": row.borrow_count,
        }
        for row in rows
    ]


@dashboard_bp.get("/top-borrowed")
@jwt_required()
def top_borrowed():
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403
    days = _parse_days(default_days=30)
    library_id = _parse_library_id()
    return jsonify(_get_top_borrowed(limit=10, days=days, library_id=library_id))


@dashboard_bp.get("/borrowing-details")
@jwt_required()
def borrowing_details():
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403

    days = _parse_days(default_days=30)
    keyword = _parse_keyword()
    library_id = _parse_library_id()
    rows = (
        _filtered_borrowing_detail_query(days=days, keyword=keyword, library_id=library_id)
        .with_entities(
            Borrowing.id,
            User.username,
            Book.title,
            Book.author,
            Borrowing.borrowed_at,
            Borrowing.due_at,
            Borrowing.returned_at,
            Borrowing.status,
        )
        .order_by(Borrowing.borrowed_at.desc())
        .limit(200)
        .all()
    )
    return jsonify(
        [
            {
                "id": row.id,
                "username": row.username,
                "title": row.title,
                "author": row.author,
                "borrowed_at": row.borrowed_at.isoformat() if row.borrowed_at else None,
                "due_at": row.due_at.isoformat() if row.due_at else None,
                "returned_at": row.returned_at.isoformat() if row.returned_at else None,
                "status": row.status,
            }
            for row in rows
        ]
    )


@dashboard_bp.get("/export")
@jwt_required()
def export_report():
    user = current_user()
    if user.role != "admin":
        return jsonify({"message": "需要管理员权限"}), 403

    days = _parse_days(default_days=30)
    keyword = _parse_keyword()
    library_id = _parse_library_id()
    now = datetime.now(timezone.utc)
    borrowing_query = Borrowing.query.join(Book, Borrowing.book_id == Book.id)
    if library_id is not None:
        borrowing_query = borrowing_query.filter(Book.library_id == library_id)
    active_borrowings = borrowing_query.filter(Borrowing.status == "borrowed").count()
    overdue_count = borrowing_query.filter(
        Borrowing.status.in_(["borrowed", "overdue"]), Borrowing.due_at < now
    ).count()

    workbook = Workbook()
    summary_sheet = workbook.active
    summary_sheet.title = "统计总览"
    summary_sheet.append(["指标", "数值"])
    books_for_scope = Book.query.filter(Book.library_id == library_id) if library_id is not None else Book.query
    if library_id is None:
        users_for_scope = User.query.filter(User.role == "student")
    else:
        users_for_scope = User.query.filter(
            User.role == "student", User.library_id == library_id
        )
    summary_sheet.append(["图书总量", books_for_scope.count()])
    summary_sheet.append(["用户总量", users_for_scope.count()])
    summary_sheet.append(["在借数量", active_borrowings])
    summary_sheet.append(["逾期数量", overdue_count])
    reservation_query = Reservation.query.join(Book, Reservation.book_id == Book.id).filter(
        Reservation.status == "waiting"
    )
    if library_id is not None:
        reservation_query = reservation_query.filter(Book.library_id == library_id)
    summary_sheet.append(["待预约数量", reservation_query.count()])

    rank_sheet = workbook.create_sheet("借阅排行榜")
    rank_sheet.append(["时间范围(天)", days])
    rank_sheet.append(["关键词过滤", keyword if keyword else "无"])
    rank_sheet.append(["排名", "图书ID", "书名", "作者", "借阅次数"])
    for index, item in enumerate(
        _get_top_borrowed(limit=20, days=days, library_id=library_id), start=1
    ):
        rank_sheet.append(
            [index, item["book_id"], item["title"], item["author"], item["borrow_count"]]
        )

    details_sheet = workbook.create_sheet("明细借阅记录")
    details_sheet.append(
        ["借阅ID", "借阅人", "书名", "作者", "借出时间", "到期时间", "归还时间", "状态"]
    )
    detail_rows = (
        _filtered_borrowing_detail_query(days=days, keyword=keyword, library_id=library_id).with_entities(
            Borrowing.id,
            User.username,
            Book.title,
            Book.author,
            Borrowing.borrowed_at,
            Borrowing.due_at,
            Borrowing.returned_at,
            Borrowing.status,
        )
        .order_by(Borrowing.borrowed_at.desc())
        .all()
    )
    for row in detail_rows:
        details_sheet.append(
            [
                row.id,
                row.username,
                row.title,
                row.author,
                row.borrowed_at.strftime("%Y-%m-%d %H:%M:%S") if row.borrowed_at else "",
                row.due_at.strftime("%Y-%m-%d %H:%M:%S") if row.due_at else "",
                row.returned_at.strftime("%Y-%m-%d %H:%M:%S")
                if row.returned_at
                else "",
                row.status,
            ]
        )

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    filename = (
        f"library_report_{days}d_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    )
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
