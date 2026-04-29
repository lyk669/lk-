from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class User(db.Model, TimestampMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    student_id = db.Column(db.String(50), unique=True, nullable=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(30), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="reader", nullable=False)  # admin/reader
    is_active = db.Column(db.Boolean, default=True)
    can_borrow = db.Column(db.Boolean, default=True, nullable=False)
    is_premium = db.Column(db.Boolean, default=False, nullable=False)
    credit_score = db.Column(db.Integer, default=100, nullable=False)
    library_id = db.Column(db.Integer, db.ForeignKey("library_branches.id"), nullable=True)

    borrowings = db.relationship("Borrowing", back_populates="user")
    reservations = db.relationship("Reservation", back_populates="user")
    library = db.relationship("LibraryBranch")

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class Category(db.Model, TimestampMixin):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

    books = db.relationship("Book", back_populates="category")


class LibraryBranch(db.Model, TimestampMixin):
    __tablename__ = "library_branches"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    location = db.Column(db.String(200), nullable=False)
    contact_phone = db.Column(db.String(30))
    open_hours = db.Column(db.String(100))
    description = db.Column(db.Text)
    is_main = db.Column(db.Boolean, default=False, nullable=False)


class Book(db.Model, TimestampMixin):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    author = db.Column(db.String(150), nullable=False, index=True)
    isbn = db.Column(db.String(20), unique=True, nullable=False)
    publisher = db.Column(db.String(150))
    publish_year = db.Column(db.Integer)
    description = db.Column(db.Text)
    shelf_location = db.Column(db.String(50))  # 例如：3楼西
    cover_url = db.Column(db.String(255))
    total_copies = db.Column(db.Integer, default=1, nullable=False)
    available_copies = db.Column(db.Integer, default=1, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"))
    library_id = db.Column(db.Integer, db.ForeignKey("library_branches.id"), nullable=True)

    category = db.relationship("Category", back_populates="books")
    library = db.relationship("LibraryBranch")
    borrowings = db.relationship("Borrowing", back_populates="book")
    reservations = db.relationship("Reservation", back_populates="book")


class Borrowing(db.Model, TimestampMixin):
    __tablename__ = "borrowings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    borrowed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    due_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc) + timedelta(days=10)
    )
    returned_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(
        db.String(20), default="borrowed", nullable=False
    )  # borrowed/returned/overdue
    renew_count = db.Column(db.Integer, default=0, nullable=False)
    overdue_penalty_points = db.Column(db.Integer, default=0, nullable=False)
    overdue_penalty_applied = db.Column(db.Boolean, default=False, nullable=False)

    user = db.relationship("User", back_populates="borrowings")
    book = db.relationship("Book", back_populates="borrowings")


class Reservation(db.Model, TimestampMixin):
    __tablename__ = "reservations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    status = db.Column(db.String(20), default="waiting", nullable=False)  # waiting/notified

    user = db.relationship("User", back_populates="reservations")
    book = db.relationship("Book", back_populates="reservations")


class AuditLog(db.Model, TimestampMixin):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(50), nullable=False)
    target_type = db.Column(db.String(50))
    target_id = db.Column(db.Integer)
    details = db.Column(db.Text)


class Announcement(db.Model, TimestampMixin):
    __tablename__ = "announcements"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_published = db.Column(db.Boolean, default=True, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    library_id = db.Column(db.Integer, db.ForeignKey("library_branches.id"), nullable=True)


class SystemSetting(db.Model, TimestampMixin):
    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(255))


class UserMessage(db.Model, TimestampMixin):
    __tablename__ = "user_messages"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
