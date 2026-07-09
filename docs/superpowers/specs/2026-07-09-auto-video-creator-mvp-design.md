# Auto Video Creator MVP Design

## 1. Mục tiêu

Xây dựng ứng dụng Gradio chạy local để tạo một video mỗi lần từ kịch bản tiếng Việt. Ứng dụng sử dụng Kokoro Vietnamese hiện có để tạo giọng đọc, Gemini API hoặc kho ảnh local để cung cấp hình ảnh, faster-whisper để tạo phụ đề, MoviePy và FFmpeg để render MP4, đồng thời cho phép người dùng chủ động upload hoặc đặt lịch video qua YouTube Data API v3.

MVP hỗ trợ hai định dạng:

- YouTube ngang 16:9, mặc định 1920x1080.
- YouTube Shorts dọc 9:16, mặc định 1080x1920.

## 2. Phạm vi

### Trong MVP

- Form Gradio xử lý một video mỗi lần.
- Nhập kịch bản, mô tả hình ảnh, tiêu đề, mô tả YouTube và tags.
- Chọn giọng Kokoro, tốc độ đọc và định dạng video.
- Sinh ảnh qua Gemini API.
- Tự động fallback sang kho ảnh local khi Gemini không được cấu hình hoặc gọi thất bại.
- Tạo voiceover WAV bằng Kokoro Vietnamese.
- Tạo phụ đề SRT bằng faster-whisper.
- Render video bằng MoviePy và FFmpeg với chuyển động Ken Burns nhẹ.
- Burn phụ đề vào video.
- Xem trước và tải các artifact từ Gradio.
- Upload YouTube chỉ khi người dùng bật và xác nhận.
- Hỗ trợ privacy status và thời gian publish hợp lệ.
- Lưu artifact và log riêng cho từng job.
- Script setup và runner local.

### Ngoài MVP

- Batch CSV và xử lý nhiều video.
- Queue nhiều job hoặc render song song.
- Tự động đăng video mà không có xác nhận.
- Tự động hóa Gemini qua trình duyệt.
- Huấn luyện hoặc fine-tune Kokoro.
- Trình biên tập timeline thủ công.
- Xóa watermark hoặc logo khỏi nội dung không thuộc quyền sử dụng của người dùng.

## 3. Kiến trúc

Ứng dụng dùng pipeline module hóa trong Python:

```text
Gradio UI
   |
   v
Job Orchestrator
   |-- Image Provider
   |     |-- Gemini Image API
   |     `-- Local Image Fallback
   |-- Kokoro Vietnamese -> voiceover.wav
   |-- faster-whisper -> subtitles.srt
   |-- MoviePy + FFmpeg -> video.mp4
   `-- YouTube Data API v3 -> upload/schedule (optional)
```

Mỗi adapter có giao diện rõ ràng, không buộc pipeline phụ thuộc trực tiếp vào SDK của nhà cung cấp. Cấu trúc này cho phép test bằng fake adapter, thay model hoặc SDK mà không sửa orchestrator.

## 4. Component

### 4.1 Configuration

Configuration đọc từ biến môi trường và file `.env` nằm ở root. Không ghi khóa API, OAuth token hoặc nội dung credential vào log.

Các nhóm cấu hình:

- Đường dẫn Kokoro package/model.
- Gemini API key và tên model ảnh.
- Whisper model, device và compute type.
- FFmpeg executable nếu không nằm trong `PATH`.
- YouTube client secret và token cache.
- Thư mục assets và outputs.

Các file `model/AI_gemini/key*` cũ được coi là secret local, phải được ignore và không được ứng dụng in ra. MVP có thể hỗ trợ đường dẫn key legacy qua cấu hình rõ ràng, nhưng nguồn chuẩn là `.env`.

### 4.2 Image Provider

Input:

- Prompt hoặc mô tả cảnh.
- Số lượng ảnh cần thiết.
- Tỷ lệ khung hình đích.

Output:

- Danh sách đường dẫn ảnh local đã được chuẩn hóa.
- Thông tin nguồn ảnh để ghi vào manifest.

Luồng:

1. Nếu Gemini được cấu hình, thử tạo ảnh bằng SDK chính thức.
2. Kiểm tra kết quả có phải ảnh hợp lệ.
3. Nếu Gemini không khả dụng, hết quota hoặc lỗi, chọn ảnh từ kho local.
4. Nếu cả hai nguồn không có ảnh, dừng trước bước TTS/render với lỗi dễ hiểu.

IOPaint không nằm trên critical path. Nếu được thêm vào sau, nó chỉ xử lý asset người dùng sở hữu hoặc có quyền chỉnh sửa.

### 4.3 Kokoro TTS Adapter

Adapter tái sử dụng package `model/Kokoro` hiện có.

Input:

- Kịch bản tiếng Việt.
- Voice name.
- Speed.

Output:

- WAV mono 24 kHz.
- Phoneme/debug metadata khi có.

Kokoro tự fallback CPU nếu CUDA không khả dụng theo hành vi hiện có. Pipeline không tham gia quy trình training.

### 4.4 Subtitle Adapter

faster-whisper nhận `voiceover.wav`, transcribe tiếng Việt và xuất `subtitles.srt`.

Yêu cầu:

- Giữ timestamp theo segment.
- Chuẩn hóa chỉ số SRT bắt đầu từ 1.
- Không tạo segment rỗng.
- Cho phép cấu hình model, device và compute type.

Nếu subtitle thất bại, job dừng trước render video cuối nhưng vẫn giữ voiceover và ảnh để người dùng thử lại.

### 4.5 Renderer

Renderer dùng MoviePy và FFmpeg:

