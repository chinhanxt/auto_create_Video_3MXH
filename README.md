# 🎬 auto_create_Video_3MXH - Sản xuất Video Tự động 0đ (Offline & Light Web UI)

Dự án tự động hóa sản xuất video ngắn (Tiktok, Reels, Shorts) hoặc video ngang (Youtube) hoàn toàn cục bộ (offline) trên máy tính của bạn với chi phí 0đ, giao diện Web hiện đại, mượt mà và trực quan.

## 🌟 Tính năng nổi bật
* **Dựng video tự động cục bộ**: Tự động sinh kịch bản phân cảnh bằng Gemini, ghép nối giọng thuyết minh Kokoro Offline, tự chọn nhạc nền BGM, và tự động tạo/render video theo các mẫu thiết kế (Templates) đẹp mắt.
* **Tự chọn tài nguyên**: Bạn có thể tự kéo thả ảnh/video, chọn nhạc nền, giọng đọc và mô hình phân tích AI VLM để tự động hóa khâu làm video từ tài nguyên có sẵn.
* **Hệ thống Quản lý tài nguyên & GPU Cực nhạy**: Hỗ trợ kiểm tra CUDA (Nvidia GPU), tự động Git clone ComfyUI, cài đặt thư viện Kokoro (Offline TTS) & tải model weights, cũng như chuẩn bị Playwright Chromium trực tiếp từ giao diện chỉ với 1 click!

---

## 📸 Giao diện ứng dụng (Screenshots)

### 1. Tab: Dựng video cục bộ (Local Video Production)
Giao diện tạo video nhanh chóng từ chủ đề, tự động sinh kịch bản Gemini, cấu hình giọng đọc, tốc độ đọc và xem trước kho mẫu thiết kế.
![Dựng video cục bộ](main-video-local/docs/images/screenshots/tab_local_create.png)

### 2. Tab: Tự chọn tài nguyên (Custom Assets Upload)
Hỗ trợ kéo thả tài nguyên hình ảnh/video của riêng bạn, ghép nhạc nền, và điều khiển mô hình Gemini VLM để tự động phân tích và tạo video.
![Tự chọn tài nguyên](main-video-local/docs/images/screenshots/tab_custom_assets.png)

### 3. Tab: Cài đặt hệ thống & Cài đặt tự động (GitHub Friendly)
Quản lý trạng thái GPU CUDA, tự khởi động ComfyUI cục bộ, và tải nhanh các thành phần phụ thuộc của hệ thống trực tiếp trên giao diện.
![Cài đặt hệ thống](main-video-local/docs/images/screenshots/tab_settings.png)

---

## 🛠️ Hướng dẫn cài đặt & Thiết lập dự án

### Bước 1: Chuẩn bị môi trường Python
Yêu cầu hệ thống đã cài đặt **Python 3.10+** và **git**.
Chạy lệnh sau tại thư mục gốc để thiết lập môi trường ảo `.venv` và cài đặt các thư viện cần thiết:
```bash
make setup
```

### Bước 2: Tạo file cấu hình môi trường (.env)
Copy file mẫu `.env.example` thành `.env` và điền key Gemini của bạn (không yêu cầu trả phí, có thể dùng key Free):
```bash
cp .env.example .env
```
Nội dung file `.env` mẫu:
```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_IMAGE_MODEL=imagen-3.0-generate-002
WHISPER_MODEL=small
WHISPER_DEVICE=cpu
```

### Bước 3: Khởi chạy Web Server
Chạy lệnh khởi động đồng thời cả ComfyUI (nếu có) và FastAPI Backend Web Server:
```bash
make run-local
```
Hoặc chỉ khởi chạy FastAPI Backend:
```bash
make run-local-api
```
Sau khi chạy, hãy mở trình duyệt và truy cập: **`http://localhost:8000`**

### Bước 4: Tự động tải các Model & Công nghệ (Qua Web UI)
Khi truy cập tab **Cài đặt hệ thống** lần đầu tiên, hãy thực hiện cài đặt nhanh các thành phần phụ thuộc:
1. **ComfyUI Server**: Bấm `Tải ComfyUI (Git clone)` nếu máy của bạn chưa có sẵn mã nguồn ComfyUI. Sau đó có thể bấm `🔌 Khởi động ComfyUI` trực tiếp từ Web để bật server vẽ ảnh offline.
2. **Kokoro Offline**: Bấm `Cài đặt Kokoro (pip)` để tự động cài thư viện thuyết minh tiếng Việt giọng offline siêu mượt và tải model weights (~300MB).
3. **Playwright Browser**: Bấm `Tải Chromium Browser` để tải trình duyệt Chromium phục vụ khâu chụp ảnh mẫu thiết kế.

---

## 📂 Cấu trúc thư mục dự án (GitHub Friendly)
Dự án được tối ưu hóa để đưa lên GitHub (loại bỏ các folder nặng như `.venv`, `model/ComfyUI`, `outputs/` qua `.gitignore`):
```text
auto_create_Video_3MXH/
├── main-video-local/
│   ├── web/
│   │   ├── api.py           # Backend FastAPI
│   │   └── static/
│   │       └── index.html   # Web Frontend
│   ├── docs/
│   │   └── images/
│   │       └── screenshots/ # Thư mục ảnh chụp giao diện
│   ├── start_web.sh         # Script chạy nhanh trên Linux
│   └── start_web.bat        # Script chạy nhanh trên Windows
├── model/                   # Thư mục chứa các model offline (Được ignore khi push Git)
├── Makefile                 # Lệnh quản trị dự án nhanh
└── README.md                # Tài liệu hướng dẫn này
```

Chúc bạn tạo ra các video triệu view thành công! 🚀
