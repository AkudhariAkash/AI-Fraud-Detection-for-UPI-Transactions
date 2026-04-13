# feature-service/db.py

import psycopg2
from psycopg2 import pool
import logging
import os

# -----------------------------
# Logging Setup
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Database Config
# -----------------------------
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "database": os.getenv("DB_NAME", "upi_fraud"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "port": int(os.getenv("DB_PORT", "5432")),
}

# -----------------------------
# Connection Pool
# -----------------------------
try:
    connection_pool = psycopg2.pool.SimpleConnectionPool(
        1,   # min connections
        10,  # max connections
        **DB_CONFIG
    )
    logging.info("✅ PostgreSQL connection pool created")
except Exception as e:
    logging.error(f"❌ Error creating connection pool: {e}")
    connection_pool = None


# -----------------------------
# Get Connection
# -----------------------------
def get_connection():
    try:
        if connection_pool:
            return connection_pool.getconn()
        else:
            raise Exception("Connection pool not initialized")
    except Exception as e:
        logging.error(f"❌ Failed to get DB connection: {e}")
        return None


# -----------------------------
# Release Connection
# -----------------------------
def release_connection(conn):
    try:
        if connection_pool and conn:
            connection_pool.putconn(conn)
    except Exception as e:
        logging.error(f"❌ Failed to release connection: {e}")


# -----------------------------
# Execute Query
# -----------------------------
def execute_query(query, params=None):
    conn = None
    try:
        conn = get_connection()
        if conn is None:
            return None

        cursor = conn.cursor()
        cursor.execute(query, params)

        # If SELECT query
        if query.strip().lower().startswith("select"):
            result = cursor.fetchall()
        else:
            conn.commit()
            result = None

        cursor.close()
        return result

    except Exception as e:
        logging.error(f"❌ DB Query Error: {e}")
        return None

    finally:
        if conn:
            release_connection(conn)


# -----------------------------
# Close Pool (on shutdown)
# -----------------------------
def close_pool():
    try:
        if connection_pool:
            connection_pool.closeall()
            logging.info("🛑 Connection pool closed")
    except Exception as e:
        logging.error(f"❌ Error closing pool: {e}")
