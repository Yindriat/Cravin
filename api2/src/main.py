from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor
import os
import logging

load_dotenv()

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_HOST = os.getenv('DB2_HOST', 'localhost')
DB_PORT = os.getenv('DB2_PORT', '5432')
DB_NAME = os.getenv('DB2_NAME', 'user_db')
DB_USER = os.getenv('DB2_USER', 'api2_user')
DB_PASSWORD = os.getenv('DB2_PASSWORD', 'secure_password')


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
    except psycopg2.Error as e:
        logger.error(f"Database connection failed: {e}")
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
                username VARCHAR(100) UNIQUE NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id),
                restaurant_osm_id BIGINT NOT NULL,
                rating INTEGER CHECK (rating >= 1 AND rating <= 5),
                comment TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id),
                restaurant_osm_id BIGINT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, restaurant_osm_id)
            );
        """)

        conn.commit()
        logger.info("Database initialized successfully")
    except psycopg2.Error as e:
        logger.error(f"Database initialization failed: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()


@app.route('/health', methods=['GET'])
def health_check():
    try:
        conn = get_db_connection()
        if conn:
            conn.close()
            return jsonify({"status": "healthy", "service": "API 2 - User & Review Service"}), 200
        return jsonify({"status": "unhealthy", "error": "Database connection failed"}), 503
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 503


@app.route('/api/users', methods=['POST'])
def create_user():
    try:
        data = request.get_json() or {}
        required = ['username', 'email', 'password_hash']
        if not all(f in data for f in required):
            return jsonify({"error": f"Missing required fields: {required}"}), 400

        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503

        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (username, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id, username, email
        """, (data['username'], data['email'], data['password_hash']))

        user = cursor.fetchone()
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": user}), 201

    except Exception as e:
        logger.error(f"Error creating user: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503

        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT id, username, email, created_at FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user:
            return jsonify({"success": True, "data": user}), 200
        return jsonify({"error": "User not found"}), 404

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/users/by-email/<string:email>', methods=['GET'])
def get_user_by_email(email):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503

        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT id, username, email, created_at FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user:
            return jsonify({"success": True, "data": user}), 200
        return jsonify({"error": "User not found"}), 404

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/reviews', methods=['POST'])
def create_review():
    try:
        data = request.get_json() or {}
        required = ['user_id', 'restaurant_osm_id', 'rating']
        if not all(f in data for f in required):
            return jsonify({"error": f"Missing required fields: {required}"}), 400

        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503

        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO reviews (user_id, restaurant_osm_id, rating, comment)
            VALUES (%s, %s, %s, %s)
            RETURNING id, user_id, restaurant_osm_id, rating, comment
        """, (data['user_id'], data['restaurant_osm_id'], data['rating'], data.get('comment')))

        review = cursor.fetchone()
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": review}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/reviews/<int:restaurant_osm_id>', methods=['GET'])
def get_reviews(restaurant_osm_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503

        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT r.id, u.username, r.rating, r.comment, r.created_at
            FROM reviews r
            JOIN users u ON r.user_id = u.id
            WHERE r.restaurant_osm_id = %s
            ORDER BY r.created_at DESC
        """, (restaurant_osm_id,))

        reviews = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": reviews}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/favorites', methods=['POST'])
def add_favorite():
    try:
        data = request.get_json() or {}
        required = ['user_id', 'restaurant_osm_id']
        if not all(f in data for f in required):
            return jsonify({"error": f"Missing required fields: {required}"}), 400

        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503

        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO favorites (user_id, restaurant_osm_id)
            VALUES (%s, %s)
            ON CONFLICT DO NOTHING
            RETURNING id, user_id, restaurant_osm_id
        """, (data['user_id'], data['restaurant_osm_id']))

        fav = cursor.fetchone()
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": fav}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/favorites/<int:user_id>', methods=['GET'])
def get_favorites(user_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503

        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT id, restaurant_osm_id, created_at
            FROM favorites
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (user_id,))

        favorites = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": favorites}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == '__main__':
    init_database()
    logger.info("Starting API 2 - User & Review Service")
    app.run(host='0.0.0.0', port=8001, debug=False)