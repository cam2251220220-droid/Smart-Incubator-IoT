
from flask import Blueprint, render_template, request, jsonify
import math
import time

from database import get_db
from routes.auth import login_required

from services.blynk_service import (
    update_pin,
    get_pin,
    is_hardware_connected
)


settings_bp = Blueprint("settings", __name__)

DEVICE_ID = "incubator-01"

MIN_TEMPERATURE = 20.0
MAX_TEMPERATURE = 45.0


def update_blynk_temperature(temperature):
    """
    Gửi nhiệt độ cài đặt lên Blynk V5
    và kiểm tra lại giá trị đã cập nhật.
    """

    # Kiểm tra ESP32 có đang kết nối Blynk không.
    if not is_hardware_connected():
        raise ConnectionError(
            "ESP32 hiện không kết nối với Blynk."
        )

    # Gửi nhiệt độ lên Virtual Pin V5.
    update_pin("V5", temperature)

    # Đọc lại V5 để xác nhận Blynk đã nhận giá trị.
    for _ in range(5):

        time.sleep(0.5)

        actual_value = get_pin("V5")

        try:
            actual_temperature = float(actual_value)

            if math.isclose(
                actual_temperature,
                temperature,
                abs_tol=0.01
            ):
                return True

        except (TypeError, ValueError):
            continue

    raise TimeoutError(
        "Không thể xác nhận nhiệt độ mới trên Blynk V5."
    )


@settings_bp.route("/settings")
@login_required
def settings_page():

    connection = get_db()

    try:
        setting = connection.execute(
            """
            SELECT target_temperature
            FROM incubator_settings
            ORDER BY setting_id DESC
            LIMIT 1
            """
        ).fetchone()

    finally:
        connection.close()

    return render_template(
        "settings.html",
        setting=setting
    )


@settings_bp.route("/api/settings", methods=["GET"])
@login_required
def get_settings():

    connection = get_db()

    try:
        setting = connection.execute(
            """
            SELECT target_temperature, updated_at
            FROM incubator_settings
            ORDER BY setting_id DESC
            LIMIT 1
            """
        ).fetchone()

    finally:
        connection.close()

    return jsonify({
        "success": True,
        "target_temperature": (
            setting["target_temperature"] if setting else 38.0
        ),
        "updated_at": (
            setting["updated_at"] if setting else None
        )
    })


@settings_bp.route("/api/settings", methods=["POST"])
@login_required
def update_settings():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Dữ liệu không hợp lệ."
        }), 400

    temperature = data.get("target_temperature")

    # Kiểm tra kiểu dữ liệu.
    if (
        isinstance(temperature, bool)
        or not isinstance(temperature, (int, float))
        or not math.isfinite(temperature)
    ):
        return jsonify({
            "success": False,
            "message": "Nhiệt độ phải là một số hợp lệ."
        }), 400

    temperature = round(float(temperature), 1)

    # Kiểm tra giới hạn theo firmware ESP32.
    if not MIN_TEMPERATURE <= temperature <= MAX_TEMPERATURE:
        return jsonify({
            "success": False,
            "message": (
                f"Nhiệt độ cài đặt phải từ "
                f"{MIN_TEMPERATURE:g} đến {MAX_TEMPERATURE:g}°C."
            )
        }), 400

    # Bước 1: Gửi và xác nhận giá trị trên Blynk.
    try:
        update_blynk_temperature(temperature)

    except ConnectionError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 503

    except Exception as error:
        print("[BLYNK SETTING ERROR]", error)

        return jsonify({
            "success": False,
            "message": (
                "Không thể cập nhật nhiệt độ trên Blynk. "
                "Dữ liệu chưa được lưu."
            ),
            "error": str(error)
        }), 502

    # Bước 2: Chỉ lưu SQLite khi Blynk xác nhận thành công.
    connection = get_db()

    try:
        connection.execute(
            """
            INSERT INTO incubator_settings (
                target_temperature
            )
            VALUES (?)
            """,
            (temperature,)
        )

        connection.commit()

    except Exception as error:
        connection.rollback()

        return jsonify({
            "success": False,
            "message": (
                "Blynk đã nhận nhiệt độ nhưng không thể lưu "
                "vào cơ sở dữ liệu."
            ),
            "error": str(error)
        }), 500

    finally:
        connection.close()

    return jsonify({
        "success": True,
        "message": "Đã cập nhật nhiệt độ cài đặt thành công.",
        "target_temperature": temperature
    }), 200
