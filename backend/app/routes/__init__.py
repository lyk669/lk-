from .auth import auth_bp
from .books import books_bp
from .borrowings import borrowings_bp
from .dashboard import dashboard_bp
from .categories import categories_bp
from .libraries import libraries_bp
from .announcements import announcements_bp
from .users import users_bp
from .settings import settings_bp
from .audit_logs import audit_logs_bp
from .notifications import notifications_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(books_bp, url_prefix="/api/books")
    app.register_blueprint(borrowings_bp, url_prefix="/api/borrowings")
    app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")
    app.register_blueprint(categories_bp, url_prefix="/api/categories")
    app.register_blueprint(libraries_bp, url_prefix="/api/libraries")
    app.register_blueprint(announcements_bp, url_prefix="/api/announcements")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(settings_bp, url_prefix="/api/settings")
    app.register_blueprint(audit_logs_bp, url_prefix="/api/audit-logs")
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications")
