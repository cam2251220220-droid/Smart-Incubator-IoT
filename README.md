# Smart Incubator -- Ứng dụng Web quản lý lồng ấp thông minh

## 1. Giới thiệu

**Smart Incubator** là ứng dụng Web thuộc đề tài **"Ứng dụng IOT cho hệ thống lồng ấp thông minh"**. Ứng dụng được xây dựng
bằng Python Flask, sử dụng SQLite để lưu trữ dữ liệu và kết nối với
Blynk Cloud thông qua Blynk HTTP API.

Ứng dụng hỗ trợ đăng ký, đăng nhập, theo dõi nhiệt độ và độ ẩm, xem
trạng thái thiết bị, điều khiển chế độ vận hành, cài đặt nhiệt độ mục
tiêu, tra cứu lịch sử dữ liệu và quản lý cảnh báo.

## 2. Công nghệ sử dụng

-   Python
-   Flask và Flask Blueprint
-   SQLite
-   Blynk Cloud / Blynk HTTP API
-   HTML, CSS, JavaScript và Jinja2
-   Chart.js (nếu được tích hợp trong giao diện)

## 3. Cấu trúc thư mục dự án

Cây thư mục dưới đây được tổng hợp theo ảnh cấu trúc thực tế do người
phát triển cung cấp.

``` text
longApWebApp/
│
├── __pycache__/
├── database/
│   └── incubator.db
│
├── routes/
│   ├── __pycache__/
│   ├── __init__.py
│   ├── account.py
│   ├── alerts.py
│   ├── auth.py
│   ├── control.py
│   ├── dashboard.py
│   ├── history.py
│   ├── monitoring.py
│   └── settings.py
│
├── services/
│   ├── __pycache__/
│   ├── auth_service.py
│   ├── blynk_service.py
│   ├── device_service.py
│   └── monitoring_service.py
│
├── static/
│   ├── css/
│   │   └── style.css
│   ├── images/
│   └── js/
│       ├── account.js
│       ├── alert-badge.js
│       ├── alerts.js
│       ├── app.js
│       ├── control.js
│       ├── dashboard.js
│       ├── history.js
│       └── settings.js
│
├── templates/
│   ├── account.html
│   ├── alerts.html
│   ├── base.html
│   ├── control.html
│   ├── dashboard.html
│   ├── history.html
│   ├── login.html
│   ├── register.html
│   └── settings.html
│
├── venv/
│
├── .env
├── app.py
├── database.py
├── README.md
├── requirements.txt
└── test_blynk.py
```

`__pycache__/` và `venv/` là các thư mục môi trường/phát sinh khi chạy
Python. Thông thường không cần đưa nội dung của chúng lên Git
repository. Thư mục `static/images/` được giữ trong cây thư mục theo
ảnh; ảnh không thể hiện tệp con bên trong.

## 4. Mô tả các thành phần

### 4.1. Thư mục gốc

  -----------------------------------------------------------------------
  Tệp                                 Chức năng
  ----------------------------------- -----------------------------------
  `app.py`                            Khởi tạo ứng dụng Flask, cấu hình
                                      ứng dụng và đăng ký các Blueprint.

  `database.py`                       Quản lý kết nối SQLite và các thao
                                      tác hỗ trợ cơ sở dữ liệu.

  `.env`                              Lưu biến môi trường như Blynk Auth
                                      Token và Flask Secret Key.

  `requirements.txt`                  Danh sách thư viện Python cần cài
                                      đặt.

  `test_blynk.py`                     Tệp kiểm tra giao tiếp với Blynk
                                      API.

  `README.md`                         Tài liệu giới thiệu và hướng dẫn dự
                                      án.
  -----------------------------------------------------------------------

### 4.2. Thư mục `database/`

  Tệp              Chức năng
  ---------------- ----------------------------------------
  `incubator.db`   Tệp cơ sở dữ liệu SQLite của ứng dụng.

### 4.3. Thư mục `routes/`

Thư mục chứa các Flask Blueprint, chia ứng dụng theo từng nhóm chức
năng.

  -----------------------------------------------------------------------
  Tệp                                 Chức năng
  ----------------------------------- -----------------------------------
  `__init__.py`                       Khởi tạo package Python cho
                                      `routes`.

  `auth.py`                           Xử lý đăng ký, đăng nhập, đăng xuất
                                      và xác thực người dùng.

  `account.py`                        Xử lý chức năng quản lý thông tin
                                      tài khoản.

  `dashboard.py`                      Xử lý trang tổng quan và dữ liệu
                                      tổng hợp.

  `monitoring.py`                     Xử lý chức năng giám sát và API dữ
                                      liệu cảm biến.

  `control.py`                        Xử lý yêu cầu điều khiển và trạng
                                      thái chế độ vận hành.

  `settings.py`                       Xử lý cài đặt nhiệt độ mục tiêu và
                                      đồng bộ với Blynk.

  `history.py`                        Truy vấn dữ liệu lịch sử để hiển
                                      thị trên giao diện.

  `alerts.py`                         Xử lý danh sách cảnh báo và thao
                                      tác quản lý cảnh báo.
  -----------------------------------------------------------------------

