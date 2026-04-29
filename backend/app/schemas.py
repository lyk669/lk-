from marshmallow import Schema, fields


class UserSchema(Schema):
    id = fields.Int()
    username = fields.Str()
    student_id = fields.Str(allow_none=True)
    full_name = fields.Str()
    email = fields.Email()
    phone = fields.Str(allow_none=True)
    role = fields.Str()
    is_active = fields.Bool()
    can_borrow = fields.Bool()
    credit_score = fields.Int()
    library_id = fields.Int(allow_none=True)


class CategorySchema(Schema):
    id = fields.Int()
    name = fields.Str()


class BookSchema(Schema):
    id = fields.Int()
    title = fields.Str()
    author = fields.Str()
    isbn = fields.Str()
    publisher = fields.Str(allow_none=True)
    publish_year = fields.Int(allow_none=True)
    description = fields.Str(allow_none=True)
    shelf_location = fields.Str(allow_none=True)
    cover_url = fields.Str(allow_none=True)
    total_copies = fields.Int()
    available_copies = fields.Int()
    category = fields.Nested(CategorySchema, allow_none=True)
    library_id = fields.Int(allow_none=True)


class BorrowingSchema(Schema):
    id = fields.Int()
    borrowed_at = fields.DateTime()
    due_at = fields.DateTime()
    returned_at = fields.DateTime(allow_none=True)
    status = fields.Str()
    renew_count = fields.Int()
    overdue_penalty_points = fields.Int()
    user = fields.Nested(UserSchema)
    book = fields.Nested(BookSchema)
