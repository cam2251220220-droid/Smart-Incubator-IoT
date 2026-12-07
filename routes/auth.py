import re

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from functools import wraps
from database import get_db


auth_bp = Blueprint("auth", __name__)


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return function(*args, **kwargs)

    return wrapper


def valid_email(email):
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return bool(re.fullmatch(pattern, email))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    errors = {}
    values = {
        "full_name": "",
        "email": ""
    }

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        values["full_name"] = full_name
        values["email"] = email

        # Kiểm tra họ tên
        if not full_name:
            errors["full_name"] = "Vui lòng nhập họ và tên."
        elif len(full_name) < 2:
            errors["full_name"] = "Họ và tên phải có ít nhất 2 ký tự."

        # Kiểm tra email
        if not email:
            errors["email"] = "Vui lòng nhập email."
        elif not valid_email(email):
            errors["email"] = "Email không đúng định dạng."

        # Kiểm tra mật khẩu
        if not password:
            errors["password"] = "Vui lòng nhập mật khẩu."
        elif len(password) < 8:
            errors["password"] = "Mật khẩu phải có ít nhất 8 ký tự."

        # Kiểm tra xác nhận mật khẩu
        if not confirm_password:
            errors["confirm_password"] = "Vui lòng xác nhận mật khẩu."
        elif password != confirm_password:
            errors["confirm_password"] = "Mật khẩu xác nhận không khớp."

        connection = get_db()

        # Kiểm tra email đã tồn tại
        if email and valid_email(email):
            existing_user = connection.execute(
                "SELECT user_id FROM users WHERE email = ?",
                (email,)
            ).fetchone()

            if existing_user:
                errors["email"] = "Email này đã được đăng ký."

        connection.close()

        if errors:
            return render_template(
                "register.html",
                errors=errors,
                values=values
            )

        # Mã hóa mật khẩu trước khi lưu
        password_hash = generate_password_hash(password)

        connection = get_db()

        try:
            connection.execute(
                """
                INSERT INTO users (
                    full_name,
                    email,
                    password_hash
                )
                VALUES (?, ?, ?)
                """,
                (full_name, email, password_hash)
            )

            connection.commit()

        except Exception:
            connection.close()

            errors["email"] = "Không thể đăng ký. Vui lòng thử lại."

            return render_template(
                "register.html",
                errors=errors,
                values=values
            )

        connection.close()

        flash("Đăng ký tài khoản thành công!", "success")
        return redirect(url_for("auth.login"))

    return render_template(
        "register.html",
        errors=errors,
        values=values
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    errors = {}
    email_value = ""

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        email_value = email

        if not email:
            errors["email"] = "Vui lòng nhập email."
        elif not valid_email(email):
            errors["email"] = "Email không đúng định dạng."

        if not password:
            errors["password"] = "Vui lòng nhập mật khẩu."

        if not errors:

            connection = get_db()

            user = connection.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

            connection.close()

            if user is None or not check_password_hash(
                user["password_hash"], password
            ):
                errors["login"] = "Email hoặc mật khẩu không chính xác."
            else:
                session.clear()

                session["user_id"] = user["user_id"]
                session["full_name"] = user["full_name"]
                session["email"] = user["email"]

                flash("Đăng nhập thành công!", "success")
                return redirect(url_for("dashboard.home"))

        return render_template(
            "login.html",
            errors=errors,
            email_value=email_value
        )

    return render_template(
        "login.html",
        errors=errors,
        email_value=email_value
    )


@auth_bp.route("/logout", methods=["POST"])
def logout():

    session.clear()

    flash("Bạn đã đăng xuất.", "success")

    return redirect(url_for("auth.login"))