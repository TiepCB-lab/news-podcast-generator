# TÀI LIỆU LÝ THUYẾT NỀN TẢNG (THEORY CONCEPTS)

Tài liệu này tổng hợp toàn bộ lý thuyết và khái niệm cốt lõi được áp dụng trong dự án tự động hóa **Task 16**. Giúp bạn tra cứu và ôn tập kiến thức IT rộng mở sau này.

---

## 1. Cơ Chế RSS Feed & XML Parsing (`feedparser`)

### RSS (Really Simple Syndication) là gì?
- RSS là một chuẩn định dạng dữ liệu XML dùng để chia sẻ nội dung web được cập nhật thường xuyên (như tin tức, bài viết blog, audio podcast).
- **Cấu trúc RSS 2.0 cơ bản**:
  ```xml
  <rss version="2.0">
    <channel>
      <title>VNExpress Công Nghệ</title>
      <link>https://vnexpress.net/so-hoa</link>
      <item>
        <title>Tiêu đề bài báo</title>
        <link>https://vnexpress.net/bai-bao-123.html</link>
        <description>Tóm tắt ngắn...</description>
        <pubDate>Sun, 04 Oct 2026 12:00:00 GMT</pubDate>
      </item>
    </channel>
  </rss>
  ```

### Thư viện `feedparser` trong Python
- `feedparser` tự động bóc tách các chuẩn RSS 0.9x, 1.0, 2.0, Atom 0.3, 1.0.
- Nó xử lý lỗi XML bị hỏng (malformed XML) và chuyển đổi ngày tháng về chuẩn `time.struct_time` hoặc chuỗi chuẩn hóa.

---

## 2. AI Pipeline & Structured Output Prompting (Gemini API)

### Lập trình AI Pipeline (LLM Integration)
- Thay vì yêu cầu AI trả về văn bản tự do (free text), trong lập trình tự động hóa ta buộc AI phải trả về **JSON cố định (Structured Output)**.
- **Kỹ thuật System Instruction & Few-Shot Prompting**:
  - Quy định rõ ràng vai trò cho AI: *"Bạn là một biên tập viên tin tức chuyên nghiệp..."*
  - Yêu cầu cấu trúc JSON đầu ra gồm các trường cụ thể: `podcast_script`, `video_title`, `video_captions`, `hashtags`.

---

## 3. Xử Lý Âm Thanh & Text-To-Speech (TTS)

### Thư viện `edge-tts`
- Sử dụng hạ tầng dịch vụ Microsoft Azure Speech Services tích hợp sẵn trong trình duyệt Edge.
- **Ưu điểm**: Hoàn toàn miễn phí, không cần API Key, hỗ trợ các giọng đọc Tiếng Việt tự nhiên đỉnh cao:
  - `vi-VN-HoaiMyNeural` (Nữ - Truyền cảm)
  - `vi-VN-NamMinhNeural` (Nam - Trầm ấm, chuẩn tin tức)

### Thư viện `pydub` (Audio Processing)
- Giúp cắt nối file âm thanh, điều chỉnh âm lượng (gain/volume), fade-in / fade-out, và trộn nhạc nền (`overlay`).
- Sử dụng backend **FFmpeg** để mã hóa và xuất ra file `.mp3` hoặc `.wav`.

---

## 4. Xử Lý Video Đa Phương Tiện (MoviePy & FFmpeg)

### Các thông số Video chuẩn 9:16 (Shorts / Reels / TikTok)
- **Tỉ lệ khung hình (Aspect Ratio)**: `9:16` (Vertical Video).
- **Độ phân giải chuẩn**: `1080 x 1920` px (Full HD) hoặc `720 x 1280` px (HD).
- **Framerate (FPS)**: 30 FPS hoặc 60 FPS.
- **Audio Sample Rate**: 44.1kHz hoặc 48kHz.

### Luồng xử lý tạo Video Shorts tự động
```
[Video Nền (Loop)] + [File Audio Podcast] + [Thẻ Chữ Subtitle SRT/TextOverlay] 
                 └───────────────────► FFmpeg Engine 
                                            │
                                            ▼
                                  Output Short Video .mp4
```

---

## 5. Tự Động Đăng Mạng Xã Hội (Publishing & OAuth2)

Phần này chỉ là kiến thức tham khảo; luồng hiện tại không thực hiện đăng Telegram hoặc YouTube.

### 1. Telegram Bot API
- Là chuẩn giao tiếp dễ nhất: Sử dụng `HTTP POST` request gửi file binary (`sendAudio`, `sendVideo`) kèm theo `bot_token` và `chat_id`.

### 2. YouTube Data API v3 (OAuth2 Flow)
- Quy trình đăng Video yêu cầu quyền hạn cao (OAuth2 Scopes): `https://www.googleapis.com/auth/youtube.upload`.
- **Luồng OAuth2**:
  1. `client_secrets.json` chứa `client_id` và `client_secret`.
  2. Người dùng đăng nhập cấp quyền 1 lần duy nhất để sinh ra `token.json` (chứa `refresh_token`).
  3. Script tự động dùng `refresh_token` lấy `access_token` mới mỗi khi upload video ngầm.
