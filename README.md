<div align="center">

# 🎙️ News Podcast Generator

**Biến những tin tức đáng chú ý thành podcast tiếng Việt và video tin tức dọc.**

Từ RSS đến giọng đọc và hình ảnh — một quy trình chạy trên máy của bạn.

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![FFmpeg](https://img.shields.io/badge/FFmpeg-required-007808?logo=ffmpeg&logoColor=white)
![Format](https://img.shields.io/badge/Output-MP3%20%2B%20MP4-6D5DFB)

[Bắt đầu](#bắt-đầu) · [Cấu hình](#cấu-hình) · [Sản phẩm](#sản-phẩm) · [Khắc phục sự cố](#khắc-phục-sự-cố)

</div>

---

## Một bản tin được tạo như thế nào?

```text
RSS → Chọn tin → Chuẩn bị nội dung → Tạo giọng đọc → Ghép video → Lưu sản phẩm
```

1. **Chọn tin:** đọc các nguồn RSS, ưu tiên từ khóa yêu thích và bỏ qua bài đã xử lý.
2. **Chuẩn bị nội dung:** giữ lại tóm tắt RSS cho lời đọc; Gemini có thể tạo tiêu đề và hashtag cho bản tin.
3. **Tạo podcast:** chuyển kịch bản thành giọng đọc tiếng Việt và trộn nhạc nền nếu có.
4. **Tạo video:** ghép ảnh, nội dung và âm thanh riêng cho từng trang tin trong khung dọc 9:16.
5. **Lưu kết quả:** ghi podcast, video và thông tin nguồn; đánh dấu tin đã xử lý khi quá trình hoàn tất.

> Đây là chương trình Python chạy tại máy, **chưa phải ứng dụng web** và không tự đăng lên mạng xã hội.

## Bắt đầu

### Yêu cầu

- **Windows** và Python **3.11 hoặc 3.12** cài độc lập từ [python.org](https://www.python.org/downloads/).
- **FFmpeg** có trong `PATH`, dùng để xử lý âm thanh và xuất video. Xem [hướng dẫn tải FFmpeg](https://ffmpeg.org/download.html).
- Kết nối Internet để lấy RSS và tạo giọng đọc; khóa Gemini là tùy chọn.

Kiểm tra trước khi cài:

```powershell
py -3.12 --version
ffmpeg -version
```

### Cài đặt và chạy

Trong PowerShell, tại thư mục dự án:

```powershell
py -3.12 -m venv .venv-podcast
.\.venv-podcast\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Mở `.env` để cấu hình nếu cần, sau đó chạy:

```powershell
.\run.bat
```

Nếu đã có `.env`, hãy giữ file hiện tại thay vì chép đè. Nếu dùng Python 3.11, thay `py -3.12` bằng `py -3.11` khi tạo môi trường. Tham khảo [hướng dẫn triển khai](docs/DEPLOYMENT_GUIDE.md) để biết thêm chi tiết.

## Cấu hình

Các biến trong `.env.example`:

| Biến | Mặc định | Mô tả |
| --- | --- | --- |
| `GEMINI_API_KEY` | Để trống | Khóa Gemini tùy chọn. Khi không có khóa hoặc Gemini gặp lỗi, chương trình dùng dữ liệu RSS. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Model dùng để tạo tiêu đề và hashtag. |
| `TTS_BACKEND` | `google` | Dùng Google TTS; chọn `edge` để thử Edge TTS trước, rồi chuyển sang Google nếu Edge lỗi. |
| `TTS_SPEED` | `1.15` | Tốc độ giọng đọc. `1.0` là tốc độ gốc; khoảng cho phép là `0.75`–`1.5`. |

Tạo khóa tại [Google AI Studio](https://aistudio.google.com/api-keys) nếu muốn dùng Gemini. **Không chia sẻ hoặc commit file `.env`**; file này đã được `.gitignore` loại trừ.

Để thay đổi nguồn tin, từ khóa hoặc số bài tối đa, chỉnh `RSS_FEEDS`, `FAVORITE_KEYWORDS` và `MAX_ARTICLES_TO_FETCH` trong [config.py](config.py).

### Nhạc nền tùy chọn

Đặt file `.mp3` vào `assets/background_music/`. Nếu không có nhạc, chương trình giữ nguyên giọng đọc. Thư mục cần thiết được tạo tự động khi chạy.

## Sản phẩm

Mỗi lần chạy thành công tạo tên file theo thời gian để giữ lại các bản trước:

```text
output/
├── podcast/                 # Podcast MP3
├── shorts/                  # Video MP4 dọc 1080 × 1920
├── temp/                    # Ảnh và âm thanh trung gian
└── ban_tin_<thời gian>.json # Tiêu đề, hashtag, nguồn và đường dẫn sản phẩm
```

Lịch sử bài đã xử lý nằm tại `data/news_history.db`. Nếu không còn tin mới, chương trình dừng thay vì tự dùng lại tin cũ. File đầu ra và cơ sở dữ liệu được bỏ qua bởi Git.

## Cấu trúc dự án

```text
├── main.py                 # Điều phối các bước
├── config.py               # Nguồn RSS, từ khóa và đường dẫn
├── db.py                   # Lịch sử tin đã xử lý
├── modules/
│   ├── scraper.py          # Đọc và lọc RSS
│   ├── ai_editor.py        # Chuẩn bị kịch bản và dữ liệu Gemini
│   ├── audio_engine.py     # Tạo giọng đọc, chỉnh tốc độ, trộn nhạc
│   └── video_engine.py     # Tạo trang tin và xuất video
├── tests/                  # Kiểm thử nội dung và âm thanh
├── docs/                   # Hướng dẫn và ghi chú kỹ thuật
├── .env.example            # Mẫu cấu hình không chứa khóa
└── run.bat                 # Lệnh chạy trên Windows
```

## Kiểm thử

```powershell
.\.venv-podcast\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
```

Các kiểm thử dùng dữ liệu giả lập cho dịch vụ TTS; chúng không thay thế việc nghe podcast và xem video được tạo thực tế.

## Khắc phục sự cố

| Hiện tượng | Cách xử lý |
| --- | --- |
| Không tìm thấy Python hoặc thư viện | Tạo lại `.venv-podcast` bằng Python cài độc lập, rồi cài `requirements.txt` trong đúng môi trường đó. |
| Gemini báo lỗi khóa hoặc model | Kiểm tra `GEMINI_API_KEY`, quyền truy cập và `GEMINI_MODEL` trong `.env`. Lời đọc vẫn dùng tóm tắt RSS. |
| Không tạo được giọng đọc | Kiểm tra kết nối Internet; thử lại hoặc chọn `TTS_BACKEND=edge`. Dịch vụ TTS có thể tạm thời không phản hồi. |
| Lỗi chỉnh tốc độ hoặc xuất video | Kiểm tra `ffmpeg -version`, bảo đảm FFmpeg nằm trong `PATH`. |
| Không có tin mới | Kiểm tra nguồn RSS và từ khóa trong `config.py`; những bài đã xử lý được lưu trong lịch sử. |

Các nguồn RSS, hình ảnh và dịch vụ bên ngoài có thể thay đổi hoặc không khả dụng. Hãy kiểm tra nội dung, quyền sử dụng và kết quả âm thanh, hình ảnh trước khi chia sẻ sản phẩm.
