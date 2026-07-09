🏗 BẢN THIẾT KẾ DỰ ÁN: AUTO VIDEO CREATOR (Bản 0đ - Chạy Local)
1. Lõi Công Nghệ & Giao Diện (Stack & UI)
Mô hình hoạt động: Local Server-Client (Chạy server ngầm bằng Python và hiển thị giao diện qua trình duyệt web mặc định của người dùng).

Động cơ xử lý (Core - Python):

Sinh nội dung, ảnh: Gọi script tương tác với file kịch bản/ảnh đã chuẩn bị.

Xóa Logo: IOPaint.

Tạo giọng đọc: Kokoro TTS.

Tạo phụ đề: Whisper.

Dựng video: MoviePy + FFmpeg.

Giao diện Web Local (Frontend):

Lựa chọn 1 (Dựng siêu tốc): Dùng Gradio hoặc Streamlit. Bạn chỉ code Python, thư viện sẽ tự động vẽ ra giao diện web có sẵn khung phát video và upload file.

Lựa chọn 2 (Tùy biến cao): Dùng FastAPI làm backend nội bộ. Giao diện viết bằng HTML/Tailwind CSS/JS kết nối qua API. Trải nghiệm người dùng sẽ giống như đang dùng một website chuyên nghiệp.

2. Công Nghệ Đóng Gói (Packaging & Runner)
Sử dụng Node.js làm "nhạc trưởng" để tự động hóa toàn bộ quá trình thiết lập phức tạp của Python.

Tệp điều khiển trung tâm: package.json.

Kịch bản chạy ngầm (Scripts): Cấu hình file package.json để tự động thực hiện các tác vụ sau:

Kiểm tra máy người dùng đã có Python chưa.

Chạy lệnh python -m venv venv để tạo môi trường ảo độc lập (không làm rác máy người dùng).

Chạy pip install -r requirements.txt để cài toàn bộ thư viện AI.

Kiểm tra và tự động tải file Model trọng số (Kokoro, Whisper) nếu đây là lần chạy đầu tiên.

Khởi động Web Server (Gradio/FastAPI) và tự động bật trình duyệt trỏ tới [http://127.0.0.1](http://127.0.0.1):xxxx.

3. Phương Thức Phân Phối (Distribution)
Không cần build ra file .exe nặng nề, không tốn phí duy trì server.

Nơi lưu trữ: Đẩy toàn bộ thư mục dự án lên một kho công khai trên GitHub.

Trải nghiệm người dùng cuối: Họ chỉ cần cài sẵn Node.js và Python trên máy, sau đó mở Terminal và gõ 1 dòng lệnh duy nhất:

Bash
npx github:ten-tai-khoan-github-cua-ban/ten-du-an
4. Cấu Trúc Thư Mục Mẫu (Project Structure)
Plaintext
/auto-video-creator
 ├── package.json           # Tệp điều khiển npm (Kịch bản cài đặt & khởi chạy)
 ├── requirements.txt       # Danh sách thư viện Python
 ├── main.py                # File gốc khởi động Web Server / Gradio
 ├── /core                  # Code Python xử lý: Kokoro, Whisper, MoviePy
 ├── /models                # Thư mục trống (Code sẽ tự tải model AI về đây)
 ├── /assets                # Kho ảnh nhân vật, bối cảnh mặc định
 └── /web                   # File HTML/CSS/JS (Nếu dùng FastAPI)