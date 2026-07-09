================================================================================
              🚀 WORKFLOW HỆ THỐNG: AUTO VIDEO CREATOR (LOCAL 0Đ)
================================================================================

[ GIAI ĐOẠN 1: KHỞI CHẠY & TỰ ĐỘNG THIẾT LẬP ]
      │
      ├─➤ Lệnh: `npx github:username/auto-video-creator`
      ├─➤ Node.js (package.json) tiếp quản:
      │     ├─ Tạo môi trường ảo (Python venv)
      │     ├─ Cài đặt thư viện AI (pip install)
      │     └─ Kéo Model (Kokoro, Whisper) về thư mục `/models`
      │
      └─➤ Kích hoạt Local Web Server (Gradio / FastAPI) ➔ Mở Trình duyệt

================================================================================

[ GIAI ĐOẠN 2: DỮ LIỆU ĐẦU VÀO (UI LOCALHOST) ]
      │
      └─➤ Web Interface
            ├─ Nhập kịch bản (Text)
            ├─ Cấu hình Metadata (Title, Description, Tags)
            └─ Nút kích hoạt: [ ▶ BẮT ĐẦU TẠO VIDEO ]

================================================================================

[ GIAI ĐOẠN 3: LÕI XỬ LÝ SONG SONG (PYTHON LOCAL) ]
      │
      ├─➤ 1. Tuyến Hình Ảnh (Visuals)
      │      [ Kho Ảnh Gemini ] ──➤ (IOPaint) ──➤ [ Xóa Logo ] ──➤ Ảnh Sạch
      │
      ├─➤ 2. Tuyến Âm Thanh (Audio)
      │      [ Kịch bản Text ] ──➤ (Kokoro TTS) ─────────────────➤ Audio (.wav)
      │
      └─➤ 3. Tuyến Phụ Đề (Subtitles)
             [ Audio .wav ] ─────➤ (Whisper STT) ────────────────➤ Phụ đề (.srt)

================================================================================

[ GIAI ĐOẠN 4: LẮP RÁP & RENDER VIDEO ]
      │
      └─➤ BỘ LẮP RÁP: [ MOVIEPY + FFMPEG ]
            ├─ Ghép (Audio + Ảnh sạch) theo dòng thời gian
            ├─ Thêm hiệu ứng chuyển động tĩnh (Zoom / Pan / Slide)
            ├─ Burn phụ đề (.srt) trực tiếp vào khung hình
            └─ ➔ Render thành công: output_video.mp4

================================================================================

[ GIAI ĐOẠN 5: TỰ ĐỘNG PHÂN PHỐI ]
      │
      └─➤ [ YOUTUBE DATA API V3 ]
            ├─ Nhận: output_video.mp4 + Metadata (từ Giai đoạn 2)
            ├─ Xử lý: Tự động Upload lên Kênh
            └─ ➔ Kết quả: Trạng thái [ Đã Lên Lịch Công Chiếu ]

================================================================================