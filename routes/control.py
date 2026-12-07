from flask import Blueprint, render_template, request, jsonify
from datetime import datetime
import sqlite3
import time

from database import get_db
from routes.auth import login_required

from services.blynk_service import (
    update_pin,
    get_pin,
    is_hardware_connected
)
import time



control_bp = Blueprint("control", __name__)

DEVICE_ID = "incubator-01"
COMMAND_TIMEOUT_MINUTES = 5
def wait_for_blynk_feedback(pin, expected_value, attempts=8, delay=0.75):
    """
    Chờ ESP32 cập nhật trạng thái thực tế lên Blynk.
    V2 và V7 là trạng thái relay thực tế.
    """

    expected_value = str(expected_value).strip()

    for _ in range(attempts):
        time.sleep(delay)

        actual_value = get_pin(pin)

        if str(actual_value).strip().strip('"') == expected_value:
            return True

    return False


def send_command_to_esp32(command_type, command_value):
    """
    Gửi lệnh từ Web App lên Blynk và chờ ESP32 phản hồi.
    """

    if not is_hardware_connected():
        raise ConnectionError("ESP32 hiện không kết nối với Blynk.")

    if command_type == "MODE":
        pin = "V3"
        expected = "1" if command_value == "AUTO" else "0"

        update_pin(pin, expected)

        if wait_for_blynk_feedback("V3", expected):
            return True

    elif command_type == "FAN":
        pin = "V4"
        expected = "1" if command_value == "ON" else "0"
        actual_pin = "V2"

        update_pin(pin, expected)

        if wait_for_blynk_feedback(actual_pin, expected):
            return True

    elif command_type == "HEATER":
        pin = "V8"
        expected = "1" if command_value == "ON" else "0"
        actual_pin = "V7"

        # Kiểm tra lại cảm biến trước khi bật sưởi.
        if command_value == "ON":
            sensor_status = get_pin("V9")

            if str(sensor_status).strip().strip('"').upper() != "OK":
                raise ValueError("Cảm biến lỗi. Không thể bật đèn sưởi.")

        update_pin(pin, expected)

        if wait_for_blynk_feedback(actual_pin, expected):
            return True

    raise TimeoutError(
        f"ESP32 chưa phản hồi xác nhận lệnh {command_type}={command_value}."
    )
# Thời gian chờ ESP32 phản hồi trạng thái thực tế
VERIFY_ATTEMPTS = 8
VERIFY_DELAY = 1


# =========================================================
# HÀM HỖ TRỢ
# =========================================================

def get_effective_mode(connection):
    """
    Lấy chế độ đang có hiệu lực.

    Nếu có lệnh MODE đang chờ thì ưu tiên giá trị
    của lệnh MODE mới nhất.
    """

    pending_mode = connection.execute(
        """
        SELECT command_value
        FROM device_commands
        WHERE device_id = ?
          AND command_type = 'MODE'
          AND status = 'PENDING'
        ORDER BY command_id DESC
        LIMIT 1
        """,
        (DEVICE_ID,)
    ).fetchone()

    if pending_mode:
        return pending_mode["command_value"]

    device = connection.execute(
        """
        SELECT mode
        FROM device_states
        WHERE device_id = ?
        """,
        (DEVICE_ID,)
    ).fetchone()

    return device["mode"] if device else "AUTO"


def parse_blynk_bool(value):
    """Chuyển giá trị Blynk 0/1 thành True/False."""

    if value is None:
        return None

    value = str(value).strip().lower()

    if value in ("1", "true", "on"):
        return True

    if value in ("0", "false", "off"):
        return False

    return None


def wait_for_device_feedback(pin, expected_value):
    """
    Chờ ESP32 cập nhật trạng thái thực tế trên Blynk.

    V2: trạng thái quạt.
    V7: trạng thái sưởi.
    """

    for _ in range(VERIFY_ATTEMPTS):
        time.sleep(VERIFY_DELAY)

        actual_value = get_pin(pin)
        actual_status = parse_blynk_bool(actual_value)

        if actual_status is expected_value:
            return True

    return False


