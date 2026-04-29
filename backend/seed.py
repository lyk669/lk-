from app import create_app
from app.extensions import db
from app.models import Announcement, Book, Category, LibraryBranch, SystemSetting, User

app = create_app()


def run_seed():
    with app.app_context():
        admin = User.query.filter_by(username="admin").first()
        if not admin:
            admin = User(
                username="admin",
                full_name="系统管理员",
                email="admin@example.com",
                role="admin",
            )
            admin.set_password("admin123")
            db.session.add(admin)

        student = User.query.filter_by(username="student1").first()
        if not student:
            student = User(
                username="student1",
                full_name="测试学生",
                email="student1@example.com",
                role="student",
            )
            student.set_password("student123")
            db.session.add(student)

        cat = Category.query.filter_by(name="计算机").first()
        if not cat:
            cat = Category(name="计算机")
            db.session.add(cat)
            db.session.flush()

        main_branch = LibraryBranch.query.filter_by(name="主馆").first()
        if not main_branch:
            main_branch = LibraryBranch(
                name="主馆",
                location="校园中轴路1号",
                contact_phone="010-12345678",
                open_hours="08:00-22:00",
                description="提供综合借阅、自习与咨询服务",
                is_main=True,
            )
            db.session.add(main_branch)
            db.session.flush()
        else:
            main_branch.is_main = True
        if student and student.role == "student" and not student.library_id:
            student.library_id = main_branch.id if main_branch else None

        if not Book.query.filter_by(isbn="9787111128069").first():
            db.session.add(
                Book(
                    title="深入理解计算机系统",
                    author="Randal E. Bryant",
                    isbn="9787111128069",
                    publisher="机械工业出版社",
                    publish_year=2016,
                    total_copies=5,
                    available_copies=5,
                    category_id=cat.id,
                    library_id=main_branch.id if main_branch else None,
                )
            )

        if not Announcement.query.filter_by(title="系统上线通知").first():
            db.session.add(
                Announcement(
                    title="系统上线通知",
                    content="图书管理系统已上线，欢迎学生注册并使用借阅功能。",
                    is_published=True,
                    author_id=admin.id if admin else None,
                    library_id=main_branch.id if main_branch else None,
                )
            )

        if not SystemSetting.query.filter_by(key="borrow_days").first():
            db.session.add(
                SystemSetting(
                    key="borrow_days",
                    value="10",
                    description="借书期限（天）",
                )
            )
        if not SystemSetting.query.filter_by(key="fine_points_per_day").first():
            db.session.add(
                SystemSetting(
                    key="fine_points_per_day",
                    value="2",
                    description="逾期每日扣分",
                )
            )
        if not SystemSetting.query.filter_by(key="max_borrow_count").first():
            db.session.add(
                SystemSetting(
                    key="max_borrow_count",
                    value="5",
                    description="每人同时最多可借（本）",
                )
            )

        db.session.commit()
        print("Seed 完成：admin/admin123, student1/student123")


if __name__ == "__main__":
    run_seed()
