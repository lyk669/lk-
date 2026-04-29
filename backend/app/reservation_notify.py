from __future__ import annotations

from typing import Optional

from .extensions import db
from .models import Book, Reservation, UserMessage


def auto_notify_when_in_stock(book: Book, max_batch: int = 20) -> int:
    """
    当图书可借库存 > 0 时，自动通知该书已通过(approved)预约的队首同学，
    通知数量最多为当前可借库存数（并限制批次最大数量）。

    返回：本次自动通知的人数（即更新为 notified 的预约记录数）。
    """
    if not book or (book.available_copies or 0) <= 0:
        return 0

    to_notify = min(int(book.available_copies or 0), max(1, int(max_batch)))
    notified = 0

    while notified < to_notify:
        item: Optional[Reservation] = (
            Reservation.query.filter_by(book_id=book.id, status="approved")
            .order_by(Reservation.created_at.asc())
            .first()
        )
        if not item:
            break
        item.status = "notified"
        db.session.add(
            UserMessage(
                user_id=item.user_id,
                title="可以取书了",
                content=f"你预约的《{book.title}》已到库可借，请尽快前往借阅。",
                is_read=False,
            )
        )
        notified += 1

    return notified