- Đọc danh sách ảnh, audio và SRT.
- Chia thời lượng audio cho các ảnh.
- Scale và crop ảnh để phủ kín canvas.
- Render 1920x1080 hoặc 1080x1920.
- Thêm zoom/pan nhẹ, tránh chuyển động giật.
- Ghép voiceover.
- Burn subtitle với safe margins phù hợp từng tỷ lệ.
- Xuất H.264 MP4 với audio AAC.

Renderer không thay đổi file nguồn. Các file trung gian nằm trong thư mục job.

### 4.6 YouTube Adapter

Upload mặc định tắt. Khi bật, người dùng phải xác nhận trong UI sau khi video render thành công.

Adapter hỗ trợ:

- OAuth installed-app flow qua trình duyệt.
- Token cache local nằm ngoài Git.
- Title, description, tags.
- Privacy: private, unlisted hoặc public.
- Publish time khi API và privacy status cho phép.
- Resumable upload.

Lỗi upload không làm job render thất bại và không xóa video local.

### 4.7 Pipeline Orchestrator

Orchestrator điều phối tuần tự:

1. Validate request.
2. Tạo `job_id` và thư mục job.
3. Ghi request đã loại bỏ secret.
4. Chuẩn bị ảnh.
5. Sinh voiceover.
6. Sinh SRT.
7. Render MP4.
8. Trả artifact cho Gradio.
9. Upload YouTube nếu người dùng đã bật và xác nhận.

Orchestrator phát progress event để UI hiển thị trạng thái từng bước. Mỗi lỗi có stage, thông báo cho người dùng và nguyên nhân kỹ thuật trong log.

### 4.8 Gradio UI

Form gồm:

- Kịch bản.
- Prompt/mô tả hình ảnh.
- Title, description và tags.
- Voice và speech speed.
- 16:9 hoặc 9:16.
- Nguồn ảnh: auto, Gemini hoặc local.
- Whisper model preset.
- Tùy chọn YouTube, privacy và publish time.
- Nút tạo video.
- Khu vực tiến độ, log rút gọn, audio preview, video preview và file SRT.

Upload YouTube là thao tác riêng sau khi video render để tránh đăng nhầm.

## 5. Dữ liệu và artifact

Mỗi lần chạy tạo:

```text
outputs/<job-id>/
|-- request.json
|-- manifest.json
|-- images/
|-- voiceover.wav
|-- subtitles.srt
|-- video.mp4
|-- metadata.json
`-- pipeline.log
```

`manifest.json` ghi stage đã hoàn thành, nguồn ảnh và đường dẫn artifact. Nó không chứa API key, OAuth credential hoặc token.

## 6. Xử lý lỗi

- Cấu hình thiếu: báo rõ biến hoặc file cần thiết; chỉ chặn component liên quan.
- Gemini lỗi: tự fallback local trong chế độ `auto`.
- Kho ảnh local rỗng: dừng ở image stage.
- Kokoro/model download lỗi: giữ ảnh và request, hiển thị hướng dẫn retry.
- Whisper lỗi: giữ voiceover và ảnh.
- FFmpeg không tồn tại: setup check báo trước khi render.
- Render lỗi: giữ mọi file trung gian và log lệnh/exception đã loại bỏ secret.
- YouTube OAuth/upload lỗi: video vẫn được coi là render thành công; upload mang trạng thái thất bại độc lập.

## 7. Bảo mật

- `.env`, `model/AI_gemini/key*`, OAuth client secrets và token cache phải nằm trong `.gitignore`.
- Không đọc hoặc in key trong diagnostic thông thường.
- Không đưa secret vào request/manifest/log.
- UI chỉ hiển thị trạng thái “đã cấu hình/chưa cấu hình”.
- YouTube upload cần thao tác xác nhận riêng.

## 8. Kiểm thử

### Unit tests

- Configuration và secret redaction.
- Request validation.
- Gemini-to-local fallback.
- SRT serialization.
- Timeline allocation.
- Scale/crop và output profile.
- YouTube metadata và scheduling validation.
- Pipeline state khi từng adapter lỗi.

### Integration tests

- Render MP4 thật từ ảnh và audio fixture ngắn bằng FFmpeg.
- Kiểm tra output có video stream, audio stream và đúng kích thước.
- Smoke test Gradio build mà không tải model lớn.

Test tự động không gọi Gemini, không tiêu YouTube quota và không yêu cầu GPU. Kokoro, Gemini và YouTube được test qua adapter/fake; một smoke test thủ công xác minh model/API thật.

## 9. Setup và vận hành

MVP cung cấp:

- Python project dependencies ở root.
- `.env.example`.
- Script kiểm tra Python và FFmpeg.
- Script tạo virtual environment, cài package Kokoro local và dependencies.
- Một lệnh khởi động Gradio.

Node runner chỉ được thêm nếu nó thực sự làm trải nghiệm một lệnh tốt hơn sau khi Python pipeline chạy ổn định. MVP không phụ thuộc Node để thực thi lõi.

## 10. Tiêu chí hoàn thành

MVP được coi là đạt khi:

1. Người dùng có thể nhập một kịch bản trên Gradio.
2. Pipeline dùng Gemini hoặc fallback ảnh local.
3. Kokoro sinh voiceover tiếng Việt.
4. faster-whisper sinh SRT.
5. FFmpeg render được MP4 16:9 và 9:16 có audio và phụ đề.
6. Artifact được giữ trong thư mục job và hiển thị trên UI.
7. YouTube upload mặc định tắt; khi cấu hình OAuth, người dùng có thể chủ động upload.
8. Secret không xuất hiện trong source control, manifest hoặc log.
9. Unit và integration tests không phụ thuộc API trả phí hoặc GPU.
