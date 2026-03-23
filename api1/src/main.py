"""
API 1 - Restaurant Location Service
This service manages restaurant locations using OpenStreetMap (OSM) data and PostGIS
Database: Database 1 (isolated - never connects to other databases)
"""

import os
import json
import logging
from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
import requests

# Load environment variables from .env file
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database connection parameters (API 1 uses Database 1 ONLY)
DB_HOST = os.getenv('DB1_HOST', 'localhost')
DB_PORT = os.getenv('DB1_PORT', '5432')
DB_NAME = os.getenv('DB1_NAME', 'restaurant_db')
DB_USER = os.getenv('DB1_USER', 'api1_user')
DB_PASSWORD = os.getenv('DB1_PASSWORD', 'secure_password')

# Overpass API configuration
OVERPASS_API_URL = "https://overpass-api.de/api/interpreter"


def get_db_connection():
    """
    Establish connection to Database 1 (API 1's isolated database)
    """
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
    """
    Initialize the database schema if it doesn't exist
    """
    conn = get_db_connection()
    if not conn:
        logger.warning("Could not initialize database - connection failed")
        return
    
    try:
        cursor = conn.cursor()
        
        # Enable PostGIS extension
        cursor.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
        
        # Create restaurants table with GIS support
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS restaurants (
                id SERIAL PRIMARY KEY,
                osm_id BIGINT UNIQUE,
                name VARCHAR(255) NOT NULL,
                cuisine VARCHAR(255),
                latitude DECIMAL(9, 6),
                longitude DECIMAL(9, 6),
                location GEOGRAPHY(POINT, 4326),
                address TEXT,
                opening_hours TEXT,
                phone VARCHAR(20),
                website VARCHAR(255),
                rating DECIMAL(2, 1),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Create index for faster geographic queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_location 
            ON restaurants USING GIST(location);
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
    """
    Health check endpoint for Docker HEALTHCHECK
    """
    try:
        conn = get_db_connection()
        if conn:
            conn.close()
            return jsonify({"status": "healthy", "service": "API 1 - Restaurant Location Service"}), 200
        else:
            return jsonify({"status": "unhealthy", "error": "Database connection failed"}), 503
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({"status": "unhealthy", "error": str(e)}), 503


@app.route('/api/restaurants', methods=['GET'])
def get_restaurants():
    """
    Get all restaurants from Database 1
    Query parameters:
    - cuisine: filter by cuisine type
    - city: filter by city from address field
    - min_lat, max_lat, min_lon, max_lon: bounding box filter
    - limit: number of results (default: 50)
    - offset: pagination offset (default: 0)
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        cuisine = request.args.get('cuisine', None)
        city = request.args.get('city', None)
        min_lat = request.args.get('min_lat', type=float)
        max_lat = request.args.get('max_lat', type=float)
        min_lon = request.args.get('min_lon', type=float)
        max_lon = request.args.get('max_lon', type=float)
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        base_query = """
            SELECT id, osm_id, name, cuisine, latitude, longitude,
                   address, opening_hours, phone, website, rating
            FROM restaurants
        """
        where_clauses = []
        params = []

        if cuisine:
            where_clauses.append("cuisine ILIKE %s")
            params.append(f"%{cuisine}%")
        if city:
            where_clauses.append("address ILIKE %s")
            params.append(f"%{city}%")
        if min_lat is not None:
            where_clauses.append("latitude >= %s")
            params.append(min_lat)
        if max_lat is not None:
            where_clauses.append("latitude <= %s")
            params.append(max_lat)
        if min_lon is not None:
            where_clauses.append("longitude >= %s")
            params.append(min_lon)
        if max_lon is not None:
            where_clauses.append("longitude <= %s")
            params.append(max_lon)

        if where_clauses:
            base_query += " WHERE " + " AND ".join(where_clauses)

        base_query += " ORDER BY name LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        cursor.execute(base_query, tuple(params))
        
        restaurants = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "data": restaurants}), 200
    
    except Exception as e:
        logger.error(f"Error fetching restaurants: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/restaurants/<int:restaurant_id>', methods=['GET'])
def get_restaurant(restaurant_id):
    """
    Get a specific restaurant by ID from Database 1
    """
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT * FROM restaurants WHERE id = %s
        """, (restaurant_id,))
        
        restaurant = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if restaurant:
            return jsonify({"success": True, "data": restaurant}), 200
        else:
            return jsonify({"error": "Restaurant not found"}), 404
    
    except Exception as e:
        logger.error(f"Error fetching restaurant: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/restaurants/search/nearby', methods=['GET'])
def search_nearby():
    """
    Search for restaurants nearby a given location. 
    HYBRID MODE: If nothing is found in DB, automatically sync from OSM.
    """
    try:
        lat = request.args.get('latitude', type=float)
        lon = request.args.get('longitude', type=float)
        radius = request.args.get('radius', 5000, type=int) # default 5km
        
        if lat is None or lon is None:
            return jsonify({"error": "latitude and longitude are required"}), 400
        
        # 1. Search in local DB
        restaurants = _get_nearby_from_db(lat, lon, radius)
        
        # 2. AUTO-SYNC: If empty, sync from OSM once
        if not restaurants:
            logger.info(f"DB empty for location ({lat}, {lon}). Syncing from OSM...")
            # We call our internal sync logic (radius translated from m to km)
            # This might take some time (sync_osm_worker is a simplified version of sync_osm_data)
            _perform_sync_internal(lat, lon, radius / 1000)
            
            # 3. Retry search after sync
            restaurants = _get_nearby_from_db(lat, lon, radius)
        
        return jsonify({
            "success": True, 
            "count": len(restaurants), 
            "data": restaurants,
            "cached": len(restaurants) > 0
        }), 200
    
    except Exception as e:
        logger.error(f"Error searching nearby restaurants: {e}")
        return jsonify({"error": str(e)}), 500


def _get_nearby_from_db(lat, lon, radius_meters):
    """Helper to query the local database for nearby spots"""
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        # Using Haversine formula for compatibility
        cursor.execute("""
            SELECT id, osm_id, name, cuisine, latitude, longitude,
                   address, phone, website, rating,
                   (
                       6371000 * acos(
                           cos(radians(%s)) * cos(radians(latitude::double precision))
                           * cos(radians(longitude::double precision) - radians(%s))
                           + sin(radians(%s)) * sin(radians(latitude::double precision))
                       )
                   ) AS distance_meters
            FROM restaurants
            WHERE (
                6371000 * acos(
                    cos(radians(%s)) * cos(radians(latitude::double precision))
                    * cos(radians(longitude::double precision) - radians(%s))
                    + sin(radians(%s)) * sin(radians(latitude::double precision))
                )
            ) <= %s
            ORDER BY distance_meters
            LIMIT 50
        """, (lat, lon, lat, lat, lon, lat, radius_meters))
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    except Exception as e:
        logger.error(f"DB search failed: {e}")
        return []


def _perform_sync_internal(lat, lon, radius_km):
    """Internal helper to call OSM sync without HTTP overhead"""
    # Simply reuse the logic from the POST endpoint but in a simpler way
    # This keeps things DRY and allows us to call it from both routes.
    # To keep this snippet simple, we assume the POST endpoint logic is available 
    # as a shared function or we just call the OSM API here.
    try:
        bbox = f"{lat - radius_km/111},{lon - radius_km/111},{lat + radius_km/111},{lon + radius_km/111}"
        query = f"[out:json][timeout:180][bbox:{bbox}];(node['amenity'='restaurant'];way['amenity'='restaurant'];);out center;"
        
        response = requests.post(OVERPASS_API_URL, data=query, timeout=200)
        response.raise_for_status()
        osm_data = response.json()
        
        conn = get_db_connection()
        if not conn: return
        cursor = conn.cursor()
        
        for element in osm_data.get('elements', []):
            try:
                osm_id = element['id']
                tags = element.get('tags', {})
                name = tags.get('name', 'Unknown')[:255]
                cuisine = tags.get('cuisine', '')[:255]
                latitude = element.get('center', {}).get('lat') or element.get('lat')
                longitude = element.get('center', {}).get('lon') or element.get('lon')
                
                if not latitude or not longitude: continue
                
                address = tags.get('addr:full', f"{tags.get('addr:street', '')} {tags.get('addr:city', '')}".strip())
                phone = tags.get('phone', '')[:20]
                website = tags.get('website', '')[:255]
                opening_hours = tags.get('opening_hours', '')
                
                cursor.execute("""
                    INSERT INTO restaurants (osm_id, name, cuisine, latitude, longitude, 
                                           address, phone, website, opening_hours)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (osm_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP
                """, (osm_id, name, cuisine, latitude, longitude, address, phone, website, opening_hours))
            except: continue
        
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        logger.error(f"Internal sync failed: {e}")


@app.route('/api/restaurants/osm/sync', methods=['POST'])
def sync_osm_data():
    """
    Sync restaurant data from OpenStreetMap (Overpass API) to Database 1
    Request body:
    - latitude: center latitude for search
    - longitude: center longitude for search
    - radius: search radius in km (default: 5)
    - cuisine: specific cuisine filter (optional)
    """
    try:
        data = request.get_json() or {}
        lat = data.get('latitude')
        lon = data.get('longitude')
        radius = data.get('radius', 5)
        cuisine = data.get('cuisine')
        
        if lat is None or lon is None:
            return jsonify({"error": "latitude and longitude are required"}), 400
        
        # Build Overpass query
        bbox = f"{lat - radius/111},{lon - radius/111},{lat + radius/111},{lon + radius/111}"
        
        if cuisine:
            query = f"""
            [out:json][timeout:180][bbox:{bbox}];
            (
                node["amenity"="restaurant"]["cuisine"~"{cuisine}"];
                way["amenity"="restaurant"]["cuisine"~"{cuisine}"];
            );
            out center;
            """
        else:
            query = f"""
            [out:json][timeout:180][bbox:{bbox}];
            (
                node["amenity"="restaurant"];
                way["amenity"="restaurant"];
            );
            out center;
            """
        
        # Query Overpass API with longer timeout
        logger.info(f"Querying Overpass API for restaurants around ({lat}, {lon}) with 180s timeout")
        response = requests.post(OVERPASS_API_URL, data=query, timeout=200)
        response.raise_for_status()
        
        osm_data = response.json()
        
        # Insert restaurants into Database 1
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503
        
        cursor = conn.cursor()
        inserted_count = 0
        
        for element in osm_data.get('elements', []):
            try:
                osm_id = element['id']
                name = element.get('tags', {}).get('name', 'Unknown')[:255]
                cuisine_type = element.get('tags', {}).get('cuisine', '')[:255]
                
                # Get center point
                if 'center' in element:
                    latitude = element['center']['lat']
                    longitude = element['center']['lon']
                else:
                    latitude = element.get('lat')
                    longitude = element.get('lon')
                
                if not latitude or not longitude:
                    continue
                
                tags = element.get('tags', {})
                address = tags.get('addr:full', '')
                if not address:
                    house_number = tags.get('addr:housenumber', '').strip()
                    street = tags.get('addr:street', '').strip()
                    city = tags.get('addr:city', '').strip()
                    parts = [p for p in [house_number, street, city] if p]
                    if parts:
                        address = ', '.join(parts)
                    elif city:
                        address = city
                phone = element.get('tags', {}).get('phone', '')[:20]
                website = element.get('tags', {}).get('website', '')[:255]
                opening_hours = element.get('tags', {}).get('opening_hours', '')
                
                # Insert or update restaurant
                cursor.execute("""
                    INSERT INTO restaurants (osm_id, name, cuisine, latitude, longitude, 
                                           address, phone, website, opening_hours)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (osm_id) DO UPDATE
                    SET name = EXCLUDED.name,
                        cuisine = EXCLUDED.cuisine,
                        latitude = EXCLUDED.latitude,
                        longitude = EXCLUDED.longitude,
                        address = EXCLUDED.address,
                        phone = EXCLUDED.phone,
                        website = EXCLUDED.website,
                        opening_hours = EXCLUDED.opening_hours,
                        updated_at = CURRENT_TIMESTAMP
                """, (osm_id, name, cuisine_type, latitude, longitude,
                      address, phone, website, opening_hours))
                
                inserted_count += 1
            
            except Exception as e:
                conn.rollback()
                logger.warning(f"Failed to insert restaurant {osm_id}: {e}")
                continue
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f"Synced {inserted_count} restaurants from OSM")
        return jsonify({"success": True, "synced": inserted_count}), 200
    
    except requests.exceptions.RequestException as e:
        logger.error(f"Overpass API request failed: {e}")
        return jsonify({"error": f"Overpass API error: {str(e)}"}), 503
    except Exception as e:
        logger.error(f"Error syncing OSM data: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/restaurants/osm/sync/area', methods=['POST'])
def sync_area_data():
    """
    ULTIMATE SYNC: Sync ALL restaurants from OSM for a country or region.
    Using the user's optimized query for nodes, ways and relations.
    """
    try:
        data = request.get_json() or {}
        area_name = data.get('area_name', 'France')
        
        # Determine admin level (2 for countries, 4 for regions)
        # France is Level 2. Île-de-France is Level 4.
        admin_level = 2 if area_name.lower() == 'france' else 4
        
        # Build the user's "Ultimate Query"
        query = f"""
        [out:json][timeout:900][maxsize:1073741824];
        area["name"="{area_name}"]["admin_level"="{admin_level}"]->.searchArea;
        (
          nwr["amenity"="restaurant"](area.searchArea);
        );
        out center;
        """
        
        logger.info(f"🚀 ULTIMATE SYNC: Fetching EVERYTHING for '{area_name}' (timeout: 900s). This may take several minutes...")
        
        # Send query to Overpass
        response = requests.post(OVERPASS_API_URL, data=query, timeout=910)
        response.raise_for_status()
        
        osm_data = response.json()
        elements = osm_data.get('elements', [])
        logger.info(f"✅ Success! OSM returned {len(elements)} items. Now inserting into local DB...")
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503
        
        cursor = conn.cursor()
        inserted_count = 0
        
        # Insertion loop with ON CONFLICT to avoid duplicates
        for element in elements:
            try:
                osm_id = element['id']
                tags = element.get('tags', {})
                name = tags.get('name', 'Unknown')[:255]
                cuisine = tags.get('cuisine', '')[:255]
                
                # Use center if available (for ways/relations), otherwise lat/lon
                latitude = element.get('center', {}).get('lat') or element.get('lat')
                longitude = element.get('center', {}).get('lon') or element.get('lon')
                
                if not latitude or not longitude: continue
                
                address = tags.get('addr:full', f"{tags.get('addr:street', '')} {tags.get('addr:city', '')}".strip())
                phone = tags.get('phone', '')[:20]
                website = tags.get('website', '')[:255]
                opening_hours = tags.get('opening_hours', '')
                
                cursor.execute("""
                    INSERT INTO restaurants (osm_id, name, cuisine, latitude, longitude, 
                                           address, phone, website, opening_hours)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (osm_id) DO UPDATE SET 
                        updated_at = CURRENT_TIMESTAMP
                """, (osm_id, name, cuisine, latitude, longitude,
                      address, phone, website, opening_hours))
                
                inserted_count += 1
                
                # Commit every 1000 items to keep memory low
                if inserted_count % 1000 == 0:
                    conn.commit()
            except: continue
            
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f"🏆 COMPLETE! {inserted_count} restaurants are now in your local database.")
        return jsonify({"success": True, "area": area_name, "synced": inserted_count}), 200
        
    except Exception as e:
        logger.error(f"Ultimate Sync failed: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/restaurants', methods=['POST'])
def create_restaurant():
    """
    Manually create a restaurant entry in Database 1
    """
    try:
        data = request.get_json() or {}
        
        required_fields = ['name', 'latitude', 'longitude']
        if not all(field in data for field in required_fields):
            return jsonify({"error": f"Missing required fields: {required_fields}"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503
        
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO restaurants (name, cuisine, latitude, longitude, 
                                    address, phone, website, opening_hours)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id, name, latitude, longitude
        """, (data.get('name'), data.get('cuisine'), 
              data['latitude'], data['longitude'],
              data.get('address'), data.get('phone'), 
              data.get('website'), data.get('opening_hours')))
        
        restaurant = cursor.fetchone()
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "data": restaurant}), 201
    
    except Exception as e:
        logger.error(f"Error creating restaurant: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """
    Get statistics about restaurants in Database 1
    """
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 503
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("""
            SELECT 
                COUNT(*) as total_restaurants,
                COUNT(DISTINCT cuisine) as unique_cuisines,
                AVG(rating) as avg_rating,
                MAX(rating) as max_rating,
                MIN(rating) as min_rating
            FROM restaurants
        """)
        
        stats = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "data": stats}), 200
    
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({"error": str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == '__main__':
    # Initialize database on startup
    init_database()
    
    # Run Flask app
    logger.info("Starting API 1 - Restaurant Location Service")
    app.run(host='0.0.0.0', port=8000, debug=False)
