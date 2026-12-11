import sys
import io

# Đảm bảo UTF-8 encoding trên Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import feedparser
import requests
from html import unescape
from bs4 import BeautifulSoup
from typing import List, Dict, Any
from config import RSS_FEEDS, MAX_ARTICLES_TO_FETCH, FAVORITE_KEYWORDS
from db import is_article_processed

"""
MODULE 1: NEWS SCRAPER (RSS Feed Parsing + Favorite Filter)
Nhiệm vụ: Lấy tự động 5 tin tức YÊU THÍCH từ danh sách RSS Feed.

TODO [HỌC TẬP - PHẦN FEEDPARSER]:
1. Tìm hiểu cấu trúc đối tượng `feedparser.parse(url)`:
   - `feed.entries`: Danh sách bài viết
   - `entry.title`: Tiêu đề bài viết
   - `entry.link`: Đường dẫn liên kết
   - `entry.description` / `entry.summary`: Tóm tắt nội dung
   - `entry.published`: Ngày xuất bản
2. Viết thêm bộ lọc theo thể loại (category) của RSS.
3. Tìm hiểu về cơ chế ETag / Last-Modified của feedparser để tối ưu tốc độ.
"""

def clean_html(raw_html: str) -> str:
    """Loại bỏ thẻ HTML thừa bằng BeautifulSoup để lấy văn bản thuần."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    return unescape(soup.get_text(separator=" ", strip=True))

def _matches_favorites(title: str, summary: str) -> bool:
    """
    Kiểm tra bài viết có chứa ít nhất 1 từ khóa yêu thích hay không.
    So sánh không phân biệt hoa/thường.
    """
    if not FAVORITE_KEYWORDS:
        return True  # Nếu không set keyword thì mọi bài đều phù hợp
    
    text_lower = (title + " " + summary).lower()
    for keyword in FAVORITE_KEYWORDS:
        if keyword.lower() in text_lower:
            return True
    return False

def _calculate_relevance_score(title: str, summary: str) -> int:
    """
    Tính điểm phù hợp dựa trên số lượng từ khóa yêu thích xuất hiện.
    Bài viết khớp nhiều keyword hơn sẽ được ưu tiên cao hơn.
    """
    if not FAVORITE_KEYWORDS:
        return 0
    
    text_lower = (title + " " + summary).lower()
    score = 0
    for keyword in FAVORITE_KEYWORDS:
        if keyword.lower() in text_lower:
            score += 1
    return score

def fetch_top_news(max_count: int = MAX_ARTICLES_TO_FETCH, ignore_history: bool = False) -> List[Dict[str, Any]]:
    """
    Crawl và bóc tách các bài viết từ RSS Feed.
    Ưu tiên bài viết phù hợp với FAVORITE_KEYWORDS trong config.py.
    Nếu chưa đủ 5 bài yêu thích, bổ sung thêm tin tức mới nhất.
    """
    favorite_articles = []   # Bài viết khớp với từ khóa yêu thích
    other_articles = []      # Bài viết không khớp (dự phòng để bổ sung)
    all_fetched_entries = []

    kw_display = ", ".join(FAVORITE_KEYWORDS) if FAVORITE_KEYWORDS else "(Không giới hạn)"
    print(f"🔍 Đang quét RSS feeds để tìm {max_count} tin tức yêu thích...")
    print(f"   ★ Từ khóa yêu thích: {kw_display}")

    seen_links = set()
    seen_titles = set()

    for feed_url in RSS_FEEDS:
        try:
            response = requests.get(feed_url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            response.raise_for_status()
            feed = feedparser.parse(response.content)
            
            for entry in feed.entries:
                link = entry.get("link", "").strip()
                title = unescape(entry.get("title", "")).strip()
                
                # Bỏ qua nếu thiếu link/title hoặc đã từng duyệt qua trong lần quét này
                norm_title = title.lower()
                if not link or not title or link in seen_links or norm_title in seen_titles:
                    continue
                
                seen_links.add(link)
                seen_titles.add(norm_title)

                summary_html = entry.get("summary", "") or entry.get("description", "")
                clean_summary = clean_html(summary_html)
                
                # Lấy ảnh đại diện bài viết từ RSS (nếu có)
                image_url = ""
                if hasattr(entry, "media_content") and entry.media_content:
                    image_url = entry.media_content[0].get("url", "")
                elif hasattr(entry, "enclosures") and entry.enclosures:
                    for enc in entry.enclosures:
                        if "image" in enc.get("type", ""):
                            image_url = enc.get("href", "")
                            break
                # Thử tìm ảnh trong thẻ <description> nếu chưa có
                if not image_url and summary_html:
                    img_soup = BeautifulSoup(summary_html, "html.parser")
                    img_tag = img_soup.find("img")
                    if img_tag and img_tag.get("src"):
                        image_url = img_tag["src"]

                entry_item = {
                    "title": title,
                    "link": link,
                    "summary": clean_summary,
                    "image_url": image_url,
                    "published": entry.get("published", "")
                }
                all_fetched_entries.append(entry_item)

                if not ignore_history and is_article_processed(link):
                    continue
                
                # Phân loại: bài yêu thích vs bài thường
                if _matches_favorites(title, clean_summary):
                    entry_item["relevance"] = _calculate_relevance_score(title, clean_summary)
                    favorite_articles.append(entry_item)
                else:
                    other_articles.append(entry_item)
                    
        except Exception as e:
            print(f"⚠️ Lỗi khi parse RSS feed [{feed_url}]: {e}")

    # Sắp xếp bài yêu thích theo điểm phù hợp (cao -> thấp)
    favorite_articles.sort(key=lambda x: x.get("relevance", 0), reverse=True)
    
    # Lấy tối đa max_count bài yêu thích, bổ sung bài thường nếu chưa đủ
    articles = favorite_articles[:max_count]
    if len(articles) < max_count:
        remaining = max_count - len(articles)
        articles.extend(other_articles[:remaining])

    # Nếu tất cả đã có trong DB (chạy lại), dùng lại các bài mới lấy
    if not articles and all_fetched_entries:
        print("ℹ️ Tất cả bài mới đều đã được xử lý.")

    fav_count = min(len(favorite_articles), max_count)
    print(f"✅ Đã chọn {len(articles)} tin tức ({fav_count} bài khớp chủ đề yêu thích)!")
    return articles

if __name__ == "__main__":
    # Test chạy thử module scraper
    news_list = fetch_top_news(5)
    for idx, item in enumerate(news_list, 1):
        fav_mark = "★" if item.get("relevance", 0) > 0 else " "
        print(f"\n[{fav_mark} Bài {idx}]: {item['title']}\nLink: {item['link']}\nẢnh: {item.get('image_url', 'N/A')}\nTóm tắt: {item['summary'][:120]}...")
