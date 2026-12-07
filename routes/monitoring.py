from flask import Blueprint, request, jsonify
from database import get_db
from routes.auth import login_required

from services.blynk_service import (
    get_incubator_data,
    is_hardware_connected
)

import math
import threading
import time


monitoring_bp = Blueprint("monitoring", __name__)

DEVICE_ID = "incubator-01"

# Thời gian đồng bộ Blynk và thời gian xác định mất kết nối
BLYNK_SYNC_INTERVAL = 10
DEVICE_OFFLINE_SECONDS = 30

_worker_thread = None
_worker_lock = threading.Lock()


# =========================================================
# 1. CÁC HÀM HỖ TRỢ
# =========================================================

def parse_number(value):
    if value is None:
        raise ValueError("Du lieu so bi thieu")

    number = float(value)

    if not math.isfinite(number):
        raise ValueError("Du lieu so khong hop le")

    return number


def parse_bool(value):
    return str(value).strip().lower() in (
        "1", "true", "on"
    )


def create_sensor_alert(connection, message):
    existing = connection.execute(
        """
        SELECT alert_id
        FROM alerts
        WHERE alert_type = 'SENSOR_ERROR'
          AND message = ?
          AND created_at >= datetime('now', '-5 minutes')
        LIMIT 1
        """,
        (message,)
    ).fetchone()

    if not existing:
        connection.execute(
            """
            INSERT INTO alerts (alert_type, message)
            VALUES (?, ?)
            """,
            ("SENSOR_ERROR", message)
        )


# =========================================================
# 2. ĐỒNG BỘ DỮ LIỆU BLYNK VÀO SQLITE
# =========================================================

def sync_blynk_to_database(connection, data):
    """
    Đồng bộ dữ liệu từ Blynk vào SQLite.

    Quan trọng:
    - Cập nhật last_seen ngay khi xác nhận ESP32 Online.
    - Không phụ thuộc vào tình trạng cảm biến DHT22.
    - Nếu cảm biến lỗi, ESP32 vẫn được ghi nhận là Online.
    """

    if not isinstance(data, dict):
        raise ValueError("Du lieu Blynk khong hop le")

    # Đọc trạng thái cảm biến trước
    sensor_value = str(
        data.get("V9", "")
    ).strip().strip('"').lower()

    sensor_status = (
        "OK" if sensor_value == "ok" else "ERROR"
    )

    # Đọc trạng thái quạt, sưởi và chế độ
    fan_status = int(parse_bool(data.get("V2")))
    heater_status = int(parse_bool(data.get("V7")))

    mode = (
        "AUTO"
        if parse_bool(data.get("V3"))
        else "MANUAL"
    )

    # Đọc nhiệt độ cài đặt V5
    # Nếu V5 lỗi thì giữ nguyên giá trị cài đặt trong SQLite.
    try:
        target_temperature = parse_number(data.get("V5"))

        if not 0 <= target_temperature <= 80:
            raise ValueError("Nhiet do cai dat khong hop le")

    except (TypeError, ValueError):
        target_temperature = None

    # Nếu Blynk báo cảm biến OK, kiểm tra dữ liệu DHT22
    temperature = None
    humidity = None

    if sensor_status == "OK":
        try:
            temperature = parse_number(data.get("V0"))
            humidity = parse_number(data.get("V1"))

            if not -40 <= temperature <= 80:
                raise ValueError("Nhiet do nam ngoai pham vi DHT22")

            if not 0 <= humidity <= 100:
                raise ValueError("Do am nam ngoai pham vi hop le")

        except (TypeError, ValueError):
            sensor_status = "ERROR"
            temperature = None
            humidity = None

    # Cập nhật trạng thái thiết bị và heartbeat.
    # last_seen được cập nhật kể cả khi cảm biến đang ERROR.
    connection.execute(
        """
        UPDATE device_states
        SET fan_status = ?,
            heater_status = ?,
            mode = ?,
            sensor_status = ?,
            last_seen = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE device_id = ?
        """,
        (
            fan_status,
            heater_status,
            mode,
            sensor_status,
            DEVICE_ID
        )
    )

    # Chỉ cập nhật V5 nếu giá trị hợp lệ
    if target_temperature is not None:
        connection.execute(
            """
            INSERT INTO incubator_settings (
                target_temperature,
                updated_at
            )
            SELECT ?, CURRENT_TIMESTAMP
            WHERE NOT EXISTS (
                SELECT 1 FROM incubator_settings
            )
            """,
            (target_temperature,)
        )

        connection.execute(
            """
            UPDATE incubator_settings
            SET target_temperature = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE setting_id = (
                SELECT setting_id
                FROM incubator_settings
                ORDER BY setting_id DESC
                LIMIT 1
            )
            """,
            (target_temperature,)
        )

    # Lưu dữ liệu cảm biến nếu cảm biến hoạt động bình thường
    if sensor_status == "OK":
        connection.execute(
            """
            INSERT INTO sensor_readings (
                device_id,
                temperature,
                humidity
            )
            SELECT ?, ?, ?
            WHERE NOT EXISTS (
                SELECT 1
                FROM sensor_readings
                WHERE device_id = ?
                  AND created_at >= datetime('now', '-5 seconds')
            )
            """,
            (
                DEVICE_ID,
                temperature,
                humidity,
                DEVICE_ID
            )
        )

    else:
        create_sensor_alert(
            connection,
            "ESP32 thong bao cam bien DHT22 bi loi"
        )

    connection.commit()

    return sensor_status


