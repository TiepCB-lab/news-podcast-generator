import asyncio
import os
from pathlib import Path
import edge_tts
from pydub import AudioSegment
from config import TTS_VOICE, AUDIO_OUTPUT_DIR, BG_MUSIC_DIR

"""
MODULE 3: AUDIO & PODCAST ENGINE (edge-tts + pydub)
Nhiệm vụ: Chuyển kịch bản văn bản thành file Audio Podcast (.mp3) chất lượng cao.
"""

import sys
import io

# Đảm bảo UTF-8 encoding trên Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

async def _safe_communicate_save(text: str, path: str, voice: str, retries: int = 2) -> bool:
    """Chỉ thay file đích khi đã tạo xong toàn bộ audio."""
    import tempfile
    if not text.strip():
        return False
    fd, temp_path = tempfile.mkstemp(prefix="tts_", suffix=".mp3", dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    try:
        for attempt in range(retries):
            try:
                await asyncio.wait_for(edge_tts.Communicate(text, voice).save(temp_path), timeout=45)
                if os.path.getsize(temp_path) > 1000:
                    os.replace(temp_path, path)
                    return True
            except Exception as exc:
                if getattr(exc, "status", None) == 403:
                    print("   ⚠️ Dịch vụ Edge TTS từ chối kết nối (403). Kiểm tra phiên bản edge-tts và mạng.")
                else:
                    print(f"   ⚠️ TTS lần {attempt + 1}/{retries}: {type(exc).__name__}: {exc}")
            if attempt + 1 < retries:
                await asyncio.sleep(0.5 * (attempt + 1))
        return False
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

async def _async_synthesize_tts(text: str, output_path: str, voice: str = TTS_VOICE):
    cleaned = clean_text_for_speech(text)
    if os.getenv("TTS_BACKEND", "google").lower() != "google":
        if await _safe_communicate_save(cleaned, output_path, voice):
            return
        alternate = "vi-VN-NamMinhNeural" if voice == "vi-VN-HoaiMyNeural" else "vi-VN-HoaiMyNeural"
        print(f"   ℹ️ Thử lại toàn bộ nội dung bằng giọng {alternate}.")
        if await _safe_communicate_save(cleaned, output_path, alternate):
            return
    import tempfile
    from gtts import gTTS
    fd, temp_path = tempfile.mkstemp(prefix="gtts_", suffix=".mp3", dir=os.path.dirname(os.path.abspath(output_path)))
    os.close(fd)
    try:
        print("   ℹ️ Đang dùng giọng Google tiếng Việt.")
        await asyncio.to_thread(gTTS(cleaned, lang="vi", timeout=30).save, temp_path)
        if os.path.getsize(temp_path) <= 1000:
            raise RuntimeError("Giọng Google không trả về audio hợp lệ")
        os.replace(temp_path, output_path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

async def _async_generate_tts(text: str, output_path: str, voice: str = TTS_VOICE):
    """Tăng tốc giọng sau khi tổng hợp, chỉ thay file đích khi xử lý hoàn tất."""
    import subprocess
    import tempfile
    speed = float(os.getenv("TTS_SPEED", "1.15"))
    if not 0.75 <= speed <= 1.5:
        raise ValueError("TTS_SPEED phải từ 0.75 đến 1.5")
    if speed == 1:
        await _async_synthesize_tts(text, output_path, voice)
        return
    paths = []
    try:
        for _ in range(2):
            fd, path = tempfile.mkstemp(prefix="voice_", suffix=".mp3", dir=os.path.dirname(os.path.abspath(output_path)))
            os.close(fd)
            paths.append(path)
        await _async_synthesize_tts(text, paths[0], voice)
        result = await asyncio.to_thread(subprocess.run,
            ["ffmpeg", "-v", "error", "-y", "-i", paths[0], "-filter:a", f"atempo={speed}", paths[1]],
            capture_output=True, timeout=180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode or os.path.getsize(paths[1]) <= 1000:
            raise RuntimeError("Không thể điều chỉnh tốc độ giọng đọc; kiểm tra FFmpeg")
        os.replace(paths[1], output_path)
    finally:
        for path in paths:
            if os.path.exists(path):
                os.remove(path)

def clean_text_for_speech(raw_text: str) -> str:
    """Làm sạch văn bản trước khi đưa vào TTS."""
    if not raw_text:
        return ""
    import re
    t = raw_text.replace('"', '').replace("'", "").replace("`", "")
    t = re.sub(r'\.{2,}', '.', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def generate_slide_audio(text: str, output_path: str) -> str:
    """
    Sinh file audio MP3 riêng cho một slide cụ thể.
    Đảm bảo file sinh ra luôn hợp lệ để đồng bộ chuẩn xác với hình ảnh.
    """
    cleaned = clean_text_for_speech(text)
    if not cleaned:
        return ""

    try:
        asyncio.run(_async_generate_tts(cleaned, output_path))
        return output_path
    except Exception as e:
        print(f"   ⚠️ Lỗi sinh audio cho slide: {e}")
    return ""

def generate_tts_audio(text: str, filename: str = "podcast_voice.mp3") -> str:
    """
    Tạo file giọng đọc từ Text sử dụng Microsoft Edge-TTS.
    """
    output_path = os.path.join(AUDIO_OUTPUT_DIR, filename)
    print(f"🎙️ Đang chuyển kịch bản thành giọng đọc TTS [{os.getenv('TTS_BACKEND', 'google')}]...")
    
    try:
        asyncio.run(_async_generate_tts(text, output_path))
        print(f"✅ Đã tạo file giọng đọc thành công: {output_path}")
        return output_path
    except Exception as e:
        print(f"⚠️ Lỗi khi sinh giọng đọc TTS: {e}")
        return ""

def mix_background_music(voice_audio_path: str, bg_music_name: str = None, output_filename: str = "final_podcast.mp3") -> str:
    """
    Trộn nhạc nền (background music) nhẹ bên dưới file giọng đọc bằng pydub.
    
    TODO [HỌC TẬP - PHẦN PYDUB & FFMPEG]:
    1. Tìm hiểu cách giảm bớt volume của nhạc nền (-15dB đến -20dB) để không đè lên giọng đọc.
    2. Thử nghiệm tính năng fade-in (tăng dần âm lượng) và fade-out (giảm dần âm lượng).
    """
    if not os.path.exists(voice_audio_path):
        return ""

    final_output_path = os.path.join(AUDIO_OUTPUT_DIR, output_filename)

    # Nếu không chỉ định nhạc nền hoặc không có nhạc nền trong assets/background_music
    if not bg_music_name:
        bg_files = list(Path(BG_MUSIC_DIR).glob("*.mp3"))
        if bg_files:
            bg_music_path = str(bg_files[0])
        else:
            print("ℹ️ Không tìm thấy nhạc nền, giữ nguyên file giọng đọc gốc.")
            return voice_audio_path
    else:
        bg_music_path = os.path.join(BG_MUSIC_DIR, bg_music_name)

    if not os.path.exists(bg_music_path):
        return voice_audio_path

    try:
        print("🎶 Đang trộn nhạc nền nhẹ cho Podcast...")
        voice = AudioSegment.from_file(voice_audio_path)
        bg = AudioSegment.from_file(bg_music_path)

        # Giảm volume của nhạc nền đi 18 dB
        bg = bg - 18
        
        # Lặp lại nhạc nền cho bằng độ dài giọng đọc
        combined = voice.overlay(bg, loop=True)
        combined.export(final_output_path, format="mp3")

        print(f"✅ Đã tạo Podcast hoàn chỉnh với nhạc nền: {final_output_path}")
        return final_output_path

    except Exception as e:
        print(f"⚠️ Lỗi khi trộn nhạc nền (Cần cài đặt FFmpeg): {e}")
        return voice_audio_path

if __name__ == "__main__":
    # Test chạy thử module audio_engine
    test_text = "Xin chào các bạn! Đây là bản tin thử nghiệm tạo bằng Edge TTS và Python."
    voice_file = generate_tts_audio(test_text, "test_voice.mp3")
    podcast_file = mix_background_music(voice_file, output_filename="test_podcast.mp3")
