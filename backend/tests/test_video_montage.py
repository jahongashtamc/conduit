"""video_render (FFmpeg montaj) sifat testlari.

Haqiqiy nuqsonlar (2026-12-01, qo'lda tekshirilgan):
1. Klip ovozi butunlay tashlab yuborilardi — chiqish MP4 doim jim edi.
2. Chiqish o'lchami 1280x720 qattiq kodlangan edi: 1080p/4K kichrayar,
   vertikal (9:16) klip kadr o'rtasida ingichka chiziqqa aylanardi.
3. `/e/vt/klip.mp4` kabi absolut POSIX yo'llarning boshidagi "/" kesilib,
   fayl topilmay "kirish video fayli kerak" FAIL bo'lardi.
Bu testlar uchtasini ham qaytarib qo'ymaslik uchun yozilgan.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile

import pytest

import tools


def _ffmpeg() -> str:
    path = tools._ffmpeg_path()
    if not path:
        pytest.skip("FFmpeg o'rnatilmagan")
    return path


def _clip(path: str, size: str, seconds: float, rate: int = 24, tone: int | None = None) -> str:
    """Test kliplari: ixtiyoriy ravishda sinus ohangli audio bilan."""
    cmd = [_ffmpeg(), "-y", "-f", "lavfi", "-i", f"testsrc=size={size}:rate={rate}"]
    if tone is None:
        cmd += ["-t", str(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p", path]
    else:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency={tone}:sample_rate=48000",
                "-t", str(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", path]
    subprocess.run(cmd, capture_output=True, timeout=120, check=True)
    return path


@pytest.fixture()
def media_dir():
    directory = tempfile.mkdtemp(prefix="montage_")
    try:
        yield directory
    finally:
        shutil.rmtree(directory, ignore_errors=True)


def test_montage_preserves_clip_audio(media_dir):
    """Ovozli kliplar montaji jim chiqmasligi shart."""
    first = _clip(os.path.join(media_dir, "a.mp4"), "320x180", 1.0, tone=440)
    second = _clip(os.path.join(media_dir, "b.mp4"), "320x180", 1.0, tone=660)
    out = os.path.join(media_dir, "montage.mp4")

    res = tools.tool_video_render("montaj", 0.0, output_path=out, inputs=[first, second])

    assert res["success"], res.get("error")
    assert res["validation"]["has_audio"] is True
    assert res["validation"]["valid"] is True
    audio_streams = subprocess.run(
        [shutil.which("ffprobe"), "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=codec_name", "-of", "csv=p=0", out],
        capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    assert audio_streams, "chiqish MP4 da audio oqimi yo'q"
    assert abs(res["validation"]["duration"] - 2.0) <= 0.5


def test_montage_silent_clip_with_audio_clip_keeps_timeline(media_dir):
    """Ovozsiz va ovozli klip aralashsa ham davomiylik buzilmaydi."""
    loud = _clip(os.path.join(media_dir, "loud.mp4"), "320x180", 1.0, tone=440)
    silent = _clip(os.path.join(media_dir, "silent.mp4"), "320x180", 1.0)
    out = os.path.join(media_dir, "mixed.mp4")

    res = tools.tool_video_render("montaj", 0.0, output_path=out, inputs=[loud, silent])

    assert res["success"], res.get("error")
    assert res["validation"]["has_audio"] is True
    assert abs(res["validation"]["duration"] - 2.0) <= 0.5


def test_montage_keeps_vertical_aspect(media_dir):
    """Vertikal klip 1280x720 ga cho'zilmaydi — chiqish vertikal qoladi."""
    vertical = _clip(os.path.join(media_dir, "v.mp4"), "360x640", 1.0, tone=440)
    out = os.path.join(media_dir, "vertical.mp4")

    res = tools.tool_video_render("montaj", 0.0, output_path=out, inputs=[vertical])

    assert res["success"], res.get("error")
    assert (res["width"], res["height"]) == (360, 640)
    assert res["validation"]["valid"] is True


def test_montage_caps_resolution_to_1920(media_dir):
    """4K manba 1920 dan katta bo'lmaydi, lekin nisbat saqlanadi."""
    clip = _clip(os.path.join(media_dir, "4k.mp4"), "2560x1440", 0.5, rate=10)
    out = os.path.join(media_dir, "capped.mp4")

    res = tools.tool_video_render("montaj", 0.0, output_path=out, inputs=[clip])

    assert res["success"], res.get("error")
    assert max(res["width"], res["height"]) == 1920
    assert res["validation"]["valid"] is True


def test_montage_duration_caps_each_clip(media_dir):
    """duration — har bir klip uchun chegara: 2s + 2s = 4s."""
    first = _clip(os.path.join(media_dir, "long1.mp4"), "320x180", 3.0, rate=12)
    second = _clip(os.path.join(media_dir, "long2.mp4"), "320x180", 3.0, rate=12)
    out = os.path.join(media_dir, "capped_time.mp4")

    res = tools.tool_video_render("montaj", 2.0, output_path=out, inputs=[first, second])

    assert res["success"], res.get("error")
    assert res["validation"]["expected_seconds"] == 4.0
    assert abs(res["validation"]["duration"] - 4.0) <= 0.6


def test_montage_skips_non_video_input(media_dir):
    """Audio-only fayl kirish ro'yxatidan chiqariladi, montaj esa davom etadi."""
    audio_only = os.path.join(media_dir, "sound.mp4")
    subprocess.run(
        [_ffmpeg(), "-y", "-f", "lavfi", "-i", "sine=frequency=300",
         "-t", "1", "-c:a", "aac", audio_only],
        capture_output=True, timeout=60, check=True,
    )
    clip = _clip(os.path.join(media_dir, "real.mp4"), "320x180", 1.0, tone=440)
    out = os.path.join(media_dir, "clean.mp4")

    res = tools.tool_video_render("montaj", 0.0, output_path=out, inputs=[audio_only, clip])

    assert res["success"], res.get("error")
    assert res["inputs"] == [clip]
    assert [s["path"] for s in res["skipped"]] == [audio_only]


