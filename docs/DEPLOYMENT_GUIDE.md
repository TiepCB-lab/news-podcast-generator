# Hướng dẫn chạy dự án

Cài Python 3.11 hoặc 3.12 độc lập từ python.org và FFmpeg. Mở PowerShell trong thư mục dự án:

```powershell
py -3.12 -m venv .venv-podcast
.\.venv-podcast\Scripts\python.exe -m pip install -r requirements.txt
.\run.bat
```

Nếu môi trường cũ bị lỗi, đổi tên môi trường cũ rồi tạo mới. Kiểm tra `py -3.12 --version` và `ffmpeg -version`. Không dùng Python nội bộ của Codex làm Python gốc vì đường dẫn có thể thay đổi khi Codex cập nhật.

Chép `.env.example` thành `.env` và đặt `GEMINI_API_KEY` nếu muốn dùng Gemini. Có thể đổi `GEMINI_MODEL` khi cần; mặc định là `gemini-3.5-flash-lite`. Lỗi Gemini khiến chương trình dùng dữ liệu RSS. Lời đọc giữ tóm tắt RSS; Gemini chỉ tạo tiêu đề và thẻ.

Mặc định giọng đọc dùng Google TTS. Có thể chọn Edge TTS bằng cách thêm `TTS_BACKEND=edge` vào `.env`; nếu Edge không trả âm thanh, chương trình thử Google. Cả hai cần kết nối mạng.

Tốc độ đọc mặc định là `TTS_SPEED=1.15`. Đặt giá trị từ `0.75` đến `1.5` trong `.env` để điều chỉnh; `1.0` là tốc độ gốc. FFmpeg phải có trong PATH.

Podcast và video được lưu tại `output/podcast` và `output/shorts`. Luồng chính không đăng tự động. Tùy chỉnh nguồn RSS và từ khóa trong `config.py`. Khi không còn tin mới, chương trình dừng; lịch sử nằm tại `data/news_history.db`.

Sau khi video và podcast hoàn tất, `output/ban_tin_<thời gian>.json` lưu tiêu đề, thẻ, nguồn và đường dẫn sản phẩm.

Trước khi đưa lên GitHub, kiểm tra danh sách file được thêm. Không đưa `.env`, môi trường ảo, lịch sử hay file đầu ra lên kho mã nguồn.

