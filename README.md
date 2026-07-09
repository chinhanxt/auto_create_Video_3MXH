# Auto Video Creator

Ứng dụng Gradio chạy local để tạo video tiếng Việt từ kịch bản:

`Ảnh Gemini/local → Kokoro Vietnamese → faster-whisper → MoviePy/FFmpeg → MP4 → YouTube (tùy chọn)`

## Yêu cầu

- Python 3.10 trở lên.
- FFmpeg và ffprobe.
- GPU là tùy chọn; mặc định Whisper chạy CPU.

Ubuntu:

```bash
sudo apt-get install ffmpeg libsndfile1
```

## Cài đặt

```bash
make setup
cp .env.example .env
make preflight
```

Thêm ảnh `.png`, `.jpg` hoặc `.webp` vào `assets/images/`. Đây là nguồn fallback khi Gemini không được cấu hình hoặc hết quota.

`make setup` cài Torch CPU để tránh tự tải nhiều GB thư viện CUDA. Nếu máy có GPU NVIDIA, hãy cài lại PyTorch theo phiên bản CUDA của máy rồi đặt `WHISPER_DEVICE=cuda`.

## Cấu hình

Mở `.env` và đặt:

```dotenv
GEMINI_API_KEY=your_api_key
GEMINI_IMAGE_MODEL=gemini-2.5-flash-image
WHISPER_MODEL=small
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
```

Không commit `.env` hoặc các file `model/AI_gemini/key*`. Nếu key đang nằm trong file cũ, hãy tự sao chép giá trị vào `.env`; ứng dụng và lệnh preflight không hiển thị key.

## Chạy

```bash
make run
```

Mở `http://127.0.0.1:7860`, nhập kịch bản, metadata, chọn giọng, tỷ lệ 16:9 hoặc 9:16 rồi bấm **Tạo video**.

Artifact được lưu tại:

```text
outputs/<job-id>/
├── request.json
├── metadata.json
├── manifest.json
├── images/
├── voiceover.wav
├── subtitles.srt
├── video.mp4
└── pipeline.log  # chỉ xuất hiện khi lỗi
```

## YouTube

Tạo OAuth Desktop App trong Google Cloud, bật YouTube Data API v3, tải client secret về ngoài Git rồi cấu hình:

```dotenv
YOUTUBE_CLIENT_SECRETS=/absolute/path/client_secret.json
YOUTUBE_TOKEN_PATH=.secrets/youtube_token.json
```

Upload mặc định tắt. Video phải render xong và người dùng phải đánh dấu xác nhận trong UI. Video đặt lịch phải để `private`, thời gian dùng ISO-8601 UTC, ví dụ `2030-01-01T08:00:00Z`.

## Kiểm thử

```bash
make test
```

Test tự động không gọi Gemini, không upload YouTube, không tải Kokoro/Whisper model và không cần GPU.