### 4.4. Thư mục `services/`

Thư mục tập trung các xử lý nghiệp vụ và phần giao tiếp với dịch vụ bên
ngoài.

  -----------------------------------------------------------------------
  Tệp                                 Chức năng
  ----------------------------------- -----------------------------------
  `auth_service.py`                   Xử lý nghiệp vụ liên quan đến xác
                                      thực người dùng.

  `blynk_service.py`                  Giao tiếp với Blynk Cloud, ví dụ
                                      đọc/cập nhật Virtual Pin và kiểm
                                      tra kết nối thiết bị.

  `device_service.py`                 Xử lý nghiệp vụ liên quan đến thiết
                                      bị lồng ấp.

  `monitoring_service.py`             Hỗ trợ xử lý dữ liệu và nghiệp vụ
                                      giám sát thiết bị.
  -----------------------------------------------------------------------

### 4.5. Thư mục `templates/`

Chứa các trang HTML được Flask kết xuất bằng Jinja2.

  Tệp                Chức năng
  ------------------ -----------------------------------------
  `base.html`        Bố cục giao diện dùng chung.
  `login.html`       Giao diện đăng nhập.
  `register.html`    Giao diện đăng ký tài khoản.
  `dashboard.html`   Giao diện tổng quan hệ thống.
  `control.html`     Giao diện điều khiển thiết bị.
  `history.html`     Giao diện tra cứu lịch sử.
  `alerts.html`      Giao diện theo dõi và quản lý cảnh báo.
  `settings.html`    Giao diện cài đặt nhiệt độ mục tiêu.
  `account.html`     Giao diện quản lý tài khoản.

### 4.6. Thư mục `static/`

**`static/css/`**

  Tệp           Chức năng
  ------------- ------------------------------------------------------
  `style.css`   Định nghĩa kiểu dáng, bố cục và định dạng giao diện.

**`static/js/`**

  -----------------------------------------------------------------------
  Tệp                                 Chức năng
  ----------------------------------- -----------------------------------
  `app.js`                            Xử lý JavaScript dùng chung của ứng
                                      dụng.

  `account.js`                        Xử lý tương tác phía trình duyệt
                                      trên trang tài khoản.

  `alert-badge.js`                    Xử lý huy hiệu/thông báo cảnh báo.

  `alerts.js`                         Xử lý tương tác trên trang cảnh
                                      báo.

  `control.js`                        Xử lý tương tác và gửi yêu cầu điều
                                      khiển.

  `dashboard.js`                      Xử lý cập nhật dữ liệu và tương tác
                                      trang tổng quan.

  `history.js`                        Xử lý lọc và hiển thị dữ liệu lịch
                                      sử.

  `settings.js`                       Xử lý tương tác trên trang cài đặt.
  -----------------------------------------------------------------------

**`static/images/`**: chứa hình ảnh và tài nguyên đồ họa sử dụng trong
giao diện nếu có.

## 5. Kiến trúc hoạt động tổng quát

``` text
DHT22
  │
  ▼
ESP32 ─────► Relay ─────► Quạt / Bóng đèn sưởi
  │
  ▼
Blynk Cloud
  ▲
  │ Blynk HTTP API
  ▼
Flask Web Application
  │
  ├── routes/       Tiếp nhận yêu cầu và điều phối chức năng
  ├── services/    Xử lý nghiệp vụ và giao tiếp Blynk
  ├── database.py  Kết nối cơ sở dữ liệu
  ├── database/    Lưu trữ SQLite
  ├── templates/   Giao diện HTML
  └── static/      CSS, JavaScript và hình ảnh
```

Luồng hoạt động:

1.  DHT22 đo nhiệt độ và độ ẩm trong lồng ấp.
2.  ESP32 đọc dữ liệu cảm biến và thực hiện chương trình điều khiển.
3.  ESP32 trao đổi dữ liệu với Blynk Cloud thông qua Virtual Pin.
4.  Flask sử dụng Blynk HTTP API để đọc hoặc cập nhật dữ liệu và lệnh
    điều khiển.
5.  Các route tiếp nhận yêu cầu từ trình duyệt, phối hợp với service và
    cơ sở dữ liệu để xử lý.
6.  Flask trả dữ liệu về giao diện HTML và JavaScript.

Dữ liệu trên Web được đồng bộ theo chu kỳ cấu hình trong ứng dụng, không
nên hiểu là truyền dữ liệu tức thời tuyệt đối.

## 6. Quy ước Virtual Pin trên Blynk

  Virtual Pin   Nội dung
  ------------- ----------------------------------------------
  V0            Nhiệt độ
  V1            Độ ẩm
  V2            Trạng thái quạt
  V3            Chế độ AUTO / MANUAL
  V4            Điều khiển quạt thủ công
  V5            Nhiệt độ cài đặt dùng chung cho quạt và sưởi
  V7            Trạng thái hệ thống sưởi
  V8            Điều khiển sưởi thủ công
  V9            Trạng thái cảm biến

