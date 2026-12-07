
from flask import (
    Blueprint,
    render_template,
    request,
    jsonify,
    send_file
)

from datetime import datetime
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from database import get_db
from routes.auth import login_required


history_bp = Blueprint("history", __name__)

DEVICE_ID = "incubator-01"

SENSOR_PAGE_SIZE = 10
COMMAND_PAGE_SIZE = 10


# ==========================================
# KIỂM TRA NGÀY
# ==========================================

def validate_date(date_value):
    if not date_value:
        return True

    try:
        datetime.strptime(date_value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def get_date_filters():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    if not validate_date(start_date):
        return None, None, "Ngày bắt đầu không hợp lệ."

    if not validate_date(end_date):
        return None, None, "Ngày kết thúc không hợp lệ."

    if start_date and end_date and start_date > end_date:
        return None, None, "Ngày bắt đầu không được lớn hơn ngày kết thúc."

    return start_date, end_date, None


def build_date_condition(start_date, end_date):
    """
    Tạo điều kiện lọc ngày dùng chung cho các truy vấn.
    """
    condition = ""
    params = []

    if start_date:
        condition += " AND created_at >= ?"
        params.append(start_date + " 00:00:00")

    if end_date:
        condition += " AND created_at < datetime(?, '+1 day')"
        params.append(end_date + " 00:00:00")

    return condition, params


# ==========================================
# TRANG LỊCH SỬ
# ==========================================

@history_bp.route("/history")
@login_required
def history_page():
    return render_template("history.html")


# ==========================================
# API LỊCH SỬ CẢM BIẾN
# ==========================================

@history_bp.route("/api/history/sensors")
@login_required
def get_sensor_history():

    start_date, end_date, error = get_date_filters()

    if error:
        return jsonify({
            "success": False,
            "message": error
        }), 400

    try:
        page = int(request.args.get("page", 1))
    except (ValueError, TypeError):
        page = 1

    page = max(1, page)

    where_query = """
        FROM sensor_readings
        WHERE device_id = ?
    """

    params = [DEVICE_ID]

    date_condition, date_params = build_date_condition(
        start_date,
        end_date
    )

    where_query += date_condition
    params.extend(date_params)

    connection = get_db()

    try:
        count_query = "SELECT COUNT(*) " + where_query

        total = connection.execute(
            count_query,
            params
        ).fetchone()[0]

        total_pages = max(
            1,
            (total + SENSOR_PAGE_SIZE - 1) // SENSOR_PAGE_SIZE
        )

        page = min(page, total_pages)
        offset = (page - 1) * SENSOR_PAGE_SIZE

        query = """
            SELECT
                reading_id,
                temperature,
                humidity,
                created_at
        """ + where_query + """
            ORDER BY reading_id DESC
            LIMIT ? OFFSET ?
        """

        readings = connection.execute(
            query,
            params + [SENSOR_PAGE_SIZE, offset]
        ).fetchall()

        return jsonify({
            "success": True,
            "total": total,
            "page": page,
            "per_page": SENSOR_PAGE_SIZE,
            "total_pages": total_pages,
            "readings": [
                dict(row) for row in readings
            ]
        })

    except Exception as error:
        print("[HISTORY SENSOR ERROR]", error)

        return jsonify({
            "success": False,
            "message": "Không thể lấy lịch sử cảm biến."
        }), 500

    finally:
        connection.close()


# ==========================================
# API LỊCH SỬ ĐIỀU KHIỂN
# ==========================================

@history_bp.route("/api/history/commands")
@login_required
def get_command_history():

    start_date, end_date, error = get_date_filters()

    if error:
        return jsonify({
            "success": False,
            "message": error
        }), 400

    try:
        page = int(request.args.get("page", 1))
    except (ValueError, TypeError):
        page = 1

    page = max(1, page)

    where_query = """
        FROM device_commands
        WHERE device_id = ?
    """

    params = [DEVICE_ID]

    date_condition, date_params = build_date_condition(
        start_date,
        end_date
    )

    where_query += date_condition
    params.extend(date_params)

    connection = get_db()

    try:
        count_query = "SELECT COUNT(*) " + where_query

        total = connection.execute(
            count_query,
            params
        ).fetchone()[0]

        total_pages = max(
            1,
            (total + COMMAND_PAGE_SIZE - 1) // COMMAND_PAGE_SIZE
        )

        page = min(page, total_pages)
        offset = (page - 1) * COMMAND_PAGE_SIZE

        query = """
            SELECT
                command_id,
                command_type,
                command_value,
                status,
                created_at,
                acknowledged_at,
                response_message
        """ + where_query + """
            ORDER BY command_id DESC
            LIMIT ? OFFSET ?
        """

        commands = connection.execute(
            query,
            params + [COMMAND_PAGE_SIZE, offset]
        ).fetchall()

        return jsonify({
            "success": True,
            "total": total,
            "page": page,
            "per_page": COMMAND_PAGE_SIZE,
            "total_pages": total_pages,
            "commands": [
                dict(row) for row in commands
            ]
        })

    except Exception as error:
        print("[HISTORY COMMAND ERROR]", error)

        return jsonify({
            "success": False,
            "message": "Không thể lấy lịch sử điều khiển."
        }), 500

    finally:
        connection.close()


# ==========================================
# HỖ TRỢ ĐỊNH DẠNG EXCEL
# ==========================================

def format_excel_sheet(ws, column_widths):
    """
    Định dạng tiêu đề, độ rộng cột và dữ liệu Excel.
    """

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    header_font = Font(
        name="Arial",
        size=11,
        bold=True,
        color="FFFFFF"
    )

    thin_border = Border(
        bottom=Side(
            style="thin",
            color="D9E2F3"
        )
    )

    # Định dạng hàng tiêu đề
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    ws.row_dimensions[1].height = 25

    # Định dạng dữ liệu
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(
                name="Arial",
                size=10
            )

            cell.alignment = Alignment(
                vertical="center"
            )

            cell.border = thin_border

    # Độ rộng cột
    for index, width in enumerate(column_widths, start=1):
        ws.column_dimensions[
            get_column_letter(index)
        ].width = width

    # Cố định tiêu đề và bật bộ lọc
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


# ==========================================
# XUẤT LỊCH SỬ RA FILE EXCEL
# ==========================================

@history_bp.route("/api/history/export")
@login_required
def export_history_excel():

    start_date, end_date, error = get_date_filters()

    if error:
        return jsonify({
            "success": False,
            "message": error
        }), 400

    connection = get_db()

    try:
        date_condition, date_params = build_date_condition(
            start_date,
            end_date
        )

        # ----------------------------------
        # LẤY TOÀN BỘ LỊCH SỬ CẢM BIẾN
        # ----------------------------------

        sensor_query = """
            SELECT
                reading_id,
                temperature,
                humidity,
                created_at
            FROM sensor_readings
            WHERE device_id = ?
        """ + date_condition + """
            ORDER BY reading_id DESC
        """

        sensor_params = [DEVICE_ID] + date_params

        sensor_rows = connection.execute(
            sensor_query,
            sensor_params
        ).fetchall()

        # ----------------------------------
        # LẤY TOÀN BỘ LỊCH SỬ ĐIỀU KHIỂN
        # ----------------------------------

        command_query = """
            SELECT
                command_id,
                command_type,
                command_value,
                status,
                created_at,
                acknowledged_at,
                response_message
            FROM device_commands
            WHERE device_id = ?
        """ + date_condition + """
            ORDER BY command_id DESC
        """

        command_params = [DEVICE_ID] + date_params

        command_rows = connection.execute(
            command_query,
            command_params
        ).fetchall()

        # ----------------------------------
        # TẠO FILE EXCEL
        # ----------------------------------

        workbook = Workbook()

        # Sheet 1: Lịch sử cảm biến
        sensor_sheet = workbook.active
        sensor_sheet.title = "Lịch sử cảm biến"

        sensor_sheet.append([
            "Mã bản ghi",
            "Nhiệt độ (°C)",
            "Độ ẩm (%)",
            "Thời gian ghi nhận"
        ])

        for row in sensor_rows:
            sensor_sheet.append([
                row["reading_id"],
                row["temperature"],
                row["humidity"],
                row["created_at"]
            ])

        format_excel_sheet(
            sensor_sheet,
            [15, 20, 20, 25]
        )

        # Sheet 2: Lịch sử điều khiển
        command_sheet = workbook.create_sheet(
            "Lịch sử điều khiển"
        )

        command_sheet.append([
            "Mã lệnh",
            "Loại lệnh",
            "Giá trị lệnh",
            "Trạng thái",
            "Thời gian tạo",
            "Thời gian xác nhận",
            "Phản hồi"
        ])

        for row in command_rows:
            command_sheet.append([
                row["command_id"],
                row["command_type"],
                row["command_value"],
                row["status"],
                row["created_at"],
                row["acknowledged_at"],
                row["response_message"]
            ])

        format_excel_sheet(
            command_sheet,
            [15, 20, 20, 18, 25, 25, 40]
        )

        # ----------------------------------
        # LƯU FILE VÀO BỘ NHỚ
        # ----------------------------------

        output = BytesIO()

        workbook.save(output)
        output.seek(0)

        # Tên file theo thời gian xuất
        export_time = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        filename = (
            f"lich_su_long_ap_{export_time}.xlsx"
        )

        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )

    except Exception as error:
        print("[HISTORY EXPORT ERROR]", error)

        return jsonify({
            "success": False,
            "message": "Không thể xuất file Excel."
        }), 500

    finally:
        connection.close()