# =========================================================
# 3. LUỒNG NỀN ĐỒNG BỘ BLYNK
# =========================================================

def sync_blynk_once():
    """
    Thực hiện một lần kiểm tra ESP32 và đồng bộ dữ liệu.
    """

    connection = None

    try:
        # Kiểm tra ESP32 trên Blynk Cloud
        online = is_hardware_connected()

        if not online:
            print("[BLYNK] ESP32 dang OFFLINE")
            return

        # ESP32 Online: lấy các Virtual Pin
        data = get_incubator_data()

        if not data:
            print("[BLYNK] Khong lay duoc du lieu")
            return

        connection = get_db()

        sensor_status = sync_blynk_to_database(
            connection,
            data
        )

        print(
            f"[BLYNK SYNC] Online | Sensor: {sensor_status} "
            f"| Temp: {data.get('V0')} "
            f"| Humidity: {data.get('V1')}"
        )

    except Exception as error:
        # Lỗi gọi Cloud không đồng nghĩa ESP32 chắc chắn mất kết nối.
        # Không cập nhật last_seen khi chưa xác nhận được kết nối.
        print("[BLYNK SYNC ERROR]", error)

        if connection:
            connection.rollback()

    finally:
        if connection:
            connection.close()


def blynk_sync_worker():
    """
    Chạy nền liên tục, không phụ thuộc người dùng đang mở trang nào.
    """

    print("[BLYNK WORKER] Da khoi dong")

    while True:
        sync_blynk_once()
        time.sleep(BLYNK_SYNC_INTERVAL)


def start_blynk_sync_worker():
    """
    Khởi động worker một lần trong mỗi tiến trình Flask.
    """

    global _worker_thread

    with _worker_lock:
        if _worker_thread and _worker_thread.is_alive():
            return

        _worker_thread = threading.Thread(
            target=blynk_sync_worker,
            daemon=True,
            name="BlynkSyncWorker"
        )

        _worker_thread.start()


# =========================================================
# 4. API NHẬN DỮ LIỆU CẢM BIẾN TỪ ESP32
# =========================================================

