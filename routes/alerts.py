from flask import Blueprint, render_template, request, jsonify
from datetime import datetime, timedelta, timezone

from database import get_db
from routes.auth import login_required

alerts_bp = Blueprint("alerts", __name__)

DEVICE_ID = "incubator-01"
OFFLINE_TIMEOUT_SECONDS = 30

ALERT_MESSAGES = {
    "SENSOR_ERROR": "Cảm biến DHT22 đang gặp lỗi.",
    "DEVICE_OFFLINE": "ESP32 mất kết nối. Không nhận được dữ liệu trong hơn 30 giây.",
}


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_datetime(value):
    """Chuyển datetime trong SQLite hoặc ISO string về UTC naive."""
    if not value:
        return None

    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))

        if result.tzinfo is not None:
            result = result.astimezone(timezone.utc).replace(tzinfo=None)

        return result
    except (ValueError, TypeError):
        return None


def raise_alert(connection, alert_type, message, device_id=DEVICE_ID):
    """
    Tạo cảnh báo nếu chưa có cảnh báo cùng loại đang hoạt động.
    is_read không ảnh hưởng đến việc kiểm tra trùng.
    """
    existing = connection.execute(
        """
        SELECT alert_id
        FROM alerts
        WHERE device_id = ?
          AND alert_type = ?
          AND is_resolved = 0
        ORDER BY alert_id DESC
        LIMIT 1
        """,
        (device_id, alert_type)
    ).fetchone()

    if existing:
        connection.execute(
            """
            UPDATE alerts
            SET message = ?
            WHERE alert_id = ?
            """,
            (message, existing["alert_id"])
        )
        return existing["alert_id"]

    cursor = connection.execute(
        """
        INSERT INTO alerts (
            device_id, alert_type, message,
            is_read, is_resolved, created_at
        )
        VALUES (?, ?, ?, 0, 0, CURRENT_TIMESTAMP)
        """,
        (device_id, alert_type, message)
    )

    return cursor.lastrowid


def resolve_alert(connection, alert_type, device_id=DEVICE_ID):
    """Đóng tất cả cảnh báo cùng loại đang hoạt động của thiết bị."""
    connection.execute(
        """
        UPDATE alerts
        SET is_resolved = 1,
            resolved_at = CURRENT_TIMESTAMP
        WHERE device_id = ?
          AND alert_type = ?
          AND is_resolved = 0
        """,
        (device_id, alert_type)
    )


def evaluate_threshold_alerts(connection, temperature, humidity):
    """
    So sánh dữ liệu cảm biến với các ngưỡng cảnh báo đã lưu.
    Không sử dụng target_temperature/V5.
    """
    settings = connection.execute(
        """
        SELECT temperature_min, temperature_max,
               humidity_min, humidity_max
        FROM incubator_settings
        ORDER BY setting_id DESC
        LIMIT 1
        """
    ).fetchone()

    if not settings:
        return

    checks = [
        (
            "TEMP_LOW",
            settings["temperature_min"],
            temperature,
            lambda value, limit: value < limit,
            f"Nhiệt độ hiện tại {temperature:.1f}°C thấp hơn ngưỡng tối thiểu."
        ),
        (
            "TEMP_HIGH",
            settings["temperature_max"],
            temperature,
            lambda value, limit: value > limit,
            f"Nhiệt độ hiện tại {temperature:.1f}°C cao hơn ngưỡng tối đa."
        ),
        (
            "HUMIDITY_LOW",
            settings["humidity_min"],
            humidity,
            lambda value, limit: value < limit,
            f"Độ ẩm hiện tại {humidity:.1f}% thấp hơn ngưỡng tối thiểu."
        ),
        (
            "HUMIDITY_HIGH",
            settings["humidity_max"],
            humidity,
            lambda value, limit: value > limit,
            f"Độ ẩm hiện tại {humidity:.1f}% cao hơn ngưỡng tối đa."
        ),
    ]

    for alert_type, limit, current, condition, message in checks:
        if limit is not None and condition(current, limit):
            raise_alert(connection, alert_type, message)
        else:
            resolve_alert(connection, alert_type)


def check_device_connection(connection):
    device = connection.execute(
        """
        SELECT last_seen
        FROM device_states
        WHERE device_id = ?
        """,
        (DEVICE_ID,)
    ).fetchone()

    if not device or not device["last_seen"]:
        return

    last_seen = parse_datetime(device["last_seen"])

    if not last_seen:
        return

    offline = (
        utc_now() - last_seen
    ).total_seconds() > OFFLINE_TIMEOUT_SECONDS

    if offline:
        raise_alert(
            connection,
            "DEVICE_OFFLINE",
            ALERT_MESSAGES["DEVICE_OFFLINE"]
        )
    else:
        resolve_alert(connection, "DEVICE_OFFLINE")


@alerts_bp.route("/alerts")
@login_required
def alerts_page():
    return render_template("alerts.html")


@alerts_bp.route("/api/alerts", methods=["GET"])
@login_required
def get_alerts():
    status = request.args.get("status", "ALL").upper()

    connection = get_db()

    check_device_connection(connection)
    connection.commit()

    conditions = ["device_id = ?"]
    params = [DEVICE_ID]

    if status == "UNREAD":
        conditions.append("is_read = 0")
    elif status == "READ":
        conditions.append("is_read = 1")
    elif status == "ACTIVE":
        conditions.append("is_resolved = 0")
    elif status == "RESOLVED":
        conditions.append("is_resolved = 1")

    query = """
        SELECT alert_id, device_id, alert_type, message,
               is_read, is_resolved, created_at, resolved_at
        FROM alerts
        WHERE
    """ + " AND ".join(conditions) + """
        ORDER BY alert_id DESC
        LIMIT 200
    """

    alerts = connection.execute(query, params).fetchall()

    unread_count = connection.execute(
        """
        SELECT COUNT(*) AS total
        FROM alerts
        WHERE device_id = ?
          AND is_read = 0
        """,
        (DEVICE_ID,)
    ).fetchone()["total"]

    active_count = connection.execute(
        """
        SELECT COUNT(*) AS total
        FROM alerts
        WHERE device_id = ?
          AND is_resolved = 0
        """,
        (DEVICE_ID,)
    ).fetchone()["total"]

    connection.close()

    return jsonify({
        "success": True,
        "unread_count": unread_count,
        "active_count": active_count,
        "alerts": [dict(row) for row in alerts]
    })


@alerts_bp.route("/api/alerts/<int:alert_id>/read", methods=["POST"])
@login_required
def mark_alert_read(alert_id):
    connection = get_db()

    cursor = connection.execute(
        """
        UPDATE alerts
        SET is_read = 1
        WHERE alert_id = ?
          AND device_id = ?
        """,
        (alert_id, DEVICE_ID)
    )

    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        return jsonify({
            "success": False,
            "message": "Không tìm thấy cảnh báo."
        }), 404

    return jsonify({
        "success": True,
        "message": "Đã đánh dấu cảnh báo đã đọc."
    })


@alerts_bp.route("/api/alerts/read-all", methods=["POST"])
@login_required
def mark_all_alerts_read():
    connection = get_db()

    connection.execute(
        """
        UPDATE alerts
        SET is_read = 1
        WHERE device_id = ?
          AND is_read = 0
        """,
        (DEVICE_ID,)
    )

    connection.commit()
    connection.close()

    return jsonify({
        "success": True,
        "message": "Đã đánh dấu tất cả cảnh báo đã đọc."
    })