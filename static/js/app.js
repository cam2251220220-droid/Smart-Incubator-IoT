document.addEventListener("DOMContentLoaded", function () {

    // Tự động ẩn thông báo Flash
    const messages = document.querySelectorAll(".alert");

    messages.forEach(function (message) {
        setTimeout(function () {
            message.style.transition = "opacity 0.5s";
            message.style.opacity = "0";

            setTimeout(function () {
                message.remove();
            }, 500);

        }, 4000);
    });


    // Kiểm tra định dạng email
    function checkEmail(email) {
        const pattern = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
        return pattern.test(email);
    }


    // Hiển thị trạng thái của ô nhập
    function setFieldState(field, errorElement, message) {

        if (message) {
            field.classList.remove("is-valid");
            field.classList.add("is-invalid");

            field.setAttribute("aria-invalid", "true");
            errorElement.textContent = message;

        } else {
            field.classList.remove("is-invalid");
            errorElement.textContent = "";
            field.setAttribute("aria-invalid", "false");

            if (field.value.trim() !== "") {
                field.classList.add("is-valid");
            } else {
                field.classList.remove("is-valid");
            }
        }
    }


    // Lấy ô nhập và vị trí hiển thị lỗi
    function getElements(name) {
        return {
            field: document.getElementById(name),
            error: document.getElementById(name + "_error")
        };
    }


    // Kiểm tra họ tên
    function validateFullName() {

        const { field, error } = getElements("full_name");

        if (!field || !error) return true;

        let message = "";

        if (!field.value.trim()) {
            message = "Vui lòng nhập họ và tên.";
        } else if (field.value.trim().length < 2) {
            message = "Họ và tên phải có ít nhất 2 ký tự.";
        }

        setFieldState(field, error, message);

        return message === "";
    }


    // Kiểm tra email
    function validateEmail() {

        const { field, error } = getElements("email");

        if (!field || !error) return true;

        let message = "";

        if (!field.value.trim()) {
            message = "Vui lòng nhập email.";
        } else if (!checkEmail(field.value.trim())) {
            message = "Email không đúng định dạng.";
        }

        setFieldState(field, error, message);

        return message === "";
    }


    // Kiểm tra mật khẩu
    function validatePassword() {

        const { field, error } = getElements("password");

        if (!field || !error) return true;

        let message = "";

        if (!field.value) {
            message = "Vui lòng nhập mật khẩu.";
        } else if (field.value.length < 8) {
            message = "Mật khẩu phải có ít nhất 8 ký tự.";
        }

        setFieldState(field, error, message);

        return message === "";
    }


    // Kiểm tra xác nhận mật khẩu
    function validateConfirmPassword() {

        const { field, error } = getElements("confirm_password");
        const password = document.getElementById("password");

        if (!field || !error || !password) return true;

        let message = "";

        if (!field.value) {
            message = "Vui lòng xác nhận mật khẩu.";
        } else if (field.value !== password.value) {
            message = "Mật khẩu xác nhận không khớp.";
        }

        setFieldState(field, error, message);

        return message === "";
    }


    // Gắn kiểm tra trực tiếp khi nhập
    const registerForm = document.getElementById("registerForm");

    if (registerForm) {

        const fullName = document.getElementById("full_name");
        const email = document.getElementById("email");
        const password = document.getElementById("password");
        const confirmPassword = document.getElementById("confirm_password");

        fullName.addEventListener("blur", validateFullName);
        email.addEventListener("blur", validateEmail);
        password.addEventListener("blur", validatePassword);
        confirmPassword.addEventListener("blur", validateConfirmPassword);

        fullName.addEventListener("input", function () {
            validateFullName();
        });

        email.addEventListener("input", function () {
            validateEmail();
        });

        password.addEventListener("input", function () {
            validatePassword();

            if (confirmPassword.value) {
                validateConfirmPassword();
            }
        });

        confirmPassword.addEventListener("input", validateConfirmPassword);


        registerForm.addEventListener("submit", function (event) {

            const validName = validateFullName();
            const validEmail = validateEmail();
            const validPassword = validatePassword();
            const validConfirm = validateConfirmPassword();

            if (!validName || !validEmail ||
                !validPassword || !validConfirm) {

                event.preventDefault();

                const firstInvalid = registerForm.querySelector(".is-invalid");

                if (firstInvalid) {
                    firstInvalid.focus();
                }
            }
        });

    }


    // Kiểm tra trang đăng nhập
    const loginForm = document.getElementById("loginForm");

    if (loginForm) {

        const email = document.getElementById("email");
        const password = document.getElementById("password");

        function validateLoginEmail() {
            return validateEmail();
        }

        function validateLoginPassword() {

            const { field, error } = getElements("password");

            if (!field || !error) return true;

            let message = "";

            if (!field.value) {
                message = "Vui lòng nhập mật khẩu.";
            }

            setFieldState(field, error, message);

            return message === "";
        }

        email.addEventListener("blur", validateLoginEmail);
        password.addEventListener("blur", validateLoginPassword);

        email.addEventListener("input", validateLoginEmail);
        password.addEventListener("input", validateLoginPassword);

        loginForm.addEventListener("submit", function (event) {

            const validEmail = validateLoginEmail();
            const validPassword = validateLoginPassword();

            if (!validEmail || !validPassword) {
                event.preventDefault();

                const firstInvalid = loginForm.querySelector(".is-invalid");

                if (firstInvalid) {
                    firstInvalid.focus();
                }
            }
        });
    }


    // Khôi phục trạng thái lỗi do Backend trả về
    document.querySelectorAll(".error-message").forEach(function (error) {

        if (error.textContent.trim() !== "") {

            const fieldId = error.id.replace("_error", "");
            const field = document.getElementById(fieldId);

            if (field) {
                field.classList.add("is-invalid");
                field.setAttribute("aria-invalid", "true");
            }
        }
    });
// ======================================
// DASHBOARD - NHAN DU LIEU TU FLASK API
// ======================================

const temperatureElement = document.getElementById("temperature");

if (temperatureElement) {

    async function loadMonitoringData() {

        try {

            const response = await fetch(
                "/api/monitoring/latest",
                {
                    method: "GET",
                    cache: "no-store"
                }
            );

            if (response.status === 401 || response.redirected) {
                window.location.href = "/login";
                return;
            }

            if (!response.ok) {
                throw new Error("Không thể lấy dữ liệu từ máy chủ");
            }

            const data = await response.json();

            // Cập nhật trạng thái kết nối
            const connectionText =
                document.getElementById("connection-text");

            const statusDot =
                document.getElementById("status-dot");

            if (!data.online) {

                connectionText.textContent =
                    "ESP32 đang ngoại tuyến";

                statusDot.classList.add("offline");
                statusDot.classList.remove("online");

            } else {

                statusDot.classList.add("online");
                statusDot.classList.remove("offline");

                if (data.sensor_status === "ERROR") {
                    connectionText.textContent =
                        "ESP32 đang kết nối nhưng cảm biến bị lỗi";
                } else {
                    connectionText.textContent =
                        "ESP32 đang kết nối";
                }
            }

            // Cập nhật nhiệt độ và độ ẩm
            const temperature =
                document.getElementById("temperature");

            const humidity =
                document.getElementById("humidity");

            const temperatureMessage =
                document.getElementById("temperature-message");

            const humidityMessage =
                document.getElementById("humidity-message");

            if (
                data.temperature !== null &&
                data.humidity !== null
            ) {

                temperature.textContent =
                    Number(data.temperature).toFixed(1) + " °C";

                humidity.textContent =
                    Number(data.humidity).toFixed(1) + " %";

                temperatureMessage.textContent =
                    "Dữ liệu cảm biến hợp lệ";

                humidityMessage.textContent =
                    "Dữ liệu cảm biến hợp lệ";

            } else {

                temperature.textContent = "-- °C";
                humidity.textContent = "-- %";

                temperatureMessage.textContent =
                    data.sensor_status === "ERROR"
                        ? "Cảm biến DHT22 bị lỗi"
                        : "Chưa có dữ liệu hợp lệ";

                humidityMessage.textContent =
                    data.sensor_status === "ERROR"
                        ? "Cảm biến DHT22 bị lỗi"
                        : "Chưa có dữ liệu hợp lệ";
            }

            // Cập nhật trạng thái thiết bị
            document.getElementById("fan-status").textContent =
                data.fan_status ? "Đang bật" : "Đang tắt";

            document.getElementById("heater-status").textContent =
                data.heater_status ? "Đang bật" : "Đang tắt";

            document.getElementById("mode").textContent =
                data.mode;

            document.getElementById("target-temperature").textContent =
                Number(data.target_temperature).toFixed(1) + " °C";

            // Thời điểm cập nhật
            document.getElementById("last-update").textContent =
                data.created_at || "Chưa có dữ liệu hợp lệ";

        } catch (error) {

            console.error("Lỗi giám sát:", error);

            document.getElementById("connection-text").textContent =
                "Không thể kết nối Backend";

            document.getElementById("status-dot")
                .classList.add("offline");
        }
    }

    // Tải dữ liệu ngay khi mở Dashboard
    loadMonitoringData();

    // Tự động cập nhật mỗi 5 giây
    setInterval(loadMonitoringData, 5000);
}
});