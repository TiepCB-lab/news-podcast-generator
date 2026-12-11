import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Thư mục gốc của dự án
BASE_DIR = Path(__file__).resolve().parent

# ╔═══════════════════════════════════════════════════════════════╗
# ║  CONFIG 1: DANH SÁCH RSS FEEDS & CHỦ ĐỀ YÊU THÍCH          ║
# ╚═══════════════════════════════════════════════════════════════╝

# Danh sách RSS feeds nguồn tin: Thể thao (Bóng đá), Công nghệ, Phim ảnh (Marvel/Điện ảnh)
RSS_FEEDS = [
    # ⚽ 1. Thể thao & Bóng đá (Ngoại hạng Anh, C1, Đội tuyển)
    "https://vnexpress.net/rss/the-thao.rss",           # Thể thao VnExpress
    "https://thanhnien.vn/rss/the-thao.rss",            # Thể thao Thanh Niên

    # 🎬 2. Phim ảnh & Điện ảnh (Đặc biệt Marvel, MCU, Hollywood, Bom tấn)
    "https://kenh14.vn/cine.rss",                       # Kênh 14 Cine (chuyên Marvel, MCU, phim rạp)
    "https://vnexpress.net/rss/giai-tri.rss",           # Giải trí & Điện ảnh VnExpress

    # 💻 3. Công nghệ & Khoa học
    "https://vnexpress.net/rss/so-hoa.rss",             # Công nghệ / Số hóa VnExpress
    "https://vnexpress.net/rss/khoa-hoc.rss",           # Khoa học VnExpress
]

# ═══════════════════════════════════════════════════════════════
# ★★★ CÀI ĐẶT CHỦ ĐỀ YÊU THÍCH (FAVORITE TOPICS) ★★★
# ═══════════════════════════════════════════════════════════════
# Bot sẽ ưu tiên bài viết có chứa các từ khóa này trong tiêu đề / tóm tắt:
FAVORITE_KEYWORDS = [
    # Thể thao & Bóng đá
    "bóng đá",
    "thể thao",
    "Ronaldo",
    "Messi",
    "Ngoại hạng Anh",

    # Phim ảnh & Marvel
    "Marvel",
    "MCU",
    "Avengers",
    "phim",
    "điện ảnh",
    "Hollywood",

    # Công nghệ & Game
    "AI",
    "công nghệ",
    "game",
    "smartphone",
    "lập trình",
]

# Số lượng bài viết cần lấy tối đa mỗi lần chạy
MAX_ARTICLES_TO_FETCH = 5

# ╔═══════════════════════════════════════════════════════════════╗
# ║  CONFIG 2: AI & PROMPT SETTINGS                              ║
# ╚═══════════════════════════════════════════════════════════════╝
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# ╔═══════════════════════════════════════════════════════════════╗
# ║  CONFIG 3: AUDIO & VIDEO SETTINGS                            ║
# ╚═══════════════════════════════════════════════════════════════╝
# Giọng đọc edge-tts (vi-VN-HoaiMyNeural hoặc vi-VN-NamMinhNeural)
TTS_VOICE = "vi-VN-HoaiMyNeural"

# Thư mục lưu trữ tài nguyên và sản phẩm đầu ra
ASSETS_DIR = BASE_DIR / "assets"
BG_VIDEO_DIR = ASSETS_DIR / "background_videos"
BG_MUSIC_DIR = ASSETS_DIR / "background_music"

OUTPUT_DIR = BASE_DIR / "output"
AUDIO_OUTPUT_DIR = OUTPUT_DIR / "podcast"      # Podcast hoàn chỉnh
VIDEO_OUTPUT_DIR = OUTPUT_DIR / "shorts"       # Video Shorts hoàn chỉnh

# Thư mục chứa các file tạm trung gian (ảnh cào, slide png, audio từng câu)
TEMP_DIR = OUTPUT_DIR / "temp"
TEMP_ARTICLES_DIR = TEMP_DIR / "articles"       # Ảnh gốc tải từ bài báo
TEMP_SLIDES_DIR = TEMP_DIR / "slides"           # Ảnh slide render ra
TEMP_AUDIO_DIR = TEMP_DIR / "audio_segments"    # Audio từng slide để đồng bộ chuẩn

IMAGES_OUTPUT_DIR = TEMP_SLIDES_DIR             # Alias tương thích

# Tự động tạo thư mục nếu chưa tồn tại
ALL_DIRS = [
    ASSETS_DIR, BG_VIDEO_DIR, BG_MUSIC_DIR, 
    OUTPUT_DIR, AUDIO_OUTPUT_DIR, VIDEO_OUTPUT_DIR, 
    TEMP_DIR, TEMP_ARTICLES_DIR, TEMP_SLIDES_DIR, TEMP_AUDIO_DIR
]
for path in ALL_DIRS:
    path.mkdir(parents=True, exist_ok=True)

# ╔═══════════════════════════════════════════════════════════════╗
# ║  CONFIG 4: DATABASE & PUBLISHING                             ║
# ╚═══════════════════════════════════════════════════════════════╝
DB_FILE = BASE_DIR / "data" / "news_history.db"
DB_FILE.parent.mkdir(parents=True, exist_ok=True)

