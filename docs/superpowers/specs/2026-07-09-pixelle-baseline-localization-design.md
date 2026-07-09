# Pixelle Baseline and Local-Only Migration Design

## Mục tiêu

Chạy thành công Pixelle Video gốc trong `main-video/` để tạo baseline trước khi thay đổi. Sau đó tạo `main-video-local/` làm working copy, loại dần dịch vụ trả phí và thay bằng công nghệ local/free mà không làm mất giao diện Streamlit, HTML templates, Playwright renderer và FFmpeg pipeline của upstream.

## Nguyên tắc an toàn

- `main-video/` là nguồn upstream chỉ đọc.
- Không sửa config, source hoặc dependency lock bên trong `main-video/`.
- Ghi checksum cây source trước và sau baseline.
- Không đọc, copy, in hoặc commit `.env` và `model/AI_gemini/key*`.
- Không gọi RunningHub, OpenAI, DashScope, Kling, Seedream hoặc API trả phí.
- Môi trường Python và config runtime của baseline nằm ngoài `main-video/` hoặc trong đường dẫn đã được ignore.
- Giữ nguyên Apache-2.0 `LICENSE`, `NOTICE` và copyright headers khi tạo working copy.

## Giai đoạn A: Chạy baseline nguyên bản

### Preflight

Kiểm tra:

- Python tương thích với `main-video/pyproject.toml`.
- FFmpeg và ffprobe.
- Playwright/Chromium.
- Fontconfig và font hỗ trợ tiếng Việt.
- Cổng Streamlit dự kiến chưa bị chiếm.
- Dung lượng đĩa trước khi cài dependency.

### Môi trường

Tạo virtualenv riêng cho Pixelle, không dùng `.venv` của Auto Video Creator. Cài package gốc theo lockfile hoặc `pyproject.toml`. Cài Chromium cho Playwright.

Config baseline phải:

- Dùng self-host/local khi upstream hỗ trợ.
- Không chứa API key trả phí.
- Không tự khởi chạy job sinh ảnh/video cloud.
- Chỉ phục vụ kiểm tra UI và renderer với fixture local.

### Smoke tests

1. Khởi động Streamlit và xác nhận HTTP health.
2. Mở trang chính, xác nhận layout và template selector render.
3. Gọi `HTMLFrameGenerator` với template có sẵn, text ngắn và ảnh fixture để tạo PNG.
4. Gọi `VideoService.create_video_from_image` với PNG và WAV fixture để tạo MP4.
5. Dùng ffprobe xác nhận MP4 có video stream, audio stream và đúng kích thước.
6. Dừng server sạch.
7. So sánh checksum `main-video/` trước và sau.

Nếu UI yêu cầu credential trả phí ngay khi khởi động, baseline UI được ghi nhận là blocked ở tầng app; smoke test renderer vẫn tiếp tục ở tầng service vì không cần API trả phí.

## Giai đoạn B: Tạo working copy

Sau khi baseline được ghi nhận:

- Copy source sang `main-video-local/`.
- Loại trừ `.git`, virtualenv, cache, output, config có secret và file tạm.
- Giữ nguyên templates, resources, LICENSE và NOTICE.
- Khởi tạo Git độc lập hoặc baseline commit rõ ràng trước mọi chỉnh sửa.
- Lưu manifest gồm nguồn, thời điểm copy và checksum.

`main-video-local/` là nơi duy nhất được sửa trong quá trình local hóa.

## Giai đoạn C: Local-only migration

Thay từng provider theo thứ tự:

1. Đổi default config từ RunningHub/cloud sang self-host/manual.
2. Ẩn lựa chọn OpenAI, DashScope, Kling, Seedream và RunningHub khỏi Streamlit.
3. Giữ manual script input; thêm Gemini API như tùy chọn miễn phí có quota.
4. Cài ComfyUI và workflow Z-Image-Turbo, trỏ mặc định `http://127.0.0.1:8188`.
5. Thay Edge TTS/ComfyUI TTS bằng Kokoro Vietnamese local.
6. Chạy pipeline end-to-end bằng HTML/Playwright/FFmpeg gốc.

Sau mỗi thay đổi, chạy lại UI smoke test và renderer smoke test để bảo vệ giao diện/template upstream.

## Artifact baseline

Lưu kết quả ngoài source upstream:

```text
artifacts/pixelle-baseline/
├── preflight.json
├── source-checksum-before.txt
├── source-checksum-after.txt
├── streamlit.log
├── rendered-frame.png
├── rendered-video.mp4
└── ffprobe.json
```

Không artifact nào chứa API key, OAuth token hoặc nội dung secret.

## Tiêu chí hoàn thành baseline

- Streamlit khởi động được, hoặc blocker upstream được ghi rõ bằng log.
- Renderer Playwright tạo PNG thật.
- FFmpeg tạo MP4 thật từ fixture local.
- ffprobe xác nhận output hợp lệ.
- Không phát sinh request tới provider trả phí.
- Checksum chứng minh `main-video/` không bị sửa.
- Có đủ dữ liệu để tạo `main-video-local/` và bắt đầu local hóa.
