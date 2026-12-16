from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from urllib.parse import urlparse
from sqlalchemy import func
from ..extensions import db
from ..models import User

bp = Blueprint("auth", __name__)

@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated: return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        name, email, password = request.form.get("name", "").strip(), request.form.get("email", "").strip().lower(), request.form.get("password", "")
        if not name or len(name) > 100 or "@" not in email or len(password) < 8:
            flash("Enter a name, valid email and password of at least 8 characters.", "danger")
        elif User.query.filter(func.lower(User.email) == email).first():
            flash("An account with this email already exists.", "warning")
        else:
            user = User(name=name, email=email); user.set_password(password); db.session.add(user); db.session.commit()
            login_user(user); flash("Welcome to StockPilot. Your account is ready.", "success"); return redirect(url_for("main.dashboard"))
    return render_template("auth/register.html")

@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower(); password = request.form.get("password", "")
        user = User.query.filter(func.lower(User.email) == email).first()
        if user and user.check_password(password):
            login_user(user)
            target = request.args.get("next", "")
            parsed = urlparse(target)
            if target and not parsed.netloc and not parsed.scheme and target.startswith("/"):
                return redirect(target)
            return redirect(url_for("main.dashboard"))
        flash("Email or password is incorrect.", "danger")
    return render_template("auth/login.html")

@bp.post("/logout")
def logout(): logout_user(); flash("You have been signed out.", "info"); return redirect(url_for("auth.login"))
