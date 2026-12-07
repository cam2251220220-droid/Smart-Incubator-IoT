
document.addEventListener("DOMContentLoaded", () => {
    const API_URL = "/api/monitoring/latest";
    const POLL_INTERVAL = 5000;

    const $ = (id) => document.getElementById(id);

    let isLoading = false;

    // Chuyển thời gian UTC từ SQLite sang giờ Việt Nam
    function formatVietnamTime(dateString) {
        if (!dateString) return "--";

        const utcDate = new Date(
            dateString.replace(" ", "T") + "Z"
        );

        if (isNaN(utcDate.getTime())) {
            return "--";
        }

        return utcDate.toLocaleString("vi-VN", {
            timeZone: "Asia/Ho_Chi_Minh",
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
            hour12: false
        });
    }

    function updateConnectionStatus(online) {
        const connectionText = $("connection-text");
        const statusDot = $("status-dot");

        if (!connectionText || !statusDot) return;

        connectionText.textContent = online
            ? "ESP32 đang kết nối"
            : "ESP32 mất kết nối";

        statusDot.classList.toggle("online", Boolean(online));
        statusDot.classList.toggle("offline", !online);
    }

    async function loadDashboard() {
        // Không gửi yêu cầu mới nếu yêu cầu trước chưa hoàn tất
        if (isLoading) return;

        isLoading = true;

        try {
            const controller = new AbortController();

            const timeoutId = setTimeout(() => {
                controller.abort();
            }, 10000);

            let response;

            try {
                response = await fetch(API_URL, {
                    method: "GET",
                    cache: "no-store",
                    signal: controller.signal
                });
            } finally {
                clearTimeout(timeoutId);
            }

            if (!response.ok) {
                throw new Error("Máy chủ không phản hồi.");
            }

            const data = await response.json();

            // Trạng thái kết nối ESP32
            updateConnectionStatus(data.online);

            // Nhiệt độ cài đặt V5
            if (data.target_temperature !== null &&
                data.target_temperature !== undefined) {

                $("target-temperature").textContent =
                    Number(data.target_temperature).toFixed(1) + " °C";
            }

            // Dữ liệu cảm biến
            if (data.temperature !== null &&
                data.temperature !== undefined) {

                $("temperature").textContent =
                    Number(data.temperature).toFixed(1) + " °C";

                $("humidity").textContent =
                    data.humidity !== null &&
                    data.humidity !== undefined
                        ? Number(data.humidity).toFixed(1) + " %"
                        : "-- %";

                $("temperature-message").textContent =
                    "Nhiệt độ hiện tại";

                $("humidity-message").textContent =
                    "Độ ẩm hiện tại";

                $("last-update").textContent =
                    formatVietnamTime(data.created_at);

            } else {
                $("temperature").textContent = "-- °C";
                $("humidity").textContent = "-- %";

                $("temperature-message").textContent =
                    "Chưa có dữ liệu hợp lệ";

                $("humidity-message").textContent =
                    "Chưa có dữ liệu hợp lệ";

                $("last-update").textContent = "--";
            }

            // Trạng thái quạt và sưởi
            $("fan-status").textContent =
                data.fan_status ? "Đang bật" : "Đang tắt";

            $("heater-status").textContent =
                data.heater_status ? "Đang bật" : "Đang tắt";

            // Chế độ hoạt động
            $("mode").textContent = data.mode || "AUTO";

        } catch (error) {
            console.error("Dashboard error:", error);

            // Không tự kết luận ESP32 mất kết nối khi chỉ lỗi tải API.
            if (error.name === "AbortError") {
                console.warn("Yêu cầu tải dữ liệu đã quá thời gian chờ.");
            }
        } finally {
            isLoading = false;
        }
    }

    // Tải dữ liệu khi mở trang
    loadDashboard();

    // Cập nhật định kỳ mỗi 5 giây
    setInterval(loadDashboard, POLL_INTERVAL);
});