**V5 là một ngưỡng cài đặt dùng chung** cho quạt và hệ thống sưởi, không
phải hai ngưỡng độc lập.

## 7. Cài đặt môi trường

### 7.1. Yêu cầu

-   Windows 10/11 hoặc hệ điều hành hỗ trợ Python.
-   Python 3.x và pip.
-   Visual Studio Code (khuyến nghị).
-   Tài khoản Blynk Cloud và ESP32 đã được cấu hình.

### 7.2. Mở dự án

Mở thư mục dự án bằng Visual Studio Code, ví dụ:

``` text
D:\longApWebApp
```

### 7.3. Tạo và kích hoạt môi trường ảo

Nếu chưa có môi trường ảo:

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Nếu sử dụng Command Prompt:

``` bat
venv\Scripts\activate
```

Nếu `venv` đã tồn tại, chỉ cần kích hoạt môi trường tương ứng.

### 7.4. Cài đặt thư viện

Tại thư mục gốc dự án, chạy:

``` bash
pip install -r requirements.txt
```

### 7.5. Cấu hình biến môi trường

Tạo hoặc cập nhật `.env` theo đúng tên biến mà mã nguồn đang sử dụng. Ví
dụ:

``` env
BLYNK_AUTH_TOKEN=YOUR_BLYNK_AUTH_TOKEN
SECRET_KEY=YOUR_SECRET_KEY
```

Thay các giá trị minh họa bằng thông tin cấu hình thực tế. Không chia sẻ
công khai nội dung `.env`, Blynk Auth Token hoặc khóa bí mật.

## 8. Khởi chạy ứng dụng

Sau khi kích hoạt môi trường ảo và cài đặt thư viện:

``` bash
python app.py
```

Mở trình duyệt và truy cập địa chỉ Flask hiển thị trong Terminal. Với
cấu hình mặc định thường gặp:

``` text
http://127.0.0.1:5000
```

Địa chỉ và cổng có thể thay đổi theo cấu hình trong `app.py`.

## 9. Kiểm tra kết nối Blynk

Dự án có tệp `test_blynk.py` để hỗ trợ kiểm tra giao tiếp với Blynk API:

``` bash
python test_blynk.py
```

Cần sử dụng token hợp lệ được cấu hình trong môi trường. Không chia sẻ
kết quả terminal nếu có chứa thông tin bí mật.

## 10. Kiểm tra hoạt động tổng quát

1.  Khởi động ESP32 và kiểm tra kết nối Wi-Fi.
2.  Kiểm tra trạng thái kết nối thiết bị với Blynk Cloud.
3.  Kiểm tra dữ liệu nhiệt độ, độ ẩm và trạng thái cảm biến trên Blynk.
4.  Khởi chạy ứng dụng Flask.
5.  Đăng nhập vào ứng dụng Web.
6.  Kiểm tra trang tổng quan và giám sát.
7.  Kiểm tra điều khiển AUTO/MANUAL trong điều kiện an toàn.
8.  Thay đổi nhiệt độ cài đặt và kiểm tra giá trị V5.
9.  Kiểm tra lịch sử dữ liệu và chức năng cảnh báo.

Chỉ kết luận một chức năng kiểm thử thành công sau khi đã thực hiện và
xác nhận kết quả thực tế.

## 11. Lưu ý bảo mật và an toàn

-   Không đưa `.env`, Blynk Auth Token, mật khẩu hoặc `SECRET_KEY` thật
    lên repository công khai.
-   Không đưa `venv/` và `__pycache__/` lên Git repository.
-   Sao lưu `database/incubator.db` trước khi thay thế hoặc chỉnh sửa dữ
    liệu.
-   Không sử dụng Flask Debug Mode khi triển khai công khai.
-   Kiểm tra quyền truy cập đối với các API điều khiển.
-   Bóng đèn sưởi sử dụng điện áp 220V; cần cách điện, che chắn đầu nối
    và có biện pháp bảo vệ điện phù hợp.
-   Thùng xốp là vật liệu dễ cháy. Cần bố trí bộ phận sinh nhiệt an
    toàn, tránh tiếp xúc với thành thùng và không vận hành khi chưa kiểm
    tra hệ thống điện.

## 12. Thông tin dự án

-   **Tên đề tài:** Xây dựng lồng ấp thông minh, ứng dụng IoT và hệ
    thống sưởi.
-   **Vi điều khiển:** ESP32.
-   **Cảm biến:** DHT22 / AM2302.
-   **Nền tảng IoT:** Blynk Cloud.
-   **Backend:** Python Flask.
-   **Cơ sở dữ liệu:** SQLite.
-   **Giao diện:** HTML, CSS, JavaScript và Jinja2.
