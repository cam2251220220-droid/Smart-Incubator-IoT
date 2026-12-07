
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE_DIR = os.path.join(BASE_DIR, "database")
DATABASE_PATH = os.path.join(DATABASE_DIR, "incubator.db")


def get_db():
    os.makedirs(DATABASE_DIR, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def add_column_if_missing(connection, table, column, definition):
    columns = connection.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    existing_columns = [item["name"] for item in columns]

    if column not in existing_columns:
        connection.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )


def init_db():
    os.makedirs(DATABASE_DIR, exist_ok=True)

    connection = get_db()

    connection.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS sensor_readings (
            reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS device_states (
            device_id TEXT PRIMARY KEY,
            fan_status INTEGER DEFAULT 0,
            heater_status INTEGER DEFAULT 0,
            mode TEXT DEFAULT 'AUTO',
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS incubator_settings (
            setting_id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_temperature REAL NOT NULL DEFAULT 38.0,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS device_commands (
            command_id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT NOT NULL,
            command_type TEXT NOT NULL,
            command_value TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS alerts (
            alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_type TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        INSERT OR IGNORE INTO device_states (
            device_id, fan_status, heater_status, mode
        ) VALUES (
            'incubator-01', 0, 0, 'AUTO'
        );

        INSERT INTO incubator_settings (target_temperature)
        SELECT 38.0
        WHERE NOT EXISTS (
            SELECT 1 FROM incubator_settings
        );
    """)

    # ==========================================
    # 1. SENSOR READINGS
    # ==========================================

    add_column_if_missing(
        connection,
        "sensor_readings",
        "device_id",
        "TEXT DEFAULT 'incubator-01'"
    )

    # ==========================================
    # 2. DEVICE STATES
    # ==========================================

    add_column_if_missing(
        connection,
        "device_states",
        "sensor_status",
        "TEXT DEFAULT 'UNKNOWN'"
    )

    add_column_if_missing(
        connection,
        "device_states",
        "last_seen",
        "DATETIME"
    )

    # ==========================================
    # 3. INCUBATOR SETTINGS
    # Các ngưỡng cảnh báo được cấu hình riêng.
    # NULL nghĩa là chưa cấu hình ngưỡng.
    # ==========================================

    add_column_if_missing(
        connection,
        "incubator_settings",
        "temperature_min",
        "REAL"
    )

    add_column_if_missing(
        connection,
        "incubator_settings",
        "temperature_max",
        "REAL"
    )

    add_column_if_missing(
        connection,
        "incubator_settings",
        "humidity_min",
        "REAL"
    )

    add_column_if_missing(
        connection,
        "incubator_settings",
        "humidity_max",
        "REAL"
    )

    # ==========================================
    # 4. DEVICE COMMANDS
    # ==========================================

    add_column_if_missing(
        connection,
        "device_commands",
        "acknowledged_at",
        "DATETIME"
    )

    add_column_if_missing(
        connection,
        "device_commands",
        "response_message",
        "TEXT"
    )

    add_column_if_missing(
        connection,
        "device_commands",
        "expires_at",
        "DATETIME"
    )

    # ==========================================
    # 5. ALERTS
    # ==========================================

    add_column_if_missing(
        connection,
        "alerts",
        "device_id",
        "TEXT DEFAULT 'incubator-01'"
    )

    add_column_if_missing(
        connection,
        "alerts",
        "is_resolved",
        "INTEGER DEFAULT 0"
    )

    add_column_if_missing(
        connection,
        "alerts",
        "resolved_at",
        "DATETIME"
    )

    # ==========================================
    # 6. INDEXES
    # Giúp truy vấn cảnh báo nhanh hơn.
    # ==========================================

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_alerts_device_type
        ON alerts(device_id, alert_type)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_alerts_created_at
        ON alerts(created_at)
    """)
    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_alerts_active
        ON alerts(device_id, alert_type, is_resolved)
    """)

    connection.commit()
    connection.close()
