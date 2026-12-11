import sys
import io

# Đảm bảo UTF-8 encoding trên Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import json
import re
import os
from typing import List, Dict, Any
from google import genai
from config import GEMINI_API_KEY, GEMINI_MODEL

"""
MODULE 2: AI CONTENT EDITOR (Gemini API Integration + Fallback Engine)
Nhiệm vụ: Biên tập 5 bài tin tức đa lĩnh vực (Thể thao, Phim ảnh, Công nghệ)
thành kịch bản Podcast chi tiết và các đoạn Audio khớp chuẩn từng slide cho Video Shorts.
"""

def detect_category(title: str, summary: str) -> str:
    """
    Tự động nhận diện danh mục chính xác cho bài viết:
    THỂ THAO | ĐIỆN ẢNH | CÔNG NGHỆ | TIN TỔNG HỢP
    """
    text = (title + " " + summary).lower()
    
    # 1. Thể thao / Bóng đá
    sport_keywords = [
        "bóng đá", "thể thao", "ronaldo", "messi", "ngoại hạng", "c1", "champions league", 
        "clb", "hlv", "cầu thủ", "sea games", "v-league", "mua clb", "vô địch", "trận đấu",
        "bàn thắng", "tiền đạo", "tiền vệ", "man city", "real madrid", "arsenal", "liverpool"
    ]
    if any(k in text for k in sport_keywords):
        return "THỂ THAO"
        
    # 2. Điện ảnh / Phim ảnh / Marvel
    movie_keywords = [
        "marvel", "mcu", "phim", "điện ảnh", "hollywood", "avengers", "diễn viên", 
        "chiếu rạp", "bom tấn", "đạo diễn", "màn ảnh", "cấm chiếu", "phim bộ", "series", "cine"
    ]
    if any(k in text for k in movie_keywords):
        return "ĐIỆN ẢNH"
        
    # 3. Công nghệ / AI / Khoa học
    tech_keywords = [
        "ai", "công nghệ", "robot", "smartphone", "lập trình", "phần mềm", "chip", 
        "bán dẫn", "máy tính", "apple", "google", "samsung", "nvidia", "hacker", "an ninh mạng"
    ]
    if any(k in text for k in tech_keywords):
        return "CÔNG NGHỆ"
        
    return "TIN TỨC"


def clean_text_for_speech(raw_text: str) -> str:
    """Loại bỏ ký tự lạ, dấu chấm lửng thừa để giọng đọc tự nhiên, không bị lỗi WebSocket."""
    if not raw_text:
        return ""
    # Xóa dấu nháy đơn, nháy kép gây nhiễu
    t = raw_text.replace('"', '').replace("'", "").replace("`", "")
    # Biến nhiều dấu chấm liên tiếp (....) thành 1 dấu chấm duy nhất
    t = re.sub(r'\.{2,}', '.', t)
    # Xóa khoảng trắng thừa
    t = re.sub(r'\s+', ' ', t).strip()
    return t


