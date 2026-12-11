import sys
import io
import json

# Đảm bảo Windows Terminal in được các ký tự UTF-8 / Emoji mà không bị lỗi UnicodeEncodeError
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from modules.scraper import fetch_top_news
from modules.ai_editor import generate_content_scripts
from modules.audio_engine import generate_tts_audio, mix_background_music
from modules.video_engine import render_short_video
from db import mark_article_as_processed
from config import MAX_ARTICLES_TO_FETCH, OUTPUT_DIR

"""
TASK 16 - MAIN AUTOMATION ORCHESTRATOR
Luồng xử lý tự động toàn trình:
Scraping RSS -> Lọc Yêu Thích -> Biên tập -> Audio Podcast -> Video Shorts
"""

def run_pipeline():
    from datetime import datetime
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    print("=" * 60)
    print("🚀 BẮT ĐẦU CHẠY BOT TỰ ĐỘNG HÓA TIN TỨC")
    print("   Podcast & Video Shorts Generator")
    import edge_tts
    print(f"   Python: {sys.executable}")
    print(f"   edge-tts: {edge_tts.__version__}")
    print("=" * 60)

    # BƯỚC 1: Crawl 5 tin tức yêu thích từ các nguồn RSS
    articles = fetch_top_news(MAX_ARTICLES_TO_FETCH)
    if not articles:
        print("💡 Không có bài viết mới nào cần xử lý. Kết thúc tiến trình.")
        return

    # In ra danh sách tin đã chọn
    print("\n📋 Danh sách tin tức đã chọn:")
    for i, art in enumerate(articles, 1):
        fav = "★" if art.get("relevance", 0) > 0 else " "
        print(f"   {fav} [{i}] {art['title'][:60]}")
    print()

    # BƯỚC 2: Gọi AI (Gemini) biên tập kịch bản Podcast & Video Shorts
    script_data = generate_content_scripts(articles)
    podcast_text = script_data.get("podcast_script", "")
    slide_scripts = script_data.get("slide_scripts", [])

    # BƯỚC 3: Tạo Audio Podcast (kịch bản chi tiết, tóm tắt nội dung từng bài)
    raw_voice_path = generate_tts_audio(podcast_text, filename=f"podcast_voice_{run_id}.mp3")
    if not raw_voice_path:
        print("⚠️ Dừng: chưa tạo được podcast đầy đủ; các tin chưa được đánh dấu đã xử lý.")
        return
    final_podcast_path = mix_background_music(raw_voice_path, output_filename=f"podcast_final_{run_id}.mp3")

    # BƯỚC 4: Tạo Video Short 9:16 đồng bộ 100% hình và giọng đọc từng tin tức
    final_video_path = render_short_video(
        slide_scripts=slide_scripts,
        articles=articles,
        output_filename=f"short_{run_id}.mp4"
    )
    if not final_video_path:
        print("⚠️ Dừng: chưa tạo được video đầy đủ; các tin chưa được đánh dấu đã xử lý.")
        return

    metadata_path = OUTPUT_DIR / f"ban_tin_{run_id}.json"
    metadata_path.write_text(json.dumps({
        "video_title": script_data.get("video_title", "Bản Tin Tổng Hợp"),
        "hashtags": script_data.get("hashtags", []),
        "articles": [{"title": article["title"], "link": article["link"]} for article in articles],
        "podcast": str(final_podcast_path),
        "video": str(final_video_path),
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # BƯỚC 6: Đánh dấu các bài tin tức đã xử lý xong vào SQLite
    for art in articles:
        mark_article_as_processed(art['link'], art['title'])

    print("\n" + "=" * 60)
    print("🎉 TẤT CẢ CÁC BƯỚC ĐÃ HOÀN THÀNH!")
    print(f"📁 Sản phẩm Podcast:     {final_podcast_path}")
    print(f"📁 Sản phẩm Video Shorts: {final_video_path}")
    print(f"📁 Thông tin bản tin:     {metadata_path}")
    print("=" * 60)

if __name__ == "__main__":
    run_pipeline()
