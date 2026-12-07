
import os
import time
import requests

from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from urllib.parse import quote

load_dotenv()

BLYNK_TOKEN = os.getenv("BLYNK_AUTH_TOKEN")
BLYNK_BASE_URL = "https://blynk.cloud/external/api"

# Thời gian chờ tối đa cho mỗi request
BLYNK_TIMEOUT = 5

# Số request đọc Virtual Pin được thực hiện đồng thời
MAX_WORKERS = 5


def check_token():
    if not BLYNK_TOKEN:
        raise ValueError("Chưa cấu hình BLYNK_AUTH_TOKEN")


def get_pin(pin):
    check_token()

    url = (
        f"{BLYNK_BASE_URL}/get"
        f"?token={quote(BLYNK_TOKEN)}&{pin}"
    )

    response = requests.get(
        url,
        timeout=BLYNK_TIMEOUT
    )

    if not response.ok:
        raise Exception(
            f"HTTP {response.status_code}: {response.text}"
        )

    return response.text.strip().strip('"')


def update_pin(pin, value):
    """Gửi lệnh cập nhật Virtual Pin lên Blynk."""

    check_token()

    response = requests.get(
        f"{BLYNK_BASE_URL}/update",
        params={
            "token": BLYNK_TOKEN,
            pin: value
        },
        timeout=BLYNK_TIMEOUT
    )

    response.raise_for_status()

    return True


def _read_one_pin(pin):
    """Đọc một Virtual Pin, không làm gián đoạn các pin khác."""

    try:
        return pin, get_pin(pin)

    except Exception as error:
        print(f"[BLYNK ERROR] {pin}: {error}")
        return pin, None


def get_incubator_data():
    """
    Đọc các Virtual Pin đồng thời.
    Giảm thời gian chờ so với đọc tuần tự.
    """

    pins = [
        "V0", "V1", "V2", "V3",
        "V4", "V5", "V7", "V8", "V9"
    ]

    data = {pin: None for pin in pins}

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as executor:

        futures = [
            executor.submit(_read_one_pin, pin)
            for pin in pins
        ]

        for future in as_completed(futures):
            pin, value = future.result()
            data[pin] = value

    return data


def is_hardware_connected():
    """Kiểm tra trạng thái kết nối phần cứng ESP32 trên Blynk."""

    check_token()

    response = requests.get(
        f"{BLYNK_BASE_URL}/isHardwareConnected",
        params={"token": BLYNK_TOKEN},
        timeout=BLYNK_TIMEOUT
    )

    response.raise_for_status()

    result = response.text.strip().lower()

    print("[BLYNK CONNECTION CHECK]", result)

    return result == "true"


def update_pin_and_verify(pin, value, attempts=5, delay=1):
    """
    Gửi lệnh lên Blynk và kiểm tra lại giá trị Virtual Pin.
    Chỉ trả về True khi đọc lại đúng giá trị yêu cầu.
    """

    if not is_hardware_connected():
        raise ConnectionError(
            "ESP32 đang mất kết nối Blynk"
        )

    update_pin(pin, value)

    expected = str(value).strip()

    for _ in range(attempts):
        time.sleep(delay)

        actual = get_pin(pin)

        if str(actual).strip().strip('"') == expected:
            return True

    raise TimeoutError(
        f"ESP32 chưa xác nhận lệnh {pin}={value}"
    )