def build_detailed_fallback_script(articles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Tạo kịch bản chuẩn, ĐỌC TÓM TẮT CHI TIẾT NỘI DUNG TỪNG BÀI BÁO (không chỉ đọc tiêu đề).
    Hỗ trợ sinh audio riêng biệt cho từng slide để video đồng bộ 100% giữa hình và tiếng.
    """
    # Lời mở đầu Podcast Tổng Hợp
    podcast_intro = (
        "Xin chào quý vị khán thính giả! "
        "Chào mừng các bạn đến với bản tin tổng hợp hôm nay. "
        f"Trong chương trình hôm nay, chúng tôi sẽ cập nhật {len(articles)} tin tức đáng chú ý nhất "
        "thuộc các lĩnh vực thể thao, điện ảnh và công nghệ. Hãy cùng bắt đầu ngay nhé!\n\n"
    )

    podcast_body = ""
    slide_scripts = []
    captions = []

    for idx, art in enumerate(articles, 1):
        raw_title = art.get("title", f"Tin tức số {idx}")
        raw_summary = art.get("summary", "")
        
        # Gán category tự động cho bài viết
        art["category"] = detect_category(raw_title, raw_summary)

        title = clean_text_for_speech(raw_title)
        
        condensed_summary = clean_text_for_speech(raw_summary) or "Nội dung chi tiết đang tiếp tục được cập nhật."

        # Xây dựng nội dung Podcast cho từng tin
        podcast_body += f"Tiếp theo là tin thứ {idx}.\n"
        podcast_body += f"{title}.\n"
        podcast_body += f"{condensed_summary}\n\n"

        # Nội dung audio đọc riêng cho từng slide trong Short
        slide_speech = f"Tin {idx}: {title}. {condensed_summary}"
        slide_scripts.append(slide_speech)

        captions.append(f"{art['category']}: {title}")

    # Lời kết Podcast
    podcast_outro = (
        f"Và đó là toàn bộ {len(articles)} tin tức nổi bật trong bản tin tổng hợp hôm nay. "
        "Cảm ơn quý vị đã dành thời gian theo dõi. "
        "Đừng quên nhấn đăng ký kênh để đón xem những bản tin mới nhất mỗi ngày. "
        "Xin chào và hẹn gặp lại!"
    )
    
    full_podcast_script = podcast_intro + podcast_body + podcast_outro
    
    first_title = articles[0]['title'] if articles else "Bản Tin Tổng Hợp Hôm Nay"
    video_title = f"HOT: {first_title[:45]}..." if len(first_title) > 45 else f"HOT: {first_title}"

    return {
        "podcast_script": full_podcast_script,
        "video_title": video_title,
        "slide_scripts": slide_scripts,      # Danh sách kịch bản riêng cho từng slide (ĐỒNG BỘ 100%)
        "captions": captions,
        "hashtags": ["#Shorts", "#TinTuc", "#TheThao", "#DienAnh", "#CongNghe"]
    }


def generate_content_scripts(articles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Gửi danh sách bài tin tức sang Gemini API hoặc tự động sinh kịch bản chuẩn.
    Bảo đảm các bài viết được phân loại đúng danh mục và có kịch bản riêng cho từng slide.
    """
    if not articles:
        print("⚠️ Không có bài viết nào để biên tập.")
        return {}

    # Gán category cho tất cả các bài viết
    for art in articles:
        if not art.get("category"):
            art["category"] = detect_category(art.get("title", ""), art.get("summary", ""))

    # Nếu không có API Key, dùng ngay fallback giàu nội dung
    if not GEMINI_API_KEY:
        print("ℹ️ Tự động biên tập kịch bản phân loại chi tiết (Bóng đá, Điện ảnh, Công nghệ)...")
        return build_detailed_fallback_script(articles)

    articles_text = ""
    for idx, art in enumerate(articles, 1):
        articles_text += f"\n--- TIN {idx} [{art['category']}] ---\nTiêu đề: {art['title']}\nNội dung: {art['summary']}\n"

    print("🤖 Đang gửi tin tức sang Gemini AI để biên tập kịch bản đa lĩnh vực...")

    prompt = f"""
    Bạn là một MC tin tức chuyên nghiệp. Hãy đọc 5 tin tức dưới đây thuộc các chủ đề Thể thao, Điện ảnh, Công nghệ:

    {articles_text}

    YÊU CẦU ĐẦU RA (Bắt buộc trả về đúng định dạng JSON thuần, không bọc markdown):
    {{
        "podcast_script": "Kịch bản đọc Podcast hoàn chỉnh mở đầu chào khán giả, tóm tắt chi tiết 2-3 câu cho từng bài báo và kết thúc chào tạm biệt.",
        "video_title": "Tiêu đề video ngắn hấp dẫn (dưới 60 ký tự)",
        "slide_scripts": [
            "Tin 1: Tiêu đề. Tóm tắt 1 câu ngắn gọn hoàn chỉnh.",
            "Tin 2: Tiêu đề. Tóm tắt 1 câu ngắn gọn hoàn chỉnh.",
            "Tin 3: Tiêu đề. Tóm tắt 1 câu ngắn gọn hoàn chỉnh.",
            "Tin 4: Tiêu đề. Tóm tắt 1 câu ngắn gọn hoàn chỉnh.",
            "Tin 5: Tiêu đề. Tóm tắt 1 câu ngắn gọn hoàn chỉnh."
        ],
        "captions": ["Tin 1: Tiêu đề", "Tin 2: Tiêu đề", "Tin 3: Tiêu đề", "Tin 4: Tiêu đề", "Tin 5: Tiêu đề"],
        "hashtags": ["#TinTuc", "#Shorts", "#TheThao", "#DienAnh"]
    }}
    """

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={"automatic_function_calling": {"disable": True}, "response_mime_type": "application/json", "http_options": {"timeout": 30000}},
        )
        
        raw_text = response.text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text.replace("```json", "").replace("```", "").strip()
            
        result_json = json.loads(raw_text)
        narration = build_detailed_fallback_script(articles)
        result_json["podcast_script"] = narration["podcast_script"]
        result_json["slide_scripts"] = narration["slide_scripts"]
        print("✅ Gemini tạo tiêu đề và thẻ; lời đọc giữ nguyên tóm tắt RSS.")
        return result_json

    except Exception as e:
        code = getattr(e, "code", None)
        detail = f", mã {code}" if isinstance(code, int) else ""
        print(f"⚠️ Gemini không biên tập được ({type(e).__name__}{detail}); sử dụng bản tóm tắt gốc.")
        message = getattr(e, "message", "")
        if isinstance(message, str) and message:
            print(f"   Chi tiết Gemini: {message.replace(GEMINI_API_KEY, '[ẩn khóa API]')[:500]}")
        return build_detailed_fallback_script(articles)

if __name__ == "__main__":
    dummy_articles = [
        {"title": "Messi mua lại câu lạc bộ bóng đá Tây Ban Nha", "summary": "Lionel Messi vừa hoàn tất thủ tục sở hữu cổ phần câu lạc bộ bóng đá Eldense."},
        {"title": "Marvel Studios công bố bom tấn Avengers mới", "summary": "Chủ tịch Marvel xác nhận dàn siêu anh hùng mới sẽ hội ngộ trong phần phim tiếp theo."}
    ]
    script = generate_content_scripts(dummy_articles)
    print("\n[Video Title]:", script.get("video_title"))
    print("[Slide Scripts]:", script.get("slide_scripts"))
