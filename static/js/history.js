
document.addEventListener("DOMContentLoaded", () => {

    const $ = id => document.getElementById(id);

    let temperatureChart = null;
    let humidityChart = null;

    // ==========================================
    // PHÂN TRANG LỊCH SỬ CẢM BIẾN
    // ==========================================

    const SENSOR_PAGE_SIZE = 10;
    const COMMAND_PAGE_SIZE = 10;

    let currentSensorPage = 1;
    let totalSensorPages = 1;

    let currentCommandPage = 1;
    let totalCommandPages = 1;

    // Tạo thanh phân trang ngay dưới bảng cảm biến
    function createPaginationContainer() {

        let container = $("sensorPagination");

        if (container) return container;

        const tbody = $("sensorHistory");
        const table = tbody?.closest("table");

        if (!table) return null;

        container = document.createElement("div");
        container.id = "sensorPagination";

        container.style.display = "flex";
        container.style.justifyContent = "space-between";
        container.style.alignItems = "center";
        container.style.flexWrap = "wrap";
        container.style.gap = "12px";
        container.style.marginTop = "16px";
        container.style.marginBottom = "16px";

        table.insertAdjacentElement("afterend", container);

        return container;
    }


    function renderPagination(page, totalPages, totalRecords) {

        const container = createPaginationContainer();

        if (!container) return;

        container.replaceChildren();

        const info = document.createElement("span");

        info.style.fontSize = "14px";
        info.style.color = "#64748b";

        if (totalRecords === 0) {
            info.textContent = "Không có bản ghi cảm biến.";
        } else {
            const start = (page - 1) * SENSOR_PAGE_SIZE + 1;
            const end = Math.min(
                page * SENSOR_PAGE_SIZE,
                totalRecords
            );

            info.textContent =
                `Hiển thị ${start} - ${end} trong tổng số ${totalRecords} bản ghi`;
        }

        container.appendChild(info);

        const controls = document.createElement("div");

        controls.style.display = "flex";
        controls.style.alignItems = "center";
        controls.style.flexWrap = "wrap";
        controls.style.gap = "6px";

        container.appendChild(controls);

        function createButton(label, targetPage, disabled, active = false) {

            const button = document.createElement("button");

            button.type = "button";
            button.textContent = label;

            button.disabled = disabled;

            button.style.padding = "7px 12px";
            button.style.border = "1px solid #d1d5db";
            button.style.borderRadius = "6px";
            button.style.cursor = disabled ? "not-allowed" : "pointer";
            button.style.fontSize = "13px";

            button.style.backgroundColor = active
                ? "#1680d8"
                : "#ffffff";

            button.style.color = active
                ? "#ffffff"
                : "#334155";

            button.style.opacity = disabled ? "0.5" : "1";

            button.addEventListener("click", () => {
                if (!disabled && targetPage !== currentSensorPage) {
                    loadSensorHistory(targetPage, false);
                }
            });

            controls.appendChild(button);
        }

        createButton(
            "Trước",
            page - 1,
            page <= 1
        );

        // Hiển thị tối đa 5 nút số trang
        let startPage = Math.max(1, page - 2);
        let endPage = Math.min(totalPages, startPage + 4);

        if (endPage - startPage < 4) {
            startPage = Math.max(1, endPage - 4);
        }

        for (let i = startPage; i <= endPage; i++) {
            createButton(
                String(i),
                i,
                false,
                i === page
            );
        }

        createButton(
            "Sau",
            page + 1,
            page >= totalPages
        );
    }

function renderCommandPagination(page, totalPages, totalRecords) {

    const container = $("commandPagination");

    if (!container) return;

    container.replaceChildren();

    const info = document.createElement("span");

    info.style.fontSize = "14px";
    info.style.color = "#64748b";

    if (totalRecords === 0) {
        info.textContent = "Không có lệnh điều khiển.";
    } else {
        const start = (page - 1) * COMMAND_PAGE_SIZE + 1;
        const end = Math.min(
            page * COMMAND_PAGE_SIZE,
            totalRecords
        );

        info.textContent =
            `Hiển thị ${start} - ${end} trong tổng số ${totalRecords} lệnh`;
    }

    container.appendChild(info);

    const controls = document.createElement("div");

    controls.style.display = "flex";
    controls.style.alignItems = "center";
    controls.style.flexWrap = "wrap";
    controls.style.gap = "6px";

    container.appendChild(controls);

    function createButton(label, targetPage, disabled, active = false) {

        const button = document.createElement("button");

        button.type = "button";
        button.textContent = label;
        button.disabled = disabled;

        button.style.padding = "7px 12px";
        button.style.border = "1px solid #d1d5db";
        button.style.borderRadius = "6px";
        button.style.cursor = disabled ? "not-allowed" : "pointer";
        button.style.fontSize = "13px";

        button.style.backgroundColor = active
            ? "#1680d8"
            : "#ffffff";

        button.style.color = active
            ? "#ffffff"
            : "#334155";

        button.style.opacity = disabled ? "0.5" : "1";

        button.addEventListener("click", () => {
            if (!disabled && targetPage !== currentCommandPage) {
                loadCommandHistory(targetPage);
            }
        });

        controls.appendChild(button);
    }

    createButton(
        "Trước",
        page - 1,
        page <= 1
    );

    let startPage = Math.max(1, page - 2);
    let endPage = Math.min(totalPages, startPage + 4);

    if (endPage - startPage < 4) {
        startPage = Math.max(1, endPage - 4);
    }

    for (let i = startPage; i <= endPage; i++) {
        createButton(
            String(i),
            i,
            false,
            i === page
        );
    }

    createButton(
        "Sau",
        page + 1,
        page >= totalPages
    );
}



    // ==========================================
    // ĐỊNH DẠNG THỜI GIAN VIỆT NAM
    // ==========================================

    function formatTime(dateString) {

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


    // ==========================================
    // TẠO URL LỌC NGÀY
    // ==========================================

    function buildHistoryUrl(endpoint, page = null) {

        const params = new URLSearchParams();

        const start = $("startDate").value;
        const end = $("endDate").value;

        if (start) params.append("start_date", start);
        if (end) params.append("end_date", end);

        if (page !== null) {
            params.append("page", page);
        }

        const query = params.toString();

        return query
            ? `${endpoint}?${query}`
            : endpoint;
    }


    // ==========================================
    // GỌI API
    // ==========================================

    async function fetchJSON(url) {

        const response = await fetch(url, {
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(
                data.message || "Không thể tải dữ liệu."
            );
        }

        return data;
    }


    // ==========================================
    // HIỂN THỊ NỘI DUNG AN TOÀN
    // ==========================================

    function createCell(value) {

        const td = document.createElement("td");

        td.textContent = value ?? "--";

        return td;
    }


    function showTableMessage(tbody, columns, message) {

        const tr = document.createElement("tr");
        const td = document.createElement("td");

        td.colSpan = columns;
        td.textContent = message;

        tr.appendChild(td);

        tbody.replaceChildren(tr);
    }


    // ==========================================
    // BIỂU ĐỒ
    // ==========================================

    function renderCharts(readings) {

        const ordered = [...readings].reverse();

        const labels = ordered.map(item =>
            formatTime(item.created_at)
        );

        if (temperatureChart) {
            temperatureChart.destroy();
        }

        if (humidityChart) {
            humidityChart.destroy();
        }

        temperatureChart = new Chart(
            $("temperatureChart"),
            {
                type: "line",

                data: {
                    labels,

                    datasets: [{
                        label: "Nhiệt độ (°C)",

                        data: ordered.map(item =>
                            Number(item.temperature)
                        ),

                        borderColor: "#1680d8",
                        backgroundColor: "rgba(22,128,216,0.12)",
                        fill: true,
                        tension: 0.3
                    }]
                },

                options: {
                    responsive: true,
                    maintainAspectRatio: false,

                    interaction: {
                        intersect: false,
                        mode: "index"
                    },

                    plugins: {
                        legend: {
                            display: true
                        }
                    },

                    scales: {
                        x: {
                            ticks: {
                                maxTicksLimit: 8
                            }
                        },

                        y: {
                            title: {
                                display: true,
                                text: "Nhiệt độ (°C)"
                            }
                        }
                    }
                }
            }
        );


        humidityChart = new Chart(
            $("humidityChart"),
            {
                type: "line",

                data: {
                    labels,

                    datasets: [{
                        label: "Độ ẩm (%)",

                        data: ordered.map(item =>
                            Number(item.humidity)
                        ),

                        borderColor: "#16a6a1",
                        backgroundColor: "rgba(22,166,161,0.12)",
                        fill: true,
                        tension: 0.3
                    }]
                },

                options: {
                    responsive: true,
                    maintainAspectRatio: false,

                    interaction: {
                        intersect: false,
                        mode: "index"
                    },

                    plugins: {
                        legend: {
                            display: true
                        }
                    },

                    scales: {
                        x: {
                            ticks: {
                                maxTicksLimit: 8
                            }
                        },

                        y: {
                            min: 0,
                            max: 100,

                            title: {
                                display: true,
                                text: "Độ ẩm (%)"
                            }
                        }
                    }
                }
            }
        );
    }


    // ==========================================
    // LỊCH SỬ CẢM BIẾN - PHÂN TRANG
    // ==========================================

    async function loadSensorHistory(page = 1, showMessage = true) {

        const tbody = $("sensorHistory");

        try {

            const data = await fetchJSON(
                buildHistoryUrl("/api/history/sensors", page)
            );

            currentSensorPage = data.page;
            totalSensorPages = data.total_pages;

            if (!data.readings || data.readings.length === 0) {

                showTableMessage(
                    tbody,
                    4,
                    "Không có dữ liệu trong khoảng thời gian này."
                );

                renderCharts([]);

                renderPagination(
                    currentSensorPage,
                    totalSensorPages,
                    data.total
                );

                if (showMessage) {
                    $("historyMessage").textContent =
                        "Không tìm thấy dữ liệu cảm biến.";
                }

                return 0;
            }

            const rows = data.readings.map((item, index) => {

                const tr = document.createElement("tr");

                // Số thứ tự liên tục giữa các trang
                const rowNumber =
                    (currentSensorPage - 1) * SENSOR_PAGE_SIZE
                    + index + 1;

                tr.appendChild(createCell(rowNumber));

                tr.appendChild(createCell(
                    Number(item.temperature).toFixed(1)
                ));

                tr.appendChild(createCell(
                    Number(item.humidity).toFixed(1)
                ));

                tr.appendChild(createCell(
                    formatTime(item.created_at)
                ));

                return tr;
            });

            tbody.replaceChildren(...rows);

            renderCharts(data.readings);

            renderPagination(
                data.page,
                data.total_pages,
                data.total
            );

            if (showMessage) {
                $("historyMessage").textContent =
                    `Tìm thấy ${data.total} bản ghi cảm biến.`;
            }

            return data.total;

        } catch (error) {

            showTableMessage(
                tbody,
                4,
                error.message || "Không thể tải lịch sử cảm biến."
            );

            throw error;
        }
    }


    // ==========================================
    // LỊCH SỬ ĐIỀU KHIỂN
    // ==========================================

    
async function loadCommandHistory(page = 1) {

    const data = await fetchJSON(
        buildHistoryUrl("/api/history/commands", page)
    );

    const tbody = $("commandHistory");

    currentCommandPage = data.page;
    totalCommandPages = data.total_pages;

    if (!data.commands || data.commands.length === 0) {

        showTableMessage(
            tbody,
            5,
            "Chưa có lịch sử điều khiển trong khoảng thời gian này."
        );

        renderCommandPagination(
            currentCommandPage,
            totalCommandPages,
            data.total
        );

        return data.total;
    }

    const typeNames = {
        MODE: "Chế độ",
        FAN: "Quạt",
        HEATER: "Hệ thống sưởi"
    };

    const valueNames = {
        AUTO: "AUTO",
        MANUAL: "MANUAL",
        ON: "Bật",
        OFF: "Tắt",
        "1": "Bật",
        "0": "Tắt"
    };

    const statusNames = {
        PENDING: "Đang chờ",
        ACKNOWLEDGED: "Đã xác nhận",
        REJECTED: "Bị từ chối",
        EXPIRED: "Hết hạn"
    };

    const rows = data.commands.map(command => {

        const tr = document.createElement("tr");

        tr.appendChild(createCell(
            `#${command.command_id}`
        ));

        tr.appendChild(createCell(
            typeNames[command.command_type] ||
            command.command_type
        ));

        tr.appendChild(createCell(
            valueNames[String(command.command_value)] ??
            command.command_value
        ));

        tr.appendChild(createCell(
            statusNames[command.status] ||
            command.status
        ));

        tr.appendChild(createCell(
            formatTime(command.created_at)
        ));

        return tr;
    });

    tbody.replaceChildren(...rows);

    renderCommandPagination(
        data.page,
        data.total_pages,
        data.total
    );

    return data.total;
}



    // ==========================================
    // KIỂM TRA NGÀY LỌC
    // ==========================================

    function validateDates() {

        const start = $("startDate").value;
        const end = $("endDate").value;

        if (start && end && start > end) {

            $("historyMessage").textContent =
                "Ngày bắt đầu không được lớn hơn ngày kết thúc.";

            return false;
        }

        return true;
    }


    // ==========================================
    // TẢI TOÀN BỘ LỊCH SỬ
    // ==========================================

    async function loadAll() {

        if (!validateDates()) return;

        $("filterButton").disabled = true;
        $("resetButton").disabled = true;

        $("historyMessage").textContent =
            "Đang tải dữ liệu...";

        try {

            // Khi lọc hoặc tải lại, luôn quay về trang 1
            currentSensorPage = 1;
            currentCommandPage = 1;

            const [sensorCount, commandCount] =
                await Promise.all([
                    loadSensorHistory(1, false),
                    loadCommandHistory(1)
    ]);

            $("historyMessage").textContent =
                `Đã tải ${sensorCount} bản ghi cảm biến và ${commandCount} lệnh điều khiển.`;

        } catch (error) {

            $("historyMessage").textContent =
                error.message || "Không thể tải lịch sử.";

        } finally {

            $("filterButton").disabled = false;
            $("resetButton").disabled = false;
        }
    }


    // ==========================================
    // XUẤT LỊCH SỬ RA FILE EXCEL
    // ==========================================

    async function exportHistoryExcel() {

        if (!validateDates()) return;

        const exportButton = $("exportExcelButton");
        const message = $("historyMessage");

        if (!exportButton) {
            console.error("Không tìm thấy nút Xuất Excel.");
            return;
        }

        try {

            exportButton.disabled = true;
            exportButton.textContent = "Đang xuất Excel...";

            message.textContent = "Đang tạo file Excel...";

            // Sử dụng chung bộ lọc ngày hiện tại
            const exportUrl = buildHistoryUrl(
                "/api/history/export"
            );

            const response = await fetch(exportUrl, {
                method: "GET",
                cache: "no-store"
            });

            // Kiểm tra lỗi từ backend
            if (!response.ok) {

                let errorMessage = "Không thể xuất file Excel.";

                try {
                    const errorData = await response.json();

                    if (errorData.message) {
                        errorMessage = errorData.message;
                    }
                } catch (_) {
                    // Phản hồi không phải JSON
                }

                throw new Error(errorMessage);
            }

            // Kiểm tra phản hồi có phải file Excel không
            const contentType = response.headers.get(
                "Content-Type"
            ) || "";

            if (!contentType.includes(
                "spreadsheetml.sheet"
            )) {
                throw new Error(
                    "Máy chủ không trả về file Excel hợp lệ. " +
                    "Vui lòng kiểm tra trạng thái đăng nhập."
                );
            }

            // Nhận dữ liệu file
            const blob = await response.blob();

            if (blob.size === 0) {
                throw new Error("File Excel không có dữ liệu.");
            }

            // Tạo đường dẫn tải file
            const downloadUrl = URL.createObjectURL(blob);

            const link = document.createElement("a");

            link.href = downloadUrl;

            const now = new Date();

            const timestamp = [
                now.getFullYear(),
                String(now.getMonth() + 1).padStart(2, "0"),
                String(now.getDate()).padStart(2, "0"),
                "_",
                String(now.getHours()).padStart(2, "0"),
                String(now.getMinutes()).padStart(2, "0"),
                String(now.getSeconds()).padStart(2, "0")
            ].join("");

            link.download = `lich_su_long_ap_${timestamp}.xlsx`;

            document.body.appendChild(link);

            link.click();

            link.remove();

            URL.revokeObjectURL(downloadUrl);

            message.textContent =
                "Xuất file Excel thành công!";

        } catch (error) {

            console.error("[EXPORT EXCEL ERROR]", error);

            message.textContent =
                error.message || "Có lỗi khi xuất file Excel.";

        } finally {

            exportButton.disabled = false;
            exportButton.innerHTML = "<span>↓</span> Xuất Excel";
        }
    }

    // ==========================================
    // SỰ KIỆN
    // ==========================================

    $("filterButton").addEventListener(
        "click",
        loadAll
    );

    $("resetButton").addEventListener("click", () => {

        $("startDate").value = "";
        $("endDate").value = "";

        loadAll();
    });
    // Sự kiện xuất Excel
$("exportExcelButton").addEventListener(
    "click",
    exportHistoryExcel
);

    // Tải dữ liệu khi mở trang
    loadAll();

});