@monitoring_bp.route(
    "/api/device/sensor-data",
    methods=["POST"]
)
def receive_sensor_data():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Du lieu JSON khong hop le"
        }), 400

    if data.get("device_id") != DEVICE_ID:
        return jsonify({
            "success": False,
            "message": "Thiet bi khong ton tai"
        }), 404

    sensor_status = data.get("sensor_status", "OK")

    if sensor_status not in ["OK", "ERROR"]:
        return jsonify({
            "success": False,
            "message": "Trang thai cam bien khong hop le"
        }), 400

    connection = get_db()

    try:
        if sensor_status == "ERROR":

            connection.execute(
                """
                UPDATE device_states
                SET sensor_status = 'ERROR',
                    last_seen = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE device_id = ?
                """,
                (DEVICE_ID,)
            )

            create_sensor_alert(
                connection,
                "ESP32 thong bao cam bien DHT22 bi loi"
            )

            connection.commit()

            return jsonify({
                "success": True,
                "message": "Da ghi nhan loi cam bien"
            }), 200

        temperature = parse_number(data.get("temperature"))
        humidity = parse_number(data.get("humidity"))

        if not -40 <= temperature <= 80:
            raise ValueError(
                "Nhiet do nam ngoai pham vi DHT22"
            )

        if not 0 <= humidity <= 100:
            raise ValueError(
                "Do am nam ngoai pham vi hop le"
            )

        connection.execute(
            """
            INSERT INTO sensor_readings (
                device_id,
                temperature,
                humidity
            )
            VALUES (?, ?, ?)
            """,
            (DEVICE_ID, temperature, humidity)
        )

        connection.execute(
            """
            UPDATE device_states
            SET sensor_status = 'OK',
                last_seen = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE device_id = ?
            """,
            (DEVICE_ID,)
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Da nhan du lieu cam bien",
            "temperature": temperature,
            "humidity": humidity
        }), 201

    except ValueError as error:
        connection.rollback()

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    finally:
        connection.close()


# =========================================================
# 5. API DASHBOARD - CHỈ ĐỌC SQLITE
# =========================================================

@monitoring_bp.route(
    "/api/monitoring/latest",
    methods=["GET"]
)
@login_required
def get_latest_data():

    connection = get_db()

    try:
        # Lấy dữ liệu cảm biến mới nhất
        reading = connection.execute(
            """
            SELECT temperature, humidity, created_at
            FROM sensor_readings
            WHERE device_id = ?
            ORDER BY reading_id DESC
            LIMIT 1
            """,
            (DEVICE_ID,)
        ).fetchone()

        # Lấy trạng thái thiết bị và xác định Online/Offline
        device = connection.execute(
            """
            SELECT
                sensor_status,
                last_seen,
                fan_status,
                heater_status,
                mode,
                CASE
                    WHEN last_seen IS NOT NULL
                     AND (
                         julianday('now') - julianday(last_seen)
                     ) * 86400 <= ?
                    THEN 1
                    ELSE 0
                END AS online
            FROM device_states
            WHERE device_id = ?
            """,
            (
                DEVICE_OFFLINE_SECONDS,
                DEVICE_ID
            )
        ).fetchone()

        # Lấy nhiệt độ cài đặt V5
        setting = connection.execute(
            """
            SELECT target_temperature
            FROM incubator_settings
            ORDER BY setting_id DESC
            LIMIT 1
            """
        ).fetchone()

        online = bool(device["online"]) if device else False

        result = {
            "success": True,
            "online": online,

            "sensor_status": (
                device["sensor_status"]
                if device else "UNKNOWN"
            ),

            "temperature": None,
            "humidity": None,
            "created_at": None,

            "fan_status": (
                bool(device["fan_status"])
                if device else False
            ),

            "heater_status": (
                bool(device["heater_status"])
                if device else False
            ),

            "mode": (
                device["mode"]
                if device else "AUTO"
            ),

            "target_temperature": (
                setting["target_temperature"]
                if setting else 38.0
            )
        }

        # Chỉ hiển thị dữ liệu cảm biến khi thiết bị Online
        # và cảm biến đang hoạt động bình thường.
        if (
            online
            and device
            and device["sensor_status"] == "OK"
            and reading
        ):
            result["temperature"] = reading["temperature"]
            result["humidity"] = reading["humidity"]
            result["created_at"] = reading["created_at"]

        return jsonify(result)

    except Exception as error:
        connection.rollback()

        print("[MONITORING API ERROR]", error)

        return jsonify({
            "success": False,
            "message": "Khong the lay du lieu giam sat"
        }), 503

    finally:
        connection.close()