
document.addEventListener("DOMContentLoaded", () => {

    const slider = document.getElementById("temperatureSlider");
    const value = document.getElementById("temperatureValue");
    const message = document.getElementById("settingsMessage");

    const decreaseButton = document.getElementById("decreaseButton");
    const increaseButton = document.getElementById("increaseButton");
    const saveButton = document.getElementById("saveSettingsButton");

    const MIN_TEMPERATURE = 20;
    const MAX_TEMPERATURE = 45;
    const STEP = 0.5;

    // Hiển thị nhiệt độ hiện tại
    function updateDisplay() {
        value.textContent = Number(slider.value).toFixed(1);
    }

    // Hiển thị thông báo
    function showMessage(text, type) {
        message.textContent = text;
        message.className = `notice-box ${type}`;
    }

    // Thay đổi nhiệt độ bằng thanh trượt
    slider.addEventListener("input", () => {
        updateDisplay();
        message.textContent = "";
        message.className = "notice-box";
    });

    // Giảm nhiệt độ
    decreaseButton.addEventListener("click", () => {
        slider.value = Math.max(
            MIN_TEMPERATURE,
            Number(slider.value) - STEP
        );

        updateDisplay();
        message.textContent = "";
        message.className = "notice-box";
    });

    // Tăng nhiệt độ
    increaseButton.addEventListener("click", () => {
        slider.value = Math.min(
            MAX_TEMPERATURE,
            Number(slider.value) + STEP
        );

        updateDisplay();
        message.textContent = "";
        message.className = "notice-box";
    });

    // Lưu nhiệt độ cài đặt
    saveButton.addEventListener("click", async () => {

        const temperature = Number(slider.value);

        if (
            !Number.isFinite(temperature) ||
            temperature < MIN_TEMPERATURE ||
            temperature > MAX_TEMPERATURE
        ) {
            showMessage(
                "Nhiệt độ cài đặt phải từ 20 đến 45°C.",
                "error"
            );
            return;
        }

        saveButton.disabled = true;
        saveButton.textContent = "Đang lưu...";

        try {

            const response = await fetch("/api/settings", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    target_temperature: temperature
                })
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.message || "Không thể lưu nhiệt độ cài đặt."
                );
            }

            // Cập nhật giá trị theo dữ liệu server trả về
            slider.value = data.target_temperature;
            updateDisplay();

            showMessage(
                data.message || "Đã lưu nhiệt độ cài đặt thành công.",
                "success"
            );

        } catch (error) {

            showMessage(
                error.message || "Không thể kết nối đến máy chủ.",
                "error"
            );

        } finally {

            saveButton.disabled = false;
            saveButton.textContent = "Lưu cài đặt";

        }
    });

    // Hiển thị giá trị ban đầu
    updateDisplay();

});
