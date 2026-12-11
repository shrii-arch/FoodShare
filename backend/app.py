
from flask import Flask, jsonify, request
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required,
    get_jwt_identity,
    get_jwt
)
from database import get_db_connection
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
import os

load_dotenv()

app = Flask(__name__)

# JWT Configuration
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
jwt = JWTManager(app)
def role_required(required_role):
    def wrapper(fn):
        @jwt_required()
        def decorated_function(*args, **kwargs):
            claims = get_jwt()

            if claims.get("role") != required_role:
                return jsonify({
                    "error": "Access forbidden: insufficient permissions"
                }), 403

            return fn(*args, **kwargs)

        decorated_function.__name__ = fn.__name__
        return decorated_function

    return wrapper


@app.route("/")
def home():
    return "Welcome to FoodShare Backend!"


# Test database connection
@app.route("/test-db")
def test_db():
    try:
        db = get_db_connection()
        db.close()
        return jsonify({"message": "Database connected successfully!"})
    except Exception:
        return jsonify({"error": "Database connection failed"}), 500


# Common registration function
def register_user(role):

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Please provide registration details"}), 400

    required = ["name", "email", "password", "address", "city"]

    if role == "RESTAURANT":
        required.append("restaurant_name")
    else:
        required.append("ngo_name")

    for field in required:
        if not isinstance(data.get(field), str) or not data[field].strip():
            return jsonify({"error": f"{field} is required"}), 400

    name = data["name"].strip()
    email = data["email"].strip().lower()
    password = data["password"]

    if "@" not in email:
        return jsonify({"error": "Please enter a valid email"}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must contain at least 8 characters"}), 400

    password_hash = generate_password_hash(password)

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor()

        sql = """
            INSERT INTO users (name, email, password_hash, phone, role)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(sql, (
            name,
            email,
            password_hash,
            data.get("phone"),
            role
        ))

        user_id = cursor.lastrowid

        if role == "RESTAURANT":

            sql = """
                INSERT INTO restaurants
                (user_id, restaurant_name, address, city, contact_person)
                VALUES (%s, %s, %s, %s, %s)
            """

            cursor.execute(sql, (
                user_id,
                data["restaurant_name"].strip(),
                data["address"].strip(),
                data["city"].strip(),
                data.get("contact_person")
            ))

        else:

            sql = """
                INSERT INTO ngos
                (user_id, ngo_name, registration_number, address, city)
                VALUES (%s, %s, %s, %s, %s)
            """

            cursor.execute(sql, (
                user_id,
                data["ngo_name"].strip(),
                data.get("registration_number"),
                data["address"].strip(),
                data["city"].strip()
            ))

        db.commit()

        return jsonify({
            "message": f"{role} registered successfully!",
            "user_id": user_id
        }), 201

    except mysql.connector.IntegrityError:
        if db:
            db.rollback()

        return jsonify({
            "error": "Email or registration number already exists"
        }), 409

    except Exception as e:
        if db:
            db.rollback()

        print("Registration error:", e)
        return jsonify({
            "error": "Registration failed. Please try again."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()


# Restaurant Registration API
@app.route("/register/restaurant", methods=["POST"])
def register_restaurant():
    return register_user("RESTAURANT")


# NGO Registration API
@app.route("/register/ngo", methods=["POST"])
def register_ngo():
    return register_user("NGO")


# LOGIN API
@app.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Please provide login details"}), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not email.strip():
        return jsonify({"error": "Email is required"}), 400

    if not isinstance(password, str) or not password:
        return jsonify({"error": "Password is required"}), 400

    email = email.strip().lower()

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        sql = """
            SELECT user_id, name, email, password_hash, role
            FROM users
            WHERE email = %s
        """

        cursor.execute(sql, (email,))
        user = cursor.fetchone()

        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({
                "error": "Invalid email or password"
            }), 401

        access_token = create_access_token(
            identity=str(user["user_id"]),
            additional_claims={
                "role": user["role"]
            }
        )

        return jsonify({
            "message": "Login successful!",
            "access_token": access_token,
            "user": {
                "user_id": user["user_id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"]
            }
        }), 200

    except Exception as e:
        print("Login error:", e)

        return jsonify({
            "error": "Login failed. Please try again."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()
@app.route("/restaurant-only", methods=["GET"])
@role_required("RESTAURANT")
def restaurant_only():
    return jsonify({
        "message": "Restaurant access granted!"
    }), 200

@app.route("/ngo-only", methods=["GET"])
@role_required("NGO")
def ngo_only():
    return jsonify({
        "message": "NGO access granted!"
    }), 200
@app.route("/admin-only", methods=["GET"])
@role_required("ADMIN")
def admin_only():
    return jsonify({
        "message": "Admin access granted!"
    }), 200
@app.route("/protected", methods=["GET"])
@jwt_required()
def protected():
    current_user_id = get_jwt_identity()

    return jsonify({
        "message": "You are authorized!",
        "user_id": current_user_id
    }), 200


if __name__ == "__main__":
    app.run(debug=True)
