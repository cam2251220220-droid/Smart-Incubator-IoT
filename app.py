
import os

from flask import Flask
from database import init_db

from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.monitoring import (
    monitoring_bp,
    start_blynk_sync_worker
)
from routes.control import control_bp
from routes.settings import settings_bp
from routes.history import history_bp
from routes.alerts import alerts_bp
from routes.account import account_bp


app = Flask(__name__)

app.config["SECRET_KEY"] = "long-ap-iot-secret-key-change-later"


# =====================================================
# 1. KHỞI TẠO DATABASE
# =====================================================

init_db()


# =====================================================
# 2. ĐĂNG KÝ BLUEPRINT
# =====================================================

app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(monitoring_bp)
app.register_blueprint(control_bp)
app.register_blueprint(settings_bp)
app.register_blueprint(history_bp)
app.register_blueprint(alerts_bp)
app.register_blueprint(account_bp)


# =====================================================
# 3. KHỞI ĐỘNG LUỒNG NỀN BLYNK
# =====================================================

def start_background_services():
    start_blynk_sync_worker()


# Chỉ khởi động worker trong tiến trình phục vụ chính.
# Tránh khởi động hai worker khi Flask debug reloader hoạt động.
if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        start_background_services()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        use_reloader=True
    )