def update_command_result(
    command_id,
    status,
    response_message
):
    """Cập nhật kết quả xử lý lệnh trong SQLite."""

    connection = get_db()

    try:
        connection.execute(
            """
            UPDATE device_commands
            SET status = ?,
                response_message = ?,
                acknowledged_at = CURRENT_TIMESTAMP
            WHERE command_id = ?
            """,
            (status, response_message, command_id)
        )

        connection.commit()

    finally:
        connection.close()


def send_command_to_blynk(command_type, command_value):
    """
    Gửi lệnh lên Blynk và chờ phản hồi từ ESP32.

    Mapping:
        MODE AUTO    -> V3 = 1
        MODE MANUAL  -> V3 = 0

        FAN ON       -> V4 = 1
        FAN OFF      -> V4 = 0
        FAN feedback -> V2

        HEATER ON    -> V8 = 1
        HEATER OFF   -> V8 = 0
        HEATER feedback -> V7
    """

    if not is_hardware_connected():
        raise ConnectionError(
            "ESP32 hiện không kết nối với Blynk."
        )

    # -----------------------------------------------------
    # 1. LỆNH CHUYỂN CHẾ ĐỘ
    # -----------------------------------------------------

    if command_type == "MODE":

        pin_value = "1" if command_value == "AUTO" else "0"

        update_pin("V3", pin_value)

        # Kiểm tra lại giá trị chế độ trên Blynk
        actual_mode = get_pin("V3")

        if str(actual_mode).strip() != pin_value:
            raise TimeoutError(
                "Không xác nhận được chế độ hoạt động từ Blynk."
            )

        return {
            "success": True,
            "message": f"Đã chuyển sang chế độ {command_value}."
        }

    # -----------------------------------------------------
    # 2. KIỂM TRA CẢM BIẾN TRƯỚC KHI ĐIỀU KHIỂN
    # -----------------------------------------------------

    sensor_status = get_pin("V9")

    if str(sensor_status).strip().strip('"').upper() != "OK":
        raise ValueError(
            "Cảm biến đang lỗi hoặc chưa sẵn sàng."
        )

    # -----------------------------------------------------
    # 3. KIỂM TRA CHẾ ĐỘ ĐANG CHẠY TRÊN BLYNK
    # -----------------------------------------------------

    actual_mode = get_pin("V3")

    if str(actual_mode).strip() != "0":
        raise ValueError(
            "ESP32 chưa ở chế độ MANUAL."
        )

    # -----------------------------------------------------
    # 4. ĐIỀU KHIỂN QUẠT
    # -----------------------------------------------------

    if command_type == "FAN":

        pin_value = "1" if command_value == "ON" else "0"

        update_pin("V4", pin_value)

        # Chờ trạng thái thực tế của quạt tại V2
        fan_expected = command_value == "ON"

        fan_confirmed = wait_for_device_feedback(
            "V2",
            fan_expected
        )

        if not fan_confirmed:
            raise TimeoutError(
                "ESP32 chưa xác nhận trạng thái quạt."
            )

        # Kiểm tra thêm trạng thái sưởi để bảo đảm
        # quạt và sưởi không cùng bật.
        heater_status = parse_blynk_bool(get_pin("V7"))

        if heater_status is None:
            raise ValueError(
                "Không đọc được trạng thái thiết bị sưởi."
            )

        if fan_expected and heater_status:
            raise ValueError(
                "Phát hiện quạt và sưởi cùng bật. "
                "Vui lòng kiểm tra chương trình ESP32."
            )

        return {
            "success": True,
            "message": (
                "Quạt đã bật."
                if fan_expected
                else "Quạt đã tắt."
            ),
            "fan_status": fan_expected,
            "heater_status": heater_status
        }

    # -----------------------------------------------------
    # 5. ĐIỀU KHIỂN SƯỞI
    # -----------------------------------------------------

    if command_type == "HEATER":

        pin_value = "1" if command_value == "ON" else "0"

        update_pin("V8", pin_value)

        # Chờ trạng thái thực tế của sưởi tại V7
        heater_expected = command_value == "ON"

        heater_confirmed = wait_for_device_feedback(
            "V7",
            heater_expected
        )

        if not heater_confirmed:
            raise TimeoutError(
                "ESP32 chưa xác nhận trạng thái thiết bị sưởi."
            )

        # Kiểm tra trạng thái quạt để bảo đảm
        # quạt và sưởi không cùng bật.
        fan_status = parse_blynk_bool(get_pin("V2"))

        if fan_status is None:
            raise ValueError(
                "Không đọc được trạng thái quạt."
            )

        if heater_expected and fan_status:
            raise ValueError(
                "Phát hiện quạt và sưởi cùng bật. "
                "Vui lòng kiểm tra chương trình ESP32."
            )

        return {
            "success": True,
            "message": (
                "Thiết bị sưởi đã bật."
                if heater_expected
                else "Thiết bị sưởi đã tắt."
            ),
            "fan_status": fan_status,
            "heater_status": heater_expected
        }

    raise ValueError("Loại lệnh không hợp lệ.")