def test_montage_fails_on_broken_output(media_dir, monkeypatch):
    """Chiqish ovozi yo'qolsa success bo'lmaydi (jim montaj PASS olmaydi)."""
    clip = _clip(os.path.join(media_dir, "a.mp4"), "320x180", 1.0, tone=440)
    out = os.path.join(media_dir, "broken.mp4")

    real_probe = tools._probe_video_meta

    def fake_probe(path):
        meta = real_probe(path)
        if os.path.abspath(path) == os.path.abspath(out) and meta:
            meta = dict(meta, has_audio=False)
        return meta

    monkeypatch.setattr(tools, "_probe_video_meta", fake_probe)
    res = tools.tool_video_render("montaj", 0.0, output_path=out, inputs=[clip])

    assert res["success"] is False
    assert "ovoz" in res["error"].lower()


def test_extract_media_paths_keeps_posix_absolute_root():
    """`/home/...` yo'lining boshidagi "/" saqlanishi shart.

    Avval u nisbiy pattern bilan ushlanib, boshidagi "/" kesilardi
    ("home/user/clip.mp4") — bunday fayl hech qachon topilmasdi.
    """
    assert tools.extract_media_paths("montaj: /home/user/clip.mp4") == ["/home/user/clip.mp4"]
    assert tools.extract_media_paths("montaj: /e/vt/klip.mp4") == ["/e/vt/klip.mp4"]
    # Qo'shtirnoqli variant: probel va prefiks bilan ham yo'l saqlanadi.
    assert tools.extract_media_paths('"montaj: /e/vt/bir klip.mp4"') == ["/e/vt/bir klip.mp4"]


def test_montage_transition_shortens_duration(media_dir):
    """`fade` o'tishi ikkala klipni kesib o'tadi: 1+1s, 0.4s fade -> 1.6s."""
    first = _clip(os.path.join(media_dir, "t1.mp4"), "320x180", 1.0, tone=440)
    second = _clip(os.path.join(media_dir, "t2.mp4"), "320x180", 1.0, tone=660)
    out = os.path.join(media_dir, "fade.mp4")

    res = tools.tool_video_render(
        "montaj", 0.0, output_path=out, inputs=[first, second],
        transition="fade", transition_seconds=0.4,
    )

    assert res["success"], res.get("error")
    assert res["transition"] == "fade"
    assert res["transition_seconds"] == 0.4
    assert abs(res["validation"]["expected_seconds"] - 1.6) <= 0.05
    assert abs(res["validation"]["duration"] - 1.6) <= 0.3
    assert res["validation"]["has_audio"] is True


def test_montage_transition_ignored_for_single_clip(media_dir):
    """Bitta klipda kesish yo'q — o'tish so'rovi e'tiborsiz qoladi."""
    clip = _clip(os.path.join(media_dir, "solo.mp4"), "320x180", 1.0, tone=440)
    out = os.path.join(media_dir, "solo_out.mp4")

    res = tools.tool_video_render(
        "montaj", 0.0, output_path=out, inputs=[clip],
        transition="fade", transition_seconds=0.5,
    )

    assert res["success"], res.get("error")
    assert res["transition"] is None
    assert abs(res["validation"]["duration"] - 1.0) <= 0.3


def test_montage_music_is_mixed_under_clip_audio(media_dir):
    """Musiqa klip ovozi ostiga aralashadi: davomiylik klipnikidek qoladi."""
    first = _clip(os.path.join(media_dir, "m1.mp4"), "320x180", 1.0, tone=440)
    second = _clip(os.path.join(media_dir, "m2.mp4"), "320x180", 1.0, tone=660)
    music = os.path.join(media_dir, "music.wav")
    subprocess.run(
        [_ffmpeg(), "-y", "-f", "lavfi", "-i", "sine=frequency=180:sample_rate=48000",
         "-t", "6", music],
        capture_output=True, timeout=60, check=True,
    )
    out = os.path.join(media_dir, "with_music.mp4")

    res = tools.tool_video_render(
        "montaj", 0.0, output_path=out, inputs=[first, second],
        music_path=music, music_volume=0.3,
    )

    assert res["success"], res.get("error")
    assert res["music"] == os.path.abspath(music)
    assert res["validation"]["has_audio"] is True
    assert abs(res["validation"]["duration"] - 2.0) <= 0.4


def test_montage_transition_with_music(media_dir):
    """xfade + musiqa birga ishlaydi (ducking zanjiri buzilmaydi)."""
    first = _clip(os.path.join(media_dir, "x1.mp4"), "320x180", 1.0, tone=440)
    second = _clip(os.path.join(media_dir, "x2.mp4"), "320x180", 1.0, tone=660)
    music = os.path.join(media_dir, "bed.wav")
    subprocess.run(
        [_ffmpeg(), "-y", "-f", "lavfi", "-i", "sine=frequency=200:sample_rate=48000",
         "-t", "4", music],
        capture_output=True, timeout=60, check=True,
    )
    out = os.path.join(media_dir, "fade_music.mp4")

    res = tools.tool_video_render(
        "montaj", 0.0, output_path=out, inputs=[first, second],
        transition="dissolve", transition_seconds=0.3, music_path=music,
    )

    assert res["success"], res.get("error")
    assert res["transition"] == "dissolve"
    assert abs(res["validation"]["duration"] - 1.7) <= 0.35
    assert res["validation"]["has_audio"] is True
