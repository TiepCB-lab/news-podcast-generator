import os
import asyncio
import sys
import tempfile
import shutil
import subprocess
import types
import unittest
from pathlib import Path
from unittest.mock import patch

# Tests do not need network access, API keys or multimedia dependencies.
sys.modules.setdefault("edge_tts", types.ModuleType("edge_tts"))
pydub = types.ModuleType("pydub")
pydub.AudioSegment = object
sys.modules.setdefault("pydub", pydub)
google = types.ModuleType("google")
google.genai = types.SimpleNamespace()
sys.modules.setdefault("google", google)
sys.modules.setdefault("dotenv", types.SimpleNamespace(load_dotenv=lambda: None))
sys.modules.setdefault("requests", types.ModuleType("requests"))

from modules import ai_editor, audio_engine, video_engine


def run_immediate(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    raise AssertionError("Test coroutine unexpectedly suspended")


class NarrationTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Cần FFmpeg")
    def test_speed_changes_duration_and_keeps_audio_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            source = os.path.join(directory, "source.mp3")
            output = os.path.join(directory, "output.mp3")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=4", source], check=True)
            async def synthesize(text, path, voice):
                shutil.copyfile(source, path)
            with patch.dict(os.environ, {"TTS_SPEED": "1.15"}), patch.object(audio_engine, "_async_synthesize_tts", synthesize):
                asyncio.run(audio_engine._async_generate_tts("test", output))
            def duration(path):
                return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))
            self.assertAlmostEqual(duration(source) / duration(output), 1.15, delta=0.03)

    def test_long_sentence_is_not_split_across_pages(self):
        sentence = ("Một câu dài vẫn cần được đọc liên tục " * 12).strip() + "."
        pages = video_engine._summary_pages(sentence + " Câu tiếp theo kết thúc.")
        self.assertEqual(" ".join(pages), sentence + " Câu tiếp theo kết thúc.")
        self.assertEqual(pages[0], sentence)

    def test_slide_fits_long_title_and_summary(self):
        from PIL import Image, ImageDraw

        draw = ImageDraw.Draw(Image.new("RGB", (1080, 1920)))
        font_path = next((p for p in ["C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"] if os.path.isfile(p)), None)
        title = "Một tiêu đề rất dài cần được hiển thị đầy đủ " * 5
        font, lines, step = video_engine._fit_text(draw, title, font_path, 860, 248, 58, minimum=18)
        self.assertEqual(" ".join(lines), title.strip())
        self.assertLessEqual(len(lines) * step, 248)
        self.assertTrue(all(draw.textlength(line, font=font) <= 860 for line in lines))

    def test_full_summary_in_scripts_and_pages(self):
        summary = " ".join(f"Đây là câu số {i} với nội dung chi tiết đầy đủ." for i in range(30))
        result = ai_editor.build_detailed_fallback_script([{"title": "Tin thử", "summary": summary}])
        self.assertIn(summary, result["podcast_script"])
        self.assertIn(summary, result["slide_scripts"][0])
        pages = video_engine._summary_pages(summary)
        self.assertGreater(len(pages), 1)
        self.assertEqual(" ".join(pages), summary)

    def test_tts_failure_preserves_existing_file(self):
        class FailingTTS:
            def __init__(self, text, voice):
                pass

            async def save(self, path):
                Path(path).write_bytes(b"partial")
                raise RuntimeError("network failure")

        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, "audio.mp3")
            Path(output).write_bytes(b"previous")
            with patch.object(audio_engine.edge_tts, "Communicate", FailingTTS, create=True):
                ok = asyncio.run(audio_engine._safe_communicate_save("full text", output, "voice", retries=1))
            self.assertFalse(ok)
            self.assertEqual(Path(output).read_bytes(), b"previous")
            self.assertEqual(os.listdir(directory), ["audio.mp3"])

    def test_tts_receives_complete_text(self):
        received = []

        class WorkingTTS:
            def __init__(self, text, voice):
                received.append(text)

            async def save(self, path):
                Path(path).write_bytes(b"x" * 1200)

        text = "Tin tức đầy đủ. " * 400
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, "audio.mp3")
            with patch.dict(os.environ, {"TTS_BACKEND": "edge", "TTS_SPEED": "1"}), patch.object(audio_engine.edge_tts, "Communicate", WorkingTTS, create=True):
                asyncio.run(audio_engine._async_generate_tts(text, output))
            self.assertEqual(received, [audio_engine.clean_text_for_speech(text)])
            self.assertEqual(Path(output).stat().st_size, 1200)

    def test_tts_retries_full_text_with_alternate_voice(self):
        calls = []

        async def fake_save(text, path, voice, retries=3):
            calls.append((text, voice))
            return voice == "vi-VN-NamMinhNeural"

        with patch.dict(os.environ, {"TTS_BACKEND": "edge", "TTS_SPEED": "1"}), patch.object(audio_engine, "_safe_communicate_save", fake_save):
            run_immediate(audio_engine._async_generate_tts("Đầy đủ nội dung.", "unused.mp3", "vi-VN-HoaiMyNeural"))
        self.assertEqual(calls, [("Đầy đủ nội dung.", "vi-VN-HoaiMyNeural"),
                                 ("Đầy đủ nội dung.", "vi-VN-NamMinhNeural")])

    def test_google_tts_failure_preserves_previous_audio(self):
        from gtts import gTTS
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, "audio.mp3")
            Path(output).write_bytes(b"previous")
            with patch.dict(os.environ, {"TTS_BACKEND": "google"}), patch.object(gTTS, "save", side_effect=RuntimeError("offline")):
                with self.assertRaises(RuntimeError):
                    asyncio.run(audio_engine._async_generate_tts("Tin đầy đủ", output))
            self.assertEqual(Path(output).read_bytes(), b"previous")
            self.assertEqual(os.listdir(directory), ["audio.mp3"])


if __name__ == "__main__":
    unittest.main()
