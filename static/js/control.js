
document.addEventListener("DOMContentLoaded", () => {

    const API = {
        status: "/api/control/status",
        commands: "/api/control/commands"
    };

    const $ = (id) => document.getElementById(id);

    let currentMode = "AUTO";
    let sendingCommand = false;


    // ==========================================
    // GỌI API
    // ==========================================

    async function apiRequest(url, options = {}) {

        const response = await fetch(url, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                "Accept": "application/json",
                ...(options.headers || {})
            },
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Có lỗi xảy ra.");
        }

        return data;
    }


    // ==========================================
    // HIỂN THỊ THÔNG BÁO
    // ==========================================

    function showMessage(elementId, message, type = "") {

        const element = $(elementId);

        element.textContent = message;
        element.className = "notice-box";

        if (type) {
            element.classList.add(type);
        }
    }


    // ==========================================
    // CẬP NHẬT CHẾ ĐỘ
    // ==========================================

    function renderMode(mode) {

        currentMode = mode;

        $("autoButton").classList.toggle(
            "active",
            mode === "AUTO"
        );

        $("manualButton").classList.toggle(
            "active",
            mode === "MANUAL"
        );

        const manualEnabled = mode === "MANUAL";

        [
            "fanOnButton",
            "fanOffButton",
            "heaterOnButton",
            "heaterOffButton"
        ].forEach(id => {
            $(id).disabled = !manualEnabled || sendingCommand;
        });
    }


    // ==========================================
    // CẬP NHẬT TRẠNG THÁI THIẾT BỊ
    // ==========================================

    function renderDevice(elementId, status) {

        const element = $(elementId);

        if (status === null || status === undefined) {
            element.textContent = "Chưa xác định";
            return;
        }

        const isOn = status === true || status === 1;

        element.textContent = isOn
            ? "Đang bật"
            : "Đang tắt";
    }


    // ==========================================
    // LẤY TRẠNG THÁI HỆ THỐNG
    // ==========================================

    async function loadStatus() {

        try {

            const data = await apiRequest(API.status);

            renderMode(data.mode || "AUTO");

            renderDevice(
                "fanCurrentStatus",
                data.fan_status
            );

            renderDevice(
                "heaterCurrentStatus",
                data.heater_status
            );

            const sensorOK = data.sensor_status === "OK";

            showMessage(
                "modeMessage",
                sensorOK
                    ? `Chế độ hiện tại: ${data.mode}.`
                    : `Cảm biến chưa hoạt động bình thường (${data.sensor_status}). Hệ thống hạn chế gửi lệnh thủ công.`,
                sensorOK ? "success" : "error"
            );

        } catch (error) {

            showMessage(
                "modeMessage",
                error.message,
                "error"
            );
        }
    }


    // ==========================================
    // GỬI LỆNH ĐIỀU KHIỂN
    // ==========================================

    async function sendCommand(commandType, commandValue) {

        if (sendingCommand) {
            return;
        }

        sendingCommand = true;
        renderMode(currentMode);

        try {

            const data = await apiRequest(API.commands, {
                method: "POST",
                body: JSON.stringify({
                    command_type: commandType,
                    command_value: commandValue
                })
            });

            showMessage(
                "deviceMessage",
                `${data.message} Mã lệnh: ${data.command_id}`,
                "success"
            );

            await loadStatus();

        } catch (error) {

            showMessage(
                "deviceMessage",
                error.message,
                "error"
            );

        } finally {

            sendingCommand = false;
            renderMode(currentMode);
        }
    }


    // ==========================================
    // HÀM ĐIỀU KHIỂN ĐƯỢC GỌI TỪ HTML
    // ==========================================

    window.sendMode = function(mode) {
        sendCommand("MODE", mode);
    };


    window.sendDeviceCommand = function(type, value) {
        sendCommand(type, value);
    };


    // ==========================================
    // KHỞI TẠO
    // ==========================================

    loadStatus();

    // Chỉ cập nhật trạng thái hệ thống mỗi 5 giây
    setInterval(loadStatus, 5000);

});
