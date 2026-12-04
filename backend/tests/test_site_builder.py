"""Sayt generatori testlari (backend/site_builder.py).

Nega kerak: "sayt yarat" vazifasi avval Google skrinshotiga aylanardi.
Bu testlar talabning to'g'ri o'qilishi, haqiqiy fayllar yozilishi va
kontentning ko'rinishi (scroll animatsiyasi sabab yashirinmasligi) kafolatlaydi.
"""

import os
import re
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import site_builder


def test_brief_reads_brand_niche_and_sections():
    brief = site_builder.parse_site_brief(
        "Nexus nomli restoran uchun sayt kerak, narxlar va savollar bo'limi bilan"
    )
    assert brief["niche"] == "restaurant"
    assert brief["brand"] == "Nexus"
    assert brief["sections"]["pricing"] is True
    assert brief["sections"]["faq"] is True
    assert len(brief["features"]) == 3
    assert "lorem" not in brief["subhead"].lower()


def test_niche_uses_word_boundaries():
    # "frontend dasturchiman" ichidagi "dastur" saas deb o'qilmasligi kerak.
    brief = site_builder.parse_site_brief("menga portfolio sayt kerak, frontend dasturchiman")
    assert brief["niche"] == "portfolio"


def test_accent_override_keeps_text_readable():
    brief = site_builder.parse_site_brief("agentlik sayti, sariq rang kerak")
    colors = brief["theme"]["colors"]
    assert colors["accent"] == "#EAB308"
    # Yorug' aksent ustidagi matn qora bo'lishi kerak (oq emas).
    assert site_builder._luminance(colors["accent_ink"]) < 0.2
    # Gradientning ikkinchi uchi fonda ko'rinadigan darajada to'q.
    assert site_builder._luminance(colors["accent2"]) < 0.6


def test_write_site_creates_real_files(tmp_path):
    result = site_builder.write_site("zamonaviy portfolio sayt yarat", str(tmp_path))
    assert result["success"] is True
    index = tmp_path / "index.html"
    assert index.is_file()
    assert (tmp_path / "assets" / "styles.css").is_file()
    assert (tmp_path / "assets" / "app.js").is_file()
    assert (tmp_path / "design-spec.md").is_file()

    html = index.read_text(encoding="utf-8")
    css = (tmp_path / "assets" / "styles.css").read_text(encoding="utf-8")

    assert "<title>" in html and "assets/styles.css" in html
    assert html.count("<section") >= 4
    assert 'id="aloqa"' in html
    # Bo'limlar standart holatda ko'rinadi: aks holda JS ishlamasa sahifa bo'sh.
    assert "opacity: 0" not in css.split("[data-reveal]")[-1][:160]
    assert "prefers-reduced-motion" in css


def test_light_theme_and_pricing_section(tmp_path):
    site_builder.write_site("Bloom nomli agentlik sayti, narxlar bo'limi bilan", str(tmp_path))
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    css = (tmp_path / "assets" / "styles.css").read_text(encoding="utf-8")
    assert 'id="narxlar"' in html
    assert "--accent-2:" in css
    # Brend nomi sarlavhada va footerda bir xil.
    assert html.count("Bloom") >= 3


def test_tool_build_site_returns_paths(tmp_path):
    import tools

    result = tools.tool_build_site("menga kafe uchun sayt yarat, menyu bilan", str(tmp_path))
    assert result["success"] is True, result.get("error")
    assert os.path.isfile(result["index_path"])
    assert result["bytes"] > 5000
    assert result["niche"] == "restaurant"


@pytest.mark.parametrize(
    "goal,expected",
    [
        ("saytni ochib skrinshot ol", False),
        ("bu sayt qanday ishlaydi, tahlil qil", False),
        ("menga veb-sayt yarat", True),
        ("portfolio sayt kerak", True),
    ],
)
def test_is_website_goal_detection(goal, expected):
    from engine import cli_runner

    assert cli_runner.is_website_goal(goal) is expected
