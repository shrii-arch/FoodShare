from flask_cors import CORS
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
from datetime import datetime
load_dotenv()

app = Flask(__name__)

CORS(app, origins=["http://127.0.0.1:5500"])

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


# ADMIN: VIEW ALL NGOs
@app.route("/admin/ngos", methods=["GET"])
@role_required("ADMIN")
def get_all_ngos():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                n.ngo_id,
                n.ngo_name,
                n.registration_number,
                n.address,
                n.city,
                n.verification_status,
                u.name,
                u.email,
                u.phone
            FROM ngos n
            JOIN users u ON n.user_id = u.user_id
            ORDER BY n.ngo_id DESC
        """)

        ngos = cursor.fetchall()

        return jsonify({"ngos": ngos}), 200

    except Exception as e:
        print("Get all NGOs error:", e)
        return jsonify({"error": "Unable to retrieve NGOs"}), 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

# ADMIN: VIEW ALL USERS API
@app.route("/admin/users", methods=["GET"])
@role_required("ADMIN")
def get_all_users():

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
    SELECT
        user_id,
        name,
        email,
        phone,
        role,
        CREATEED_AT AS created_at
    FROM users ORDER BY CREATEED_AT DESC
""")

        users = cursor.fetchall()

        return jsonify({
            "message": "Users retrieved successfully!",
            "total_users": len(users),
            "users": users
        }), 200

    except Exception as e:
        print("Get all users error:", e)

        return jsonify({
            "error": "Unable to retrieve users"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()



# ADMIN: APPROVE OR REJECT NGO
@app.route("/admin/ngos/<int:ngo_id>", methods=["PUT"])
@role_required("ADMIN")
def update_ngo_verification(ngo_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Please provide verification status"}), 400

    status = data.get("verification_status")

    if status not in ["Verified", "Rejected"]:
        return jsonify({
            "error": "Status must be Verified or Rejected"
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE ngos
            SET verification_status = %s
            WHERE ngo_id = %s
        """, (status, ngo_id))

        connection.commit()

        return jsonify({
            "message": f"NGO verification status updated to {status}"
        }), 200

    except Exception as e:
        if connection:
            connection.rollback()

        print("NGO verification error:", e)
        return jsonify({"error": "Unable to update NGO verification"}), 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

# ADMIN: UPDATE USER API
@app.route("/admin/users/<int:user_id>", methods=["PUT"])
@role_required("ADMIN")
def update_user(user_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Please provide user details"}), 400

    allowed_fields = ["name", "email", "phone"]

    for field in data:
        if field not in allowed_fields:
            return jsonify({"error": f"Invalid field: {field}"}), 400

    for field in ["name", "email"]:
        if field in data:
            if not isinstance(data[field], str) or not data[field].strip():
                return jsonify({"error": f"{field} cannot be empty"}), 400

    if "email" in data:
        data["email"] = data["email"].strip().lower()

        if "@" not in data["email"]:
            return jsonify({"error": "Please enter a valid email"}), 400

    if "name" in data:
        data["name"] = data["name"].strip()

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT user_id FROM users WHERE user_id = %s",
            (user_id,)
        )

        user = cursor.fetchone()

        if not user:
            return jsonify({"error": "User not found"}), 404

        updates = []
        values = []

        for field, value in data.items():
            updates.append(f"{field} = %s")
            values.append(value)

        values.append(user_id)

        sql = f"""
            UPDATE users
            SET {', '.join(updates)}
            WHERE user_id = %s
        """

        cursor.execute(sql, tuple(values))
        db.commit()

        return jsonify({
            "message": "User updated successfully!",
            "user_id": user_id
        }), 200

    except mysql.connector.IntegrityError:
        if db:
            db.rollback()

        return jsonify({"error": "Email already exists"}), 409

    except Exception as e:
        if db:
            db.rollback()

        print("Update user error:", e)

        return jsonify({"error": "Unable to update user"}), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()

# CREATE FOOD LISTING API
@app.route("/food-listings", methods=["POST"])
@role_required("RESTAURANT")
def create_food_listing():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Please provide food details"}), 400

    required_fields = [
        "food_name",
        "quantity",
        "unit",
        "expiry_time",
        "pickup_address"]
    def update_ngo_verification(ngo_id):
        for field in required_fields:
            if data.get(field) is None or data.get(field) == "":
                return jsonify({"error": f"{field} is required"}), 400

    for field in required_fields:
        if data.get(field) is None or data.get(field) == "":
            return jsonify({"error": f"{field} is required"}), 400

    try:
        quantity = float(data["quantity"])

        if quantity <= 0:
            return jsonify({"error": "Quantity must be greater than zero"}), 400

        expiry_time = datetime.strptime(
            data["expiry_time"], "%Y-%m-%d %H:%M:%S"
        )

        preparation_time = None

        if data.get("preparation_time"):
            preparation_time = datetime.strptime(
                data["preparation_time"], "%Y-%m-%d %H:%M:%S"
            )

        if expiry_time <= datetime.now():
            return jsonify({"error": "Expiry time must be in the future"}), 400

    except (ValueError, TypeError):
        return jsonify({"error": "Please provide valid quantity and date formats"}), 400

    current_user_id = get_jwt_identity()

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT restaurant_id FROM restaurants WHERE user_id = %s",
            (current_user_id,)
        )

        restaurant = cursor.fetchone()

        if not restaurant:
            return jsonify({"error": "Restaurant profile not found"}), 404

        restaurant_id = restaurant["restaurant_id"]

        sql = """
            INSERT INTO food_listings
            (
                restaurant_id,
                food_name,
                food_description,
                food_category,
                quantity,
                unit,
                preparation_time,
                expiry_time,
                pickup_address
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        cursor.execute(sql, (
            restaurant_id,
            data["food_name"].strip(),
            data.get("food_description"),
            data.get("food_category"),
            quantity,
            data["unit"].strip(),
            preparation_time,
            expiry_time,
            data["pickup_address"].strip()
        ))

        food_id = cursor.lastrowid
        db.commit()

        return jsonify({
            "message": "Food listing created successfully!",
            "food_id": food_id
        }), 201

    except Exception as e:
        if db:
            db.rollback()

        print("Food listing error:", e)

        return jsonify({
            "error": "Unable to create food listing"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()
# VIEW AVAILABLE FOOD LISTINGS API
@app.route("/food-listings", methods=["GET"])
@role_required("NGO")
def get_food_listings():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    location = request.args.get("location", "").strip()
    

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        sql = """
            SELECT
                food_id,
                restaurant_id,
                food_name,
                food_description,
                food_category,
                quantity,
                unit,
                preparation_time,
                expiry_time,
                pickup_address,
                created_at
            FROM food_listings
            WHERE food_status = 'Available'
        """

        params = []

        if search:
            sql += " AND food_name LIKE %s"
            params.append(f"%{search}%")

        if category:
            sql += " AND food_category = %s"
            params.append(category)

        if location:
            sql += " AND pickup_address LIKE %s"
            params.append(f"%{location}%")

        sql += " ORDER BY created_at DESC"

        cursor.execute(sql, tuple(params))
        listings = cursor.fetchall()

        return jsonify({
            "message": "Available food listings retrieved successfully!",
            "total_listings": len(listings),
            "food_listings": listings
        }), 200

    except Exception as e:
        print("Get food listings error:", e)

        return jsonify({
            "error": "Unable to retrieve food listings"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()
# VIEW RESTAURANT'S OWN FOOD LISTINGS API
@app.route("/restaurant/food-listings", methods=["GET"])
@role_required("RESTAURANT")
def get_restaurant_food_listings():

    current_user_id = get_jwt_identity()

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        sql = """
            SELECT
                f.food_id,
                f.food_name,
                f.food_description,
                f.food_category,
                f.quantity,
                f.unit,
                f.preparation_time,
                f.expiry_time,
                f.pickup_address,
                f.food_status,
                f.CREATED_AT
            FROM food_listings f
            JOIN restaurants r
                ON f.restaurant_id = r.restaurant_id
            WHERE r.user_id = %s
            ORDER BY f.CREATED_AT DESC
        """

        cursor.execute(sql, (current_user_id,))
        listings = cursor.fetchall()

        return jsonify({
            "message": "Restaurant food listings retrieved successfully!",
            "total_listings": len(listings),
            "food_listings": listings
        }), 200

    except Exception as e:
        print("Restaurant food listings error:", e)

        return jsonify({
            "error": "Unable to retrieve restaurant food listings"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()
# UPDATE FOOD LISTING API
@app.route("/food-listings/<int:food_id>", methods=["PUT"])
@role_required("RESTAURANT")
def update_food_listing(food_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Please provide food details"}), 400

    allowed_fields = [
        "food_name",
        "food_description",
        "food_category",
        "quantity",
        "unit",
        "preparation_time",
        "expiry_time",
        "pickup_address"
    ]

    for field in data:
        if field not in allowed_fields:
            return jsonify({"error": f"Invalid field: {field}"}), 400

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        current_user_id = get_jwt_identity()

        cursor.execute("""
            SELECT f.food_id
            FROM food_listings f
            JOIN restaurants r ON f.restaurant_id = r.restaurant_id
            WHERE f.food_id = %s
            AND r.user_id = %s
            AND f.food_status = 'Available'
        """, (food_id, current_user_id))

        listing = cursor.fetchone()

        if not listing:
            return jsonify({
                "error": "Food listing not found or cannot be updated"
            }), 404

        updates = []
        values = []

        for field, value in data.items():

            if field in ["food_name", "unit", "pickup_address"]:
                if not isinstance(value, str) or not value.strip():
                    return jsonify({"error": f"{field} cannot be empty"}), 400
                value = value.strip()

            if field == "quantity":
                try:
                    value = float(value)
                    if value <= 0:
                        return jsonify({"error": "Quantity must be greater than zero"}), 400
                except (ValueError, TypeError):
                    return jsonify({"error": "Invalid quantity"}), 400

            if field in ["expiry_time", "preparation_time"]:
                if value == "" and field == "preparation_time":
                    value = None
                elif value is not None:
                    try:
                        value = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
                    except (ValueError, TypeError):
                        return jsonify({"error": f"Invalid {field} format"}), 400

            updates.append(f"{field} = %s")
            values.append(value)

        if "expiry_time" in data:
            if datetime.strptime(data["expiry_time"], "%Y-%m-%d %H:%M:%S") <= datetime.now():
                return jsonify({"error": "Expiry time must be in the future"}), 400

        values.append(food_id)

        sql = f"""
            UPDATE food_listings
            SET {', '.join(updates)}
            WHERE food_id = %s
        """

        cursor.execute(sql, tuple(values))
        db.commit()

        return jsonify({
            "message": "Food listing updated successfully!",
            "food_id": food_id
        }), 200

    except Exception as e:
        if db:
            db.rollback()

        print("Update food listing error:", e)

        return jsonify({
            "error": "Unable to update food listing"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()
# DELETE FOOD LISTING API
@app.route("/food-listings/<int:food_id>", methods=["DELETE"])
@role_required("RESTAURANT")
def delete_food_listing(food_id):

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        current_user_id = get_jwt_identity()

        cursor.execute("""
            SELECT f.food_id
            FROM food_listings f
            JOIN restaurants r
                ON f.restaurant_id = r.restaurant_id
            WHERE f.food_id = %s
            AND r.user_id = %s
            AND f.food_status = 'Available'
        """, (food_id, current_user_id))

        listing = cursor.fetchone()

        if not listing:
            return jsonify({
                "error": "Food listing not found or cannot be deleted"
            }), 404

        cursor.execute("""
            DELETE FROM food_listings
            WHERE food_id = %s
        """, (food_id,))

        db.commit()

        return jsonify({
            "message": "Food listing deleted successfully!",
            "food_id": food_id
        }), 200

    except Exception as e:
        if db:
            db.rollback()

        print("Delete food listing error:", e)

        return jsonify({
            "error": "Unable to delete food listing"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()

# CREATE NGO DONATION REQUEST API
@app.route("/donation-requests", methods=["POST"])
@role_required("NGO")
def create_donation_request():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Please provide request details"}), 400

    food_id = data.get("food_id")
    requested_quantity = data.get("requested_quantity")
    request_message = data.get("request_message")

    if food_id is None or requested_quantity is None:
        return jsonify({
            "error": "Food ID and requested quantity are required"
        }), 400

    try:
        food_id = int(food_id)
        requested_quantity = float(requested_quantity)

        if food_id <= 0 or requested_quantity <= 0:
            return jsonify({
                "error": "Food ID and quantity must be greater than zero"
            }), 400

    except (ValueError, TypeError):
        return jsonify({
            "error": "Please provide valid food ID and quantity"
        }), 400

    if request_message is not None and not isinstance(request_message, str):
        return jsonify({"error": "Invalid request message"}), 400

    current_user_id = get_jwt_identity()

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        # Check NGO verification
        cursor.execute("""
            SELECT ngo_id
            FROM ngos
            WHERE user_id = %s
            AND verification_status = 'Verified'
        """, (current_user_id,))

        ngo = cursor.fetchone()

        if not ngo:
            return jsonify({
                "error": "Only verified NGOs can request food"
            }), 403

        # Check food availability and quantity
        cursor.execute("""
            SELECT food_id, quantity
            FROM food_listings
            WHERE food_id = %s
            AND food_status = 'Available'
        """, (food_id,))

        food = cursor.fetchone()

        if not food:
            return jsonify({
                "error": "Food listing not found or unavailable"
            }), 404

        if requested_quantity > float(food["quantity"]):
            return jsonify({
                "error": "Requested quantity exceeds available quantity"
            }), 400

        # Create donation request
        cursor.execute("""
            INSERT INTO donation_requests
            (food_id, ngo_id, requested_quantity, request_message)
            VALUES (%s, %s, %s, %s)
        """, (
            food_id,
            ngo["ngo_id"],
            requested_quantity,
            request_message
        ))

        request_id = cursor.lastrowid
        db.commit()

        return jsonify({
            "message": "Donation request created successfully!",
            "request_id": request_id,
            "food_id": food_id,
            "requested_quantity": requested_quantity,
            "request_status": "Pending"
        }), 201

    except Exception as e:
        if db:
            db.rollback()

        print("Donation request error:", e)

        return jsonify({
            "error": "Unable to create donation request"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()
@app.route("/ngo/donation-requests", methods=["GET"])
@role_required("NGO")
def get_ngo_donation_requests():
    current_user_id = get_jwt_identity()

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT ngo_id FROM ngos WHERE user_id = %s",
            (current_user_id,)
        )
        ngo = cursor.fetchone()

        if not ngo:
            return jsonify({"error": "NGO profile not found"}), 404

        ngo_id = ngo["ngo_id"]

        cursor.execute("""
            SELECT
                dr.request_id,
                dr.food_id,
                fl.food_name,
                dr.requested_quantity,
                dr.request_message,
                dr.request_status,
                dr.requested_at
            FROM donation_requests dr
            JOIN food_listings fl ON dr.food_id = fl.food_id
            WHERE dr.ngo_id = %s
            ORDER BY dr.requested_at DESC
        """, (ngo_id,))

        requests = cursor.fetchall()

        return jsonify({
            "requests": requests
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        connection.close()
@app.route("/ngo/donation-requests/<int:request_id>", methods=["PUT"])
@role_required("NGO")
def cancel_donation_request(request_id):
    current_user_id = get_jwt_identity()

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT ngo_id FROM ngos WHERE user_id = %s",
            (current_user_id,)
        )
        ngo = cursor.fetchone()

        if not ngo:
            return jsonify({"error": "NGO profile not found"}), 404

        cursor.execute("""
            SELECT request_status
            FROM donation_requests
            WHERE request_id = %s AND ngo_id = %s
        """, (request_id, ngo["ngo_id"]))

        donation_request = cursor.fetchone()

        if not donation_request:
            return jsonify({"error": "Request not found"}), 404

        if donation_request["request_status"] != "Pending":
            return jsonify({
                "error": "Only pending requests can be cancelled"
            }), 400

        cursor.execute("""
            UPDATE donation_requests
            SET request_status = 'Cancelled'
            WHERE request_id = %s AND ngo_id = %s
        """, (request_id, ngo["ngo_id"]))

        connection.commit()

        return jsonify({
            "message": "Donation request cancelled successfully"
        }), 200

    except Exception as e:
        connection.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        connection.close()
@app.route("/restaurant/donation-requests", methods=["GET"])
@role_required("RESTAURANT")
def get_restaurant_donation_requests():
    current_user_id = get_jwt_identity()

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT restaurant_id FROM restaurants WHERE user_id = %s",
            (current_user_id,)
        )
        restaurant = cursor.fetchone()

        if not restaurant:
            return jsonify({"error": "Restaurant profile not found"}), 404

        restaurant_id = restaurant["restaurant_id"]

        cursor.execute("""
            SELECT
                dr.request_id,
                dr.food_id,
                fl.food_name,
                n.ngo_name,
                dr.requested_quantity,
                dr.request_message,
                dr.request_status,
                dr.requested_at
            FROM donation_requests dr
            JOIN food_listings fl ON dr.food_id = fl.food_id
            JOIN ngos n ON dr.ngo_id = n.ngo_id
            WHERE fl.restaurant_id = %s
            ORDER BY dr.requested_at DESC
        """, (restaurant_id,))

        requests = cursor.fetchall()

        return jsonify({"requests": requests}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        connection.close()
@app.route("/restaurant/donation-requests/<int:request_id>", methods=["PUT"])
@role_required("RESTAURANT")
def update_donation_request(request_id):
    current_user_id = get_jwt_identity()
    data = request.get_json()

    if not isinstance(data, dict) or data.get("status") not in ["Accepted", "Rejected"]:
        return jsonify({
            "error": "Status must be Accepted or Rejected"
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT restaurant_id FROM restaurants WHERE user_id = %s",
            (current_user_id,)
        )
        restaurant = cursor.fetchone()

        if not restaurant:
            return jsonify({"error": "Restaurant profile not found"}), 404

        cursor.execute("""
            SELECT dr.request_id, dr.food_id, dr.requested_quantity,
                   dr.request_status, fl.quantity, fl.food_status
            FROM donation_requests dr
            JOIN food_listings fl ON dr.food_id = fl.food_id
            WHERE dr.request_id = %s
              AND fl.restaurant_id = %s
            FOR UPDATE
        """, (request_id, restaurant["restaurant_id"]))

        donation_request = cursor.fetchone()

        if not donation_request:
            return jsonify({"error": "Request not found"}), 404

        if donation_request["request_status"] != "Pending":
            return jsonify({"error": "Only pending requests can be updated"}), 400

        new_status = data["status"]

        if new_status == "Accepted":
            if donation_request["food_status"] != "Available":
                return jsonify({"error": "Food is not available"}), 400

            if donation_request["requested_quantity"] > donation_request["quantity"]:
                return jsonify({"error": "Insufficient food quantity"}), 400

            cursor.execute("""
                UPDATE food_listings
                SET food_status = 'Reserved'
                WHERE food_id = %s
            """, (donation_request["food_id"],))

            cursor.execute("""
                INSERT INTO donations (request_id)
                VALUES (%s)
            """, (request_id,))

        cursor.execute("""
            UPDATE donation_requests
            SET request_status = %s
            WHERE request_id = %s
        """, (new_status, request_id))

        connection.commit()

        return jsonify({
            "message": f"Donation request {new_status.lower()} successfully"
        }), 200

    except Exception as e:
        connection.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        connection.close()
@app.route("/ngo/donations/<int:request_id>/status", methods=["PUT"])
@role_required("NGO")
def update_donation_status(request_id):
    current_user_id = get_jwt_identity()
    data = request.get_json()

    allowed_statuses = ["Picked Up", "Completed"]

    if not isinstance(data, dict) or data.get("status") not in allowed_statuses:
        return jsonify({
            "error": "Status must be Picked Up or Completed"
        }), 400

    new_status = data["status"]
    remarks = data.get("remarks")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT ngo_id FROM ngos WHERE user_id = %s",
            (current_user_id,)
        )
        ngo = cursor.fetchone()

        if not ngo:
            return jsonify({"error": "NGO profile not found"}), 404

        cursor.execute("""
            SELECT d.donation_id, d.pickup_status
            FROM donations d
            JOIN donation_requests dr ON d.request_id = dr.request_id
            WHERE dr.request_id = %s
              AND dr.ngo_id = %s
              AND dr.request_status = 'Accepted'
            FOR UPDATE
        """, (request_id, ngo["ngo_id"]))

        donation = cursor.fetchone()

        if not donation:
            return jsonify({"error": "Accepted donation not found"}), 404

        current_status = donation["pickup_status"]

        if new_status == "Picked Up" and current_status != "Pending":
            return jsonify({"error": "Only pending donations can be marked as picked up"}), 400

        if new_status == "Completed" and current_status != "Picked Up":
            return jsonify({"error": "Donation must be picked up before completion"}), 400

        if new_status == "Picked Up":
            cursor.execute("""
                UPDATE donations
                SET pickup_status = 'Picked Up',
                    pickup_time = NOW(),
                    remarks = %s
                WHERE donation_id = %s
            """, (remarks, donation["donation_id"]))

        else:
            cursor.execute("""
                UPDATE donations
                SET pickup_status = 'Completed',
                    completion_time = NOW(),
                    remarks = %s
                WHERE donation_id = %s
            """, (remarks, donation["donation_id"]))

            cursor.execute("""
                UPDATE food_listings
                SET food_status = 'Donated'
                WHERE food_id = (
                    SELECT food_id
                    FROM donation_requests
                    WHERE request_id = %s
                )
            """, (request_id,))

        connection.commit()

        return jsonify({
            "message": f"Donation marked as {new_status} successfully"
        }), 200

    except Exception as e:
        connection.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        connection.close()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
