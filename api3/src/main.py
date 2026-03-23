from flask import Flask, jsonify, request
from flask_cors import CORS
from passlib.context import CryptContext
from jose import jwt
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

SECRET_KEY = os.getenv("SECRET_KEY", "secretkey")
ALGORITHM = "HS256"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

DB_HOST = os.getenv("DB3_HOST", "localhost")
DB_PORT = os.getenv("DB3_PORT", "5432")
DB_NAME = os.getenv("DB3_NAME", "auth_db")
DB_USER = os.getenv("DB3_USER", "api3_user")
DB_PASSWORD = os.getenv("DB3_PASSWORD", "secure_password_123")


def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        return conn
    except psycopg2.Error:
        return None


def init_database():
    conn = get_db_connection()
    if not conn:
        return
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(100) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        cursor.close()
        conn.close()
    except psycopg2.Error:
        conn.rollback()
        conn.close()


def hash_password(password):
    return pwd_context.hash(password)


def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)


def create_token(data: dict):
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


@app.route("/health", methods=["GET"])
def health_check():
    conn = get_db_connection()
    if conn:
        conn.close()
        return jsonify({"status": "healthy", "service": "API 3 - Auth Service"}), 200
    return jsonify({"status": "unhealthy", "error": "Database connection failed"}), 503


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    required = ["username", "email", "password"]
    if not all(f in data for f in required):
        return jsonify({"error": f"Missing required fields: {required}"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 503

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT email FROM users WHERE email = %s", (data["email"],))
        if cursor.fetchone():
            return jsonify({"error": "User already exists"}), 400

        cursor.execute("""
            INSERT INTO users (username, email, password_hash)
            VALUES (%s, %s, %s)
        """, (data["username"], data["email"], hash_password(data["password"])))

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"message": "User registered successfully"}), 201

    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 500


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    required = ["email", "password"]
    if not all(f in data for f in required):
        return jsonify({"error": f"Missing required fields: {required}"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 503

    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM users WHERE email = %s", (data["email"],))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if not user:
            return jsonify({"error": "User not found"}), 404

        if not verify_password(data["password"], user["password_hash"]):
            return jsonify({"error": "Invalid password"}), 400

        token = create_token({"email": user["email"]})
        return jsonify({"message": "Login successful", "token": token}), 200

    except Exception as e:
        conn.close()
        return jsonify({"error": str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    init_database()
    app.run(host="0.0.0.0", port=8002, debug=False)