# =========================================================
# TRANG ĐIỀU KHIỂN
# =========================================================

@control_bp.route("/control")
@login_required
def control_page():
    return render_template("control.html")


# =========================================================
# API LẤY TRẠNG THÁI ĐIỀU KHIỂN
# =========================================================

@control_bp.route("/api/control/status", methods=["GET"])
@login_required
def get_control_status():

    connection = get_db()

    try:
        device = connection.execute(
            """
            SELECT fan_status, heater_status, mode,
                   sensor_status, last_seen
            FROM device_states
            WHERE device_id = ?
            """,
            (DEVICE_ID,)
        ).fetchone()

        pending_commands = connection.execute(
            """
            SELECT command_id, command_type, command_value,
                   status, created_at, expires_at
            FROM device_commands
            WHERE device_id = ?
              AND status = 'PENDING'
            ORDER BY command_id DESC
            """,
            (DEVICE_ID,)
        ).fetchall()

        effective_mode = get_effective_mode(connection)

        return jsonify({
            "success": True,
            "mode": effective_mode,
            "fan_status": (
                bool(device["fan_status"]) if device else False
            ),
            "heater_status": (
                bool(device["heater_status"]) if device else False
            ),
            "sensor_status": (
                device["sensor_status"] if device else "UNKNOWN"
            ),
            "pending_commands": [
                {
                    "command_id": item["command_id"],
                    "command_type": item["command_type"],
                    "command_value": item["command_value"],
                    "status": item["status"],
                    "created_at": item["created_at"],
                    "expires_at": item["expires_at"]
                }
                for item in pending_commands
            ]
        })

    finally:
        connection.close()


# =========================================================
# API GỬI LỆNH ĐIỀU KHIỂN
# =========================================================

