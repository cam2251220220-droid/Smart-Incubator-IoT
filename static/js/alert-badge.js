async function updateAlertBadge() {
    const badge = document.getElementById("nav-alert-count");

    if (!badge) return;

    try {
        const response = await fetch("/api/alerts?status=ALL");

        if (!response.ok) {
            throw new Error("Không thể tải số lượng cảnh báo");
        }

        const data = await response.json();

        if (!data.success) return;

        const count = Number(data.unread_count) || 0;

        badge.textContent = count > 99 ? "99+" : count;

        if (count > 0) {
            badge.style.display = "inline-flex";
        } else {
            badge.style.display = "none";
        }

    } catch (error) {
        console.error("Lỗi cập nhật cảnh báo:", error);
    }
}

// Cập nhật ngay khi tải trang
document.addEventListener("DOMContentLoaded", updateAlertBadge);

// Kiểm tra cảnh báo mới mỗi 5 giây
setInterval(updateAlertBadge, 5000);