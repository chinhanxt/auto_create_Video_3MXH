# 🎬 Pixelle-Video (Local Only)

Pixelle-Video đã được chuyển đổi thành phiên bản **Local Only**, loại bỏ hoàn toàn các dịch vụ đám mây trả phí (ComfyUI, RunningHub, Kling, OpenAI, Dashscope) để hướng tới một quy trình tạo video tự động 100% miễn phí/cục bộ trên máy cá nhân.

## 🚀 Các công nghệ sử dụng
- **Kịch bản & Ảnh minh họa (Gemini):** Tự động sinh kịch bản tiếng Việt và ảnh minh họa (Imagen) sử dụng API Gemini miễn phí.
- **Giọng đọc tiếng Việt (Kokoro):** Tích hợp bộ thư viện giọng đọc Kokoro tiếng Việt chất lượng cao chạy trực tiếp trên GPU/CPU nội bộ mà không cần kết nối internet.
- **Dựng khung hình (Playwright):** Render các mẫu thiết kế HTML (HTML templates) thành ảnh chất lượng cao.
- **Biên tập video (FFmpeg):** Ghép nối khung hình, giọng đọc, và hiệu ứng thành video MP4 hoàn chỉnh.

---

## 🛠️ Hướng dẫn cài đặt và sử dụng

### 1. Cấu hình môi trường
Sao chép tệp cấu hình mẫu `.env.example` thành `.env` và điền khóa API Gemini của bạn:
```bash
cp .env.example .env
```

Mở tệp `.env` và thiết lập khóa API Gemini của bạn:
```bash
GEMINI_API_KEY="your_gemini_api_key_here"
```

### 2. Khởi chạy ứng dụng Web UI
Khởi chạy giao diện Streamlit bằng lệnh:
```bash
./.venv/bin/streamlit run web/app.py
```

Sau khi ứng dụng khởi chạy thành công, truy cập địa chỉ mặc định: [http://localhost:8501](http://localhost:8501).

---

## ⚙️ Các chế độ tạo video

1. **Auto (Tự động):** 
   - Nhập vào chủ đề bạn mong muốn.
   - Hệ thống tự động sinh kịch bản chi tiết và ảnh minh họa tương ứng thông qua Gemini.
2. **Manual (Nhập tay):**
   - Nhập trực tiếp lời thoại tiếng Việt và mô tả ảnh (tiếng Anh) cho từng phân cảnh.
   - Hỗ trợ tải lên ảnh tùy chọn của riêng bạn cho mỗi phân cảnh.

---

## 📁 Cấu trúc thư mục Output
Toàn bộ tài nguyên sinh ra (ảnh minh họa, lời thoại thoại WAV, phân cảnh video MP4, video hoàn chỉnh và tệp tin manifest mô tả phân cảnh) được lưu tại:
`outputs/jobs/job_[timestamp]_[uuid]/`

Nhờ đó, các tài nguyên kịch bản đã sinh sẽ luôn được giữ lại nguyên vẹn kể cả khi tiến trình kết xuất video cuối cùng gặp sự cố.
