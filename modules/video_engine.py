import sys
import io
import os
import textwrap
import requests
from pathlib import Path
from typing import List, Dict, Any

# Đảm bảo UTF-8 encoding trên Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from config import (
    VIDEO_OUTPUT_DIR, 
    TEMP_ARTICLES_DIR, 
    TEMP_SLIDES_DIR, 
    TEMP_AUDIO_DIR
)
from modules.audio_engine import generate_slide_audio

"""
MODULE 4: VIDEO RENDERING ENGINE (Pillow + MoviePy)
Nhiệm vụ:
1. Tạo slide tin tức dọc 9:16 với ảnh và nội dung dễ đọc.
2. Sinh audio riêng biệt cho từng slide để đảm bảo ĐỒNG BỘ 100% GIỮA HÌNH VÀ TIẾNG.
3. Ghép nối thành Video Shorts hoàn chỉnh sắc nét.
"""

# Màu sắc accent theo từng thể loại tin tức
CATEGORY_ACCENTS = {
    "THỂ THAO":  ((16, 185, 129), (6, 95, 70)),     # Emerald Green
    "ĐIỆN ẢNH":  ((236, 72, 153), (157, 23, 77)),   # Rose Pink
    "CÔNG NGHỆ": ((56, 189, 248), (12, 74, 110)),   # Sky Blue
    "TIN TỨC":   ((245, 158, 11), (146, 64, 14)),   # Amber
}

