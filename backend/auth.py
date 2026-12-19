"""Customer authentication for BusFlow.

Customer identity is stored in Flask's signed session cookie. Customer API
routes should use @customer_required and read g.current_user_id; never trust a
user_id supplied by the browser.
"""
from functools import wraps

from flask import Blueprint, g, jsonify, request, session
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash
from sqlalchemy.exc import IntegrityError

from .database import db
from .activity_logger import log_activity

auth_bp = Blueprint("auth", __name__)


def customer_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        user_id = session.get("customer_user_id")
        if not user_id:
            return jsonify({"error": "Customer login required"}), 401

        user = db.session.execute(
            text("""select user_id, user_name, email, acc_status
                    from users where user_id = :user_id"""),
            {"user_id": user_id},
        ).first()

        if not user or user.acc_status != "ACTIVE":
            session.pop("customer_user_id", None)
            session.pop("customer_user_name", None)
            return jsonify({"error": "Customer account is inactive or unavailable"}), 403

        g.current_user_id = user.user_id
        g.current_user_name = user.user_name
        return func(*args, **kwargs)

    return wrapper


@auth_bp.route("/api/auth/register", methods=["POST"])
def register_customer():
    data = request.get_json(silent=True) or {}
    name = str(data.get("user_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not name or not email or not isinstance(password, str):
        return jsonify({"error": "Name, email and password are required"}), 400
    if len(name) > 100 or len(email) > 150 or "@" not in email:
        return jsonify({"error": "Please provide a valid name and email"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must contain at least 8 characters"}), 400

    try:
        result = db.session.execute(
            text("""insert into users (user_name, email, pwd_hash, acc_status)
                    values (:name, :email, :pwd_hash, 'ACTIVE')
                    returning user_id, user_name, email"""),
            {
                "name": name,
                "email": email,
                "pwd_hash": generate_password_hash(password),
            },
        ).first()
        db.session.commit()
        log_activity("CUSTOMER_REGISTERED", user_id=result.user_id,
                     details={"email": result.email})
        return jsonify({"message": "Registration successful. Please log in.",
                        "user": {"user_id": result.user_id,
                                 "user_name": result.user_name,
                                 "email": result.email}}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "An account with this email already exists"}), 409
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Could not register customer"}), 500


@auth_bp.route("/api/auth/login", methods=["POST"])
def customer_login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")
    if not email or not isinstance(password, str) or not password:
        return jsonify({"error": "Email and password are required"}), 400


    user = db.session.execute(
        text("""select user_id, user_name, email, pwd_hash, acc_status
                from users where lower(email) = lower(:email)"""),
        {"email": email},
    ).first()

    if not user or user.acc_status != "ACTIVE" or not check_password_hash(user.pwd_hash, password):
        return jsonify({"error": "Invalid email or password"}), 401

    # A fresh session prevents stale identity data being reused.
    session.clear()
    session["customer_user_id"] = user.user_id
    session["customer_user_name"] = user.user_name
    log_activity("CUSTOMER_LOGIN", user_id=user.user_id,
                 details={"email": user.email})
    return jsonify({"message": "Login successful",
                    "user": {"user_id": user.user_id,
                             "user_name": user.user_name,
                             "email": user.email}}), 200


@auth_bp.route("/api/auth/me", methods=["GET"])
@customer_required
def customer_me():
    return jsonify({"user_id": g.current_user_id,
                    "user_name": g.current_user_name}), 200


@auth_bp.route("/api/auth/logout", methods=["POST"])
@customer_required
def customer_logout():
    user_id = g.current_user_id
    session.pop("customer_user_id", None)
    session.pop("customer_user_name", None)
    log_activity("CUSTOMER_LOGOUT", user_id=user_id)
    return jsonify({"message": "Logged out successfully"}), 200
