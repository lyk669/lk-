import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from sqlalchemy import inspect, text
from .config import Config
from .extensions import db, jwt, migrate
from .routes import register_blueprints


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    upload_root = os.path.join(app.root_path, "..", "uploads")
    os.makedirs(upload_root, exist_ok=True)

    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    register_blueprints(app)

    with app.app_context():
        _ensure_user_library_column()
        _ensure_user_messages_table()

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(upload_root, filename)

    return app


def _ensure_user_library_column():
    inspector = inspect(db.engine)
    if "users" not in inspector.get_table_names():
        return
    user_columns = {col["name"] for col in inspector.get_columns("users")}
    if "library_id" not in user_columns:
        db.session.execute(text("ALTER TABLE users ADD COLUMN library_id INTEGER"))
    # 兼容历史数据：把未绑定馆区的学生默认归到主馆（或最早馆区）
    main_row = db.session.execute(
        text(
            "SELECT id FROM library_branches ORDER BY is_main DESC, created_at ASC LIMIT 1"
        )
    ).first()
    if main_row:
        db.session.execute(
            text(
                "UPDATE users SET library_id = :library_id "
                "WHERE role = 'student' AND (library_id IS NULL OR library_id = 0)"
            ),
            {"library_id": int(main_row[0])},
        )
    db.session.commit()


def _ensure_user_messages_table():
    inspector = inspect(db.engine)
    if "user_messages" in inspector.get_table_names():
        return
    from .models import UserMessage

    UserMessage.__table__.create(bind=db.engine)