@control_bp.route("/api/control/commands", methods=["POST"])
@login_required
def create_control_command():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Dữ liệu gửi lên không hợp lệ."
        }), 400

    command_type = str(data.get("command_type", "")).upper()
    command_value = str(data.get("command_value", "")).upper()

    allowed_commands = {
        "MODE": ["AUTO", "MANUAL"],
        "FAN": ["ON", "OFF"],
        "HEATER": ["ON", "OFF"]
    }

    if command_type not in allowed_commands:
        return jsonify({
            "success": False,
            "message": "Loại lệnh không hợp lệ."
        }), 400

    if command_value not in allowed_commands[command_type]:
        return jsonify({
            "success": False,
            "message": "Giá trị lệnh không hợp lệ."
        }), 400

    connection = get_db()

    try:
        connection.execute("BEGIN IMMEDIATE")

        effective_mode = get_effective_mode(connection)

        # Chỉ cho phép điều khiển quạt/sưởi ở MANUAL.
        if command_type in ["FAN", "HEATER"]:

            if effective_mode != "MANUAL":
                connection.rollback()

                return jsonify({
                    "success": False,
                    "message": "Vui lòng chuyển sang MANUAL trước khi điều khiển thiết bị."
                }), 409

            device = connection.execute(
                """
                SELECT sensor_status
                FROM device_states
                WHERE device_id = ?
                """,
                (DEVICE_ID,)
            ).fetchone()

            if not device or device["sensor_status"] != "OK":
                connection.rollback()

                return jsonify({
                    "success": False,
                    "message": "Cảm biến chưa ở trạng thái OK. Không thể gửi lệnh điều khiển."
                }), 409

        # Khi chuyển AUTO, hủy các lệnh thủ công đang chờ.
        if command_type == "MODE" and command_value == "AUTO":

            connection.execute(
                """
                UPDATE device_commands
                SET status = 'REJECTED',
                    response_message = 'Chuyển sang chế độ AUTO'
                WHERE device_id = ?
                  AND command_type IN ('FAN', 'HEATER')
                  AND status = 'PENDING'
                """,
                (DEVICE_ID,)
            )

        # Thay thế lệnh cùng loại đang chờ.
        connection.execute(
            """
            UPDATE device_commands
            SET status = 'REJECTED',
                response_message = 'Được thay thế bởi lệnh mới'
            WHERE device_id = ?
              AND command_type = ?
              AND status = 'PENDING'
            """,
            (DEVICE_ID, command_type)
        )

        cursor = connection.execute(
            """
            INSERT INTO device_commands (
                device_id,
                command_type,
                command_value,
                status,
                expires_at
            )
            VALUES (
                ?, ?, ?, 'PENDING',
                datetime('now', '+5 minutes')
            )
            """,
            (DEVICE_ID, command_type, command_value)
        )

        command_id = cursor.lastrowid

        # Lưu lệnh trước, sau đó mới gửi Blynk.
        connection.commit()

        # Gửi lệnh và chờ ESP32 phản hồi.
        try:
            send_command_to_esp32(command_type, command_value)

            connection.execute(
                """
                UPDATE device_commands
                SET status = 'ACKNOWLEDGED',
                    acknowledged_at = CURRENT_TIMESTAMP,
                    response_message = 'ESP32 đã xác nhận lệnh'
                WHERE command_id = ?
                """,
                (command_id,)
            )

            # Cập nhật trạng thái thiết bị sau khi xác nhận.
            if command_type == "MODE":
                connection.execute(
                    """
                    UPDATE device_states
                    SET mode = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE device_id = ?
                    """,
                    (command_value, DEVICE_ID)
                )

            elif command_type == "FAN":
                connection.execute(
                    """
                    UPDATE device_states
                    SET fan_status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE device_id = ?
                    """,
                    (1 if command_value == "ON" else 0, DEVICE_ID)
                )

            elif command_type == "HEATER":
                connection.execute(
                    """
                    UPDATE device_states
                    SET heater_status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE device_id = ?
                    """,
                    (1 if command_value == "ON" else 0, DEVICE_ID)
                )

            connection.commit()

            return jsonify({
                "success": True,
                "message": "ESP32 đã nhận và xác nhận lệnh điều khiển.",
                "command_id": command_id,
                "status": "ACKNOWLEDGED"
            }), 200

        except Exception as error:

            connection.execute(
                """
                UPDATE device_commands
                SET status = 'REJECTED',
                    response_message = ?
                WHERE command_id = ?
                """,
                (str(error), command_id)
            )

            connection.commit()

            return jsonify({
                "success": False,
                "message": "Không thể xác nhận lệnh từ ESP32.",
                "command_id": command_id,
                "status": "REJECTED",
                "error": str(error)
            }), 502

    except sqlite3.Error as error:

        connection.rollback()

        return jsonify({
            "success": False,
            "message": "Không thể lưu lệnh điều khiển.",
            "error": str(error)
        }), 500

    finally:
        connection.close()