def _download_article_image(image_url: str, save_path: str) -> bool:
    """Tải ảnh bài viết từ URL về lưu trữ cục bộ trong temp/articles."""
    if not image_url:
        return False
    try:
        resp = requests.get(image_url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code == 200 and len(resp.content) > 1000:
            with open(save_path, 'wb') as f:
                f.write(resp.content)
            return True
    except Exception:
        pass
    return False


def _wrap_pixels(draw, text, font, width):
    """Wrap text by rendered width, including unusually long words."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}" if line else word
        if draw.textlength(candidate, font=font) <= width:
            line = candidate
            continue
        if line:
            lines.append(line)
            line = ""
        for char in word:
            if line and draw.textlength(line + char, font=font) > width:
                lines.append(line)
                line = ""
            line += char
    if line:
        lines.append(line)
    return lines


def _fit_text(draw, text, font_path, width, height, size, minimum=15):
    from PIL import ImageFont
    for font_size in range(size, minimum - 1, -1):
        font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
        lines = _wrap_pixels(draw, text, font, width)
        spacing = int(font_size * 1.35)
        if len(lines) * spacing <= height:
            return font, lines, spacing
    raise ValueError("Nội dung quá dài để hiển thị trên trang tin")


def _create_news_slide_image(
    index: int,
    total_slides: int,
    title: str,
    summary: str,
    category: str = "TIN TỨC",
    article_image_path: str = None,
    output_path: str = "slide.png",
    page_index: int = 0,
    total_pages: int = 1,
) -> str:
    """Tạo trang tin dọc: ảnh đúng tỷ lệ, chữ co giãn và tóm tắt đầy đủ."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), (12, 20, 37))
    draw = ImageDraw.Draw(img)
    accent = CATEGORY_ACCENTS.get(category, CATEGORY_ACCENTS["TIN TỨC"])[0]
    bold_path = next((p for p in ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if os.path.isfile(p)), None)
    regular_path = next((p for p in ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"] if os.path.isfile(p)), None)

    def font(path, size):
        return ImageFont.truetype(path, size) if path else ImageFont.load_default()

    small = font(bold_path, 25)
    footer = font(regular_path, 25)
    # Header and article position remain clear on a phone screen.
    draw.text((70, 73), "BẢN TIN HÔM NAY", fill=(244, 248, 255), font=small)
    position = f"TIN {index + 1} / {total_slides}"
    draw.text((1010 - draw.textlength(position, font=small), 73), position, fill=(182, 199, 220), font=small)
    draw.rectangle((70, 125, 1010, 127), fill=(51, 67, 91))

    image_box = (70, 160, 1010, 650)
    if article_image_path and os.path.isfile(article_image_path):
        try:
            with Image.open(article_image_path) as source:
                photo = ImageOps.fit(ImageOps.exif_transpose(source).convert("RGB"), (940, 490), method=Image.Resampling.LANCZOS)
            img.paste(photo, image_box[:2])
        except (OSError, ValueError):
            article_image_path = None
    else:
        article_image_path = None
    if not article_image_path:
        draw.rectangle(image_box, fill=(27, 43, 64))
        fallback = "BẢN TIN HÔM NAY"
        draw.text(((W - draw.textlength(fallback, font=font(bold_path, 38))) / 2, 375), fallback,
                  fill=(190, 207, 226), font=font(bold_path, 38))

    # A quiet content panel keeps the existing dark news identity.
    draw.rounded_rectangle((70, 690, 1010, 1710), radius=16, fill=(20, 31, 49))
    draw.rounded_rectangle((110, 730, 110 + max(160, int(draw.textlength(category, font=small)) + 38), 778), radius=8, fill=accent)
    draw.text((129, 738), category, font=small, fill=(8, 19, 31))
    title_font, title_lines, title_step = _fit_text(draw, title, bold_path, 860, 248, 58, minimum=18)
    y = 813
    for line in title_lines:
        draw.text((110, y), line, font=title_font, fill=(250, 252, 255))
        y += title_step

    draw.line((110, 1090, 970, 1090), fill=(71, 91, 117), width=2)
    body_font, body_lines, body_step = _fit_text(draw, summary, regular_path, 860, 500, 42, minimum=18)
    y = 1123
    for line in body_lines:
        draw.text((110, y), line, font=body_font, fill=(226, 235, 245))
        y += body_step

    if total_pages > 1:
        page_label = f"TRANG {page_index + 1} / {total_pages}"
        draw.text((970 - draw.textlength(page_label, font=footer), 1650), page_label, fill=(174, 193, 213), font=footer)
    # The slim progress bar communicates the place in the news sequence.
    draw.rectangle((70, 1770, 1010, 1775), fill=(50, 68, 90))
    if total_slides:
        draw.rectangle((70, 1770, 70 + int(940 * (index + 1) / total_slides), 1775), fill=accent)
    draw.text((70, 1810), "BẢN TIN HÔM NAY", font=footer, fill=(174, 193, 213))
    end_label = f"{index + 1:02d} / {total_slides:02d}"
    draw.text((1010 - draw.textlength(end_label, font=footer), 1810), end_label, font=footer, fill=(174, 193, 213))

    img.save(output_path, "PNG")
    return output_path


def _summary_pages(summary: str) -> List[str]:
    """Ưu tiên ngắt trang sau câu, giữ đủ từng từ của bản tóm tắt."""
    import re
    sentences = re.split(r'(?<=[.!?])\s+', summary.strip())
    pages = []
    for sentence in sentences:
        if not sentence:
            continue
        if pages and len(pages[-1]) + len(sentence) + 1 <= 220:
            pages[-1] += " " + sentence
        else:
            pages.append(sentence)
    return pages


def render_short_video(
    slide_scripts: List[str],
    articles: List[Dict[str, Any]],
    output_filename: str = "short_final.mp4"
) -> str:
    """
    Render Video Shorts 9:16 VỚI CƠ CHẾ ĐỒNG BỘ 100% GIỮA HÌNH VÀ TIẾNG (Per-Slide Sync):
    - Mỗi slide sẽ có đúng 1 đoạn audio đọc riêng cho bài viết đó.
    - Thời lượng mỗi slide bằng chính xác thời lượng câu đọc của slide đó (+ 0.3s nghỉ).
    - Cam kết: Slide nào hiện lên là giọng đọc đang nói đúng về tin tức đó!
    """
    output_path = os.path.join(VIDEO_OUTPUT_DIR, output_filename)
    print("🎬 Đang chuẩn bị render Video Short (9:16) đồng bộ hình và tiếng...")

    if not articles:
        print("⚠️ Không có danh sách bài viết để render video!")
        return ""

    try:
        try:
            from moviepy import AudioFileClip, ImageClip, concatenate_videoclips
        except ImportError:
            from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips

        num_slides = len(articles)
        slide_clips = []
        opened_resources = []

        print(f"🖼️ Đang tạo và đồng bộ {num_slides} slide video...")

        for i in range(num_slides):
            art = articles[i]
            title = art.get("title", f"Tin tức {i+1}")
            summary = art.get("summary", "").strip() or "Nội dung chi tiết đang tiếp tục được cập nhật."
            category = art.get("category", "TIN TỨC")
            
            # 1. Tải ảnh đại diện bài viết vào thư mục temp/articles
            article_img_path = None
            img_url = art.get("image_url", "")
            if img_url:
                dl_path = os.path.join(TEMP_ARTICLES_DIR, f"article_{i}.jpg")
                if _download_article_image(img_url, dl_path):
                    article_img_path = dl_path
                    print(f"   📷 [Tin {i+1}] Đã tải ảnh minh họa")

            # Chia bảng dài thành nhiều trang; mỗi trang có giọng đọc riêng.
            pages = _summary_pages(summary)
            for page_index, page in enumerate(pages):
                slide_img_path = os.path.join(TEMP_SLIDES_DIR, f"slide_{i}_{page_index}.png")
                _create_news_slide_image(index=i, total_slides=num_slides, title=title,
                    summary=page, category=category, article_image_path=article_img_path,
                    output_path=slide_img_path, page_index=page_index, total_pages=len(pages))
                slide_audio_path = os.path.join(TEMP_AUDIO_DIR, f"slide_{i}_{page_index}.mp3")
                slide_text = f"Tin {i + 1}: {title}. {page}" if page_index == 0 else page
                audio_result = generate_slide_audio(slide_text, slide_audio_path)
                if not audio_result:
                    raise RuntimeError(f"Không tạo được audio đầy đủ cho tin {i + 1}, trang {page_index + 1}")
                audio_clip = AudioFileClip(slide_audio_path)
                slide_dur = audio_clip.duration + 0.35  # Thêm 0.35s dừng nhẹ tự nhiên giữa các tin
                opened_resources.append(audio_clip)

                img_clip = ImageClip(slide_img_path, duration=slide_dur)
                opened_resources.append(img_clip)

                if hasattr(img_clip, 'with_audio'):
                    synchronized_clip = img_clip.with_audio(audio_clip)
                else:
                    synchronized_clip = img_clip.set_audio(audio_clip)
                slide_clips.append(synchronized_clip)
            print(f"   ✅ [Tin {i+1}] Đã ghép chuẩn: [{category}] {title[:35]}...")

        # 5. Ghép nối 5 slide clips thành 1 video liền mạch
        final_clip = concatenate_videoclips(slide_clips, method="compose")
        opened_resources.append(final_clip)

        # 6. Mã hóa Video hoàn chỉnh ra output/shorts/short_final.mp4
        print(f"⚙️ Đang xuất video chất lượng cao: {output_path}...")
        final_clip.write_videofile(
            output_path,
            fps=24,
            codec="libx264",
            audio_codec="aac",
            preset="ultrafast",
            logger=None
        )

        print(f"🎉 Render Video Short hoàn tất 100% đồng bộ: {output_path}")
        return output_path

    except Exception as e:
        print(f"⚠️ Lỗi render video: {e}")
        import traceback
        traceback.print_exc()
        return ""
    finally:
        for res in locals().get("opened_resources", []):
            try:
                res.close()
            except Exception:
                pass

if __name__ == "__main__":
    print("Test video engine module...")
