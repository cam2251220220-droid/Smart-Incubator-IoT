document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let currentFilter = "ALL";

    const alertNames = {
        SENSOR_ERROR: "Lỗi cảm biến DHT22",
        DEVICE_OFFLINE: "Mất kết nối ESP32",
        TEMP_HIGH: "Nhiệt độ cao",
        TEMP_LOW: "Nhiệt độ thấp",
        HUMIDITY_HIGH: "Độ ẩm cao",
        HUMIDITY_LOW: "Độ ẩm thấp"
    };

    function formatAlertTime(dateString) {
        if (!dateString) return "--";

        let value = String(dateString).replace(" ", "T");

        if (!/Z$|[+-]\d{2}:\d{2}$/i.test(value)) {
            value += "Z";
        }

        const date = new Date(value);

        if (isNaN(date.getTime())) return "--";

        return date.toLocaleString("vi-VN", {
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

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    async function apiRequest(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            headers: {
                "Content-Type": "application/json",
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

    function renderAlert(alert) {
        const title = alertNames[alert.alert_type] || alert.alert_type;

        const readLabel = Number(alert.is_read)
            ? "Đã đọc"
            : "Chưa đọc";

        const resolved = Number(alert.is_resolved);

        const processLabel = resolved
            ? "Đã khắc phục"
            : "Đang diễn ra";

        const processClass = resolved
            ? "resolved"
            : "active";

        return `
            <div class="alert-item
                        ${Number(alert.is_read) ? "read" : "unread"}
                        ${processClass}">

                <div class="alert-content">

                    <div class="alert-heading">
                        <strong>${escapeHTML(title)}</strong>

                        <span class="alert-badge">
                            ${readLabel}
                        </span>

                        <span class="alert-badge ${processClass}">
                            ${processLabel}
                        </span>
                    </div>

                    <p>${escapeHTML(alert.message)}</p>

                    <small>
                        Thời gian: ${formatAlertTime(alert.created_at)}
                    </small>

                    ${
                        resolved && alert.resolved_at
                        ? `
                            <small>
                                Khắc phục lúc:
                                ${formatAlertTime(alert.resolved_at)}
                            </small>
                        `
                        : ""
                    }

                </div>

                ${
                    !Number(alert.is_read)
                    ? `
                        <button
                            type="button"
                            class="read-button"
                            data-id="${Number(alert.alert_id)}"
                        >
                            Đánh dấu đã đọc
                        </button>
                    `
                    : ""
                }

            </div>
        `;
    }

    async function loadAlerts() {
        try {
            const data = await apiRequest(
                `/api/alerts?status=${encodeURIComponent(currentFilter)}`
            );

            $("unreadCount").textContent = data.unread_count ?? 0;
            $("activeCount").textContent = data.active_count ?? 0;

            $("alertStatus").textContent =
                Number(data.active_count) > 0
                    ? "Có sự cố đang diễn ra"
                    : "Không có sự cố";

            const container = $("alertList");

            if (!data.alerts || data.alerts.length === 0) {
                container.innerHTML = `
                    <div class="empty-alert">
                        <p>Không có cảnh báo nào.</p>
                    </div>
                `;
                return;
            }

            container.innerHTML = data.alerts
                .map(renderAlert)
                .join("");

        } catch (error) {
            $("alertList").textContent = error.message;
        }
    }

    async function markRead(alertId) {
        try {
            await apiRequest(
                `/api/alerts/${alertId}/read`,
                { method: "POST" }
            );

            await loadAlerts();

        } catch (error) {
            alert(error.message);
        }
    }

    async function markAllRead() {
        try {
            await apiRequest(
                "/api/alerts/read-all",
                { method: "POST" }
            );

            await loadAlerts();

        } catch (error) {
            alert(error.message);
        }
    }

    document.querySelectorAll(".filter-button").forEach(button => {
        button.addEventListener("click", () => {

            document.querySelectorAll(".filter-button")
                .forEach(item => item.classList.remove("active"));

            button.classList.add("active");

            currentFilter = button.dataset.status;

            loadAlerts();
        });
    });

    $("alertList").addEventListener("click", event => {
        const button = event.target.closest(".read-button");

        if (button) {
            markRead(button.dataset.id);
        }
    });

    $("readAllButton").addEventListener("click", markAllRead);

    loadAlerts();

    // Tự động cập nhật danh sách mỗi 10 giây.
    setInterval(loadAlerts, 10000);

});