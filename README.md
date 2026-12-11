# Podcast và video tin tức

Cài Python 3.11 hoặc 3.12 từ python.org và FFmpeg, sau đó trong PowerShell:

```powershell
py -3.12 -m venv .venv-podcast
.\.venv-podcast\Scripts\python.exe -m pip install -r requirements.txt
.\run.bat
```

Sao chép `.env.example` thành `.env` và điền khóa Gemini hợp lệ nếu muốn dùng Gemini. Không đưa `.env` lên GitHub. Nếu không có khóa, chương trình dùng tóm tắt RSS. Sản phẩm nằm trong `output/`; TTS cần kết nối mạng.

Lời đọc giữ nguyên tóm tắt RSS; tiêu đề và thẻ do Gemini tạo được lưu trong file `output/ban_tin_<thời gian>.json` sau khi tạo thành công video và podcast.

Mặc định giọng đọc nhanh hơn 15% (`TTS_SPEED=1.15`). Thêm `TTS_SPEED=1.0` vào `.env` để trở về tốc độ gốc hoặc chọn giá trị từ `0.75` đến `1.5`. Cần FFmpeg để điều chỉnh tốc độ.

