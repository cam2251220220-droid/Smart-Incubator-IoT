document.addEventListener("DOMContentLoaded", () => {

    const profileForm = document.getElementById("profileForm");
    const passwordForm = document.getElementById("passwordForm");

    const profileMessage = document.getElementById("profileMessage");
    const passwordMessage = document.getElementById("passwordMessage");


    // Hiển thị thông báo
    function showMessage(element, message, success) {
        element.textContent = message;
        element.className = success
            ? "account-message success"
            : "account-message error";
    }


    // Định dạng ngày đăng ký
    function formatDate(dateString) {
        if (!dateString) return "--";

        const dateValue = String(dateString).replace(" ", "T");
        const date = new Date(dateValue.endsWith("Z")
            ? dateValue
            : dateValue + "Z"
        );

        if (isNaN(date.getTime())) return dateString;

        return date.toLocaleString("vi-VN", {
            timeZone: "Asia/Ho_Chi_Minh",
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });
    }


    // Tải thông tin tài khoản
    async function loadProfile() {
        try {
            const response = await fetch("/api/account/profile");
            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.message || "Không thể tải thông tin.");
            }

            document.getElementById("fullName").value =
                data.user.full_name || "";

            document.getElementById("email").value =
                data.user.email || "";

            document.getElementById("createdAt").value =
                formatDate(data.user.created_at);

        } catch (error) {
            showMessage(profileMessage, error.message, false);
        }
    }


    // Cập nhật thông tin cá nhân
    profileForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const fullName = document.getElementById("fullName").value.trim();
        const email = document.getElementById("email").value.trim();

        try {
            const response = await fetch("/api/account/profile", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    full_name: fullName,
                    email: email
                })
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.message || "Cập nhật thất bại.");
            }

            showMessage(profileMessage, data.message, true);

        } catch (error) {
            showMessage(profileMessage, error.message, false);
        }
    });


    // Đổi mật khẩu
    passwordForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const currentPassword =
            document.getElementById("currentPassword").value;

        const newPassword =
            document.getElementById("newPassword").value;

        const confirmPassword =
            document.getElementById("confirmPassword").value;

        try {
            const response = await fetch("/api/account/password", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    current_password: currentPassword,
                    new_password: newPassword,
                    confirm_password: confirmPassword
                })
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.message || "Đổi mật khẩu thất bại.");
            }

            showMessage(passwordMessage, data.message, true);

            passwordForm.reset();

        } catch (error) {
            showMessage(passwordMessage, error.message, false);
        }
    });


    loadProfile();

});