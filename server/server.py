from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
from dotenv import load_dotenv
import os

from pydantic import BaseModel, ValidationError, Field, confloat
import pymysql

load_dotenv()
API_KEY = os.getenv("API_KEY")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "bme_db")
DB_USER = os.getenv("DB_USER", "bme_user")
DB_PASS = os.getenv("DB_PASS", "")

app = Flask(
    __name__,
    static_folder="../client/dist",
    static_url_path="")

CORS(app, resources={
    r"/readings/*": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173"]},
})


class BMEReading(BaseModel):
    temp_c: confloat(ge=-40, le=85)
    humidity_pct: confloat(ge=0, le=100)
    pressure_hpa: confloat(ge=300, le=1100)
    ts: float = Field(..., gt=0)

def get_conn():
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
    )

@app.route("/rasp_temp/", defaults={"path": ""})
@app.route("/rasp_temp/<path:path>")
def serve_frontend(path):
    # If the requested path is a real file in dist, serve it.
    full_path = os.path.join(app.static_folder, path)
    if path and os.path.exists(full_path):
        return app.send_static_file(path)
    # Otherwise serve index.html for SPA routes
    return app.send_static_file("index.html")


@app.get("/readings/latest")
def readings_latest():
    limit = request.args.get("limit", default=50, type=int)
    limit = max(1, min(limit, 1000))  # clamp 1..1000

    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, created_at, ts, temp_c, humidity_pct, pressure_hpa
                FROM readings
                ORDER BY id DESC
                LIMIT %s
                """,
                (limit,),
            )
            rows = cur.fetchall()
        conn.close()
    except Exception as e:
        return jsonify({"ok": False, "error": "db_error", "details": str(e)}), 500

    # return ascending so charts plot left->right naturally
    rows.reverse()
    return jsonify({"ok": True, "count": len(rows), "rows": rows})


@app.get("/readings/range")
def readings_range():
    minutes = request.args.get("minutes", default=60, type=int)
    minutes = max(1, min(minutes, 7 * 24 * 60))  # clamp 1 minute .. 7 days

    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, created_at, ts, temp_c, humidity_pct, pressure_hpa
                FROM readings
                WHERE created_at >= NOW() - INTERVAL %s MINUTE
                ORDER BY id ASC
                """,
                (minutes,),
            )
            rows = cur.fetchall()
        conn.close()
    except Exception as e:
        return jsonify({"ok": False, "error": "db_error", "details": str(e)}), 500

    return jsonify({"ok": True, "count": len(rows), "rows": rows})


@app.post("/bme280")
def bme280():
    # 1) API key
    key = request.headers.get("X-API-Key")
    if not API_KEY or key != API_KEY:
        return jsonify({"ok": False, "error": "unauthorized"}), 401

    # 2) JSON
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"ok": False, "error": "invalid_json"}), 400

    # 3) Validate
    try:
        reading = BMEReading.model_validate(payload)
    except ValidationError as e:
        return jsonify({"ok": False, "error": "validation_error", "details": e.errors()}), 400

    data = reading.model_dump()

    # 4) Insert into MySQL
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO readings (ts, temp_c, humidity_pct, pressure_hpa)
                VALUES (%s, %s, %s, %s)
                """,
                (data["ts"], data["temp_c"], data["humidity_pct"], data["pressure_hpa"]),
            )
        conn.close()
    except Exception as e:
        return jsonify({"ok": False, "error": "db_error", "details": str(e)}), 500

    print(f"[{datetime.now().isoformat(timespec='seconds')}] inserted {data}")
    return jsonify(ok=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug = True)
