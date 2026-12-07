
from flask import Blueprint, render_template, session

from database import get_db
from routes.auth import login_required


dashboard_bp = Blueprint("dashboard", __name__)

DEVICE_ID = "incubator-01"


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def home():

    connection = get_db()

    try:
        latest_reading = connection.execute(
            """
            SELECT *
            FROM sensor_readings
            WHERE device_id = ?
            ORDER BY reading_id DESC
            LIMIT 1
            """,
            (DEVICE_ID,)
        ).fetchone()

        device = connection.execute(
            """
            SELECT *
            FROM device_states
            WHERE device_id = ?
            """,
            (DEVICE_ID,)
        ).fetchone()

        setting = connection.execute(
            """
            SELECT *
            FROM incubator_settings
            ORDER BY setting_id DESC
            LIMIT 1
            """
        ).fetchone()

    finally:
        connection.close()

    return render_template(
        "dashboard.html",
        user_name=session.get("full_name"),
        reading=latest_reading,
        device=device,
        setting=setting
    )
