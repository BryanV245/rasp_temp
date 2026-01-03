from flask import Flask, request, jsonify
from datetime import datetime
from dotenv import load_dotenv
import os

from pydantic import BaseModel, ValidationError, Field, confloat

load_dotenv()
API_KEY = os.getenv("API_KEY")

app = Flask(__name__)

class BMEReading(BaseModel):
    temp_c: confloat(ge=-40, le=85)          # typical BME280 range
    humidity_pct: confloat(ge=0, le=100)
    pressure_hpa: confloat(ge=300, le=1100)  # sane atmospheric range
    ts: float = Field(..., gt=0)

@app.post("/bme280")
def bme280():
    # 1) API key check
    key = request.headers.get("X-API-Key")
    if not API_KEY or key != API_KEY:
        return jsonify({"ok": False, "error": "unauthorized"}), 401

    # 2) Parse JSON
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"ok": False, "error": "invalid_json"}), 400

    # 3) Validate with Pydantic
    try:
        reading = BMEReading.model_validate(payload)
    except ValidationError as e:
        return jsonify({"ok": False, "error": "validation_error", "details": e.errors()}), 400

    # 4) Use validated data
    print(f"[{datetime.now().isoformat(timespec='seconds')}] {reading.model_dump()}")
    return jsonify(ok=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)