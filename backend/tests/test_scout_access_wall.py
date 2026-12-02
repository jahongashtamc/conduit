"""Scout CAPTCHA/login aniqlash: yolg'on BLOCKED bo'lmasin.

Haqiqiy nuqson (2026-12-01): indikatorlar ro'yxatida yalang'och "recaptcha" va
CSS selektorlari bor edi — sahifada "Log in" havolasi yoki recaptcha skripti
eslatilsa ham scout BLOCKED bo'lardi (6 ta noto'g'ri bloklanish).
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scout_playwright import detect_access_wall


def test_plain_page_is_not_blocked():
    html = "<html><body><nav><a href='/login'>Log in</a></nav><h1>Salom</h1></body></html>"
    assert detect_access_wall(html) is None


def test_recaptcha_script_reference_blocks():
    # Haqiqiy CAPTCHA vidjeti yuklansa — bloklash to'g'ri.
    html = '<html><body><script src="https://www.google.com/recaptcha/api.js"></script></body></html>'
    reason = detect_access_wall(html)
    assert reason and reason.startswith("BLOCKED")


def test_password_field_blocks():
    html = "<html><body><form><input type='password' name='pw'></form></body></html>"
    reason = detect_access_wall(html, has_password_field=True)
    assert reason and "parol" in reason.lower()


def test_captcha_widget_without_marker_blocks():
    reason = detect_access_wall("<html><body></body></html>", has_captcha_widget=True)
    assert reason and "captcha" in reason.lower()


def test_word_recaptcha_in_text_does_not_block():
    html = "<html><body><p>Saytimizda reCAPTCHA haqida maqola bor.</p></body></html>"
    # Matnda so'z bor, lekin skript/vidjet yo'q — bloklash noto'g'ri bo'lardi.
    assert detect_access_wall(html, False, False) is None
