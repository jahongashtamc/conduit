"""Token yo'q bo'lganda ham foydali natija: Notion/Slack/Figma lokal rejimi.

Muammo (2026-12-02): `conduit demo notion|slack|designer` token bo'lmasa
doim FAIL bo'lardi — agent foydalanuvchiga hech qanday artefakt bermasdi.
Endi token yo'q bo'lsa haqiqiy lokal fayl yaratiladi va `synced: false`
ochiq yoziladi (soxta "yuborildi" yo'q).
"""

from __future__ import annotations

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tools


@pytest.fixture()
def no_tokens(monkeypatch):
    for name in ("NOTION_TOKEN", "SLACK_BOT_TOKEN", "FIGMA_TOKEN", "FIGMA_ACCESS_TOKEN"):
        monkeypatch.delenv(name, raising=False)


def test_notion_draft_writes_real_files(no_tokens, tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    res = tools.tool_notion_api("draft", "# Reja\n- birinchi qadam\n- ikkinchi qadam",
                                title="Sprint rejasi")

    assert res["success"] is True
    assert res["mode"] == "local_draft"
    assert res["synced"] is False
    assert os.path.isfile(res["markdown_path"])
    assert os.path.getsize(res["markdown_path"]) > 50
    payload = json.load(open(res["blocks_json_path"], encoding="utf-8"))
    assert payload["synced"] is False
    assert payload["children"], "Notion bloklari bo'sh bo'lmasin"
    assert any(b["type"] == "bulleted_list_item" for b in payload["children"])


def test_notion_draft_normalizes_literal_newlines(no_tokens, tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    body = (
        "Sprint maqsadi: autentifikatsiyani yakunlash va API tezligini oshirish."
        "\\n## Vazifalar\\n- OAuth oqimini yozish\\n- Kesh qatlamini qo'shish"
        "\\n## Keyingi qadam\\n- Testlarni yashil qilish"
    )
    res = tools.tool_notion_api("draft", body, title="Sprint 12")
    assert res["success"] is True
    markdown = open(res["markdown_path"], encoding="utf-8").read()
    assert "\\n## Vazifalar" not in markdown
    assert "\n## Vazifalar" in markdown
    assert "\n- OAuth oqimini yozish" in markdown


def test_notion_draft_does_not_repeat_title_heading(no_tokens, tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    body = (
        "# Sprint rejasi\n\n## Maqsad\n"
        "- Autentifikatsiyani yakunlash\n- API tezligini oshirish"
    )
    res = tools.tool_notion_api("draft", body, title="Sprint rejasi")
    assert res["success"] is True
    markdown = open(res["markdown_path"], encoding="utf-8").read()
    assert markdown.count("# Sprint rejasi") == 1, markdown


def test_notion_draft_rejects_empty_body(no_tokens, tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    res = tools.tool_notion_api("draft", "   ", title="Bo'sh")
    assert res["success"] is False
    assert "bo'sh" in res["error"].lower()


def test_notion_api_without_token_stays_honest(no_tokens):
    res = tools.tool_notion_api("search")
    assert res["success"] is False
    assert res["configured"] is False
    assert "draft" in (res.get("hint") or "")


def test_slack_draft_writes_payload(no_tokens, tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    res = tools.tool_slack_api("draft", "#general", "Deploy tayyor, tekshiring")

    assert res["success"] is True
    assert res["synced"] is False
    payload = json.load(open(res["payload_path"], encoding="utf-8"))
    assert payload["channel"] == "#general"
    assert payload["text"].startswith("Deploy")
    assert payload["blocks"][0]["type"] == "section"
    assert os.path.isfile(res["preview_path"])


def test_slack_post_without_token_stays_honest(no_tokens):
    res = tools.tool_slack_api("post", "#general", "salom")
    assert res["success"] is False
    assert res["configured"] is False


def test_figma_local_spec_has_frames_and_tokens(no_tokens, tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    res = tools.tool_figma_sync("", "Login sahifasi 1440x900, ko'k va oq ranglar", mode="local")

    assert res["success"] is True
    assert res["mode"] == "local_spec"
    assert res["synced"] is False
    assert res["preview_ok"] is True
    assert os.path.isfile(res["preview_path"])
    assert os.path.getsize(res["preview_path"]) > 10_000
    assert res["frames"] >= 1
    assert res["elements"] >= 5
    assert len(res["svg_paths"]) >= 1
    assert all(os.path.isfile(path) and os.path.getsize(path) > 200 for path in res["svg_paths"])
    assert os.path.isfile(res["html_path"])
    spec = json.load(open(res["spec_path"], encoding="utf-8"))
    frame = spec["frames"][0]
    assert (frame["width"], frame["height"]) == (1440, 900)
    assert frame["elements"], "elementlar bo'sh bo'lmasin"
    for element in frame["elements"]:
        assert {"type", "x", "y", "width", "height"} <= set(element)
        assert isinstance(element["x"], (int, float)) and isinstance(element["y"], (int, float))
    assert any(element.get("fill") for element in frame["elements"])
    assert {"colors", "spacing", "radius", "typography"} <= set(spec["tokens"])
    assert spec["synced"] is False


def test_figma_single_accent_color_is_preserved(tmp_path, monkeypatch):
    """Bitta rang berilsa ("yashil aksent") u yo'qolmasin: avval standart ko'k
    palitra bilan almashtirilardi va foydalanuvchi rangi e'tiborsiz qolardi."""
    monkeypatch.setattr(tools, "_agent_out_dir", lambda agent: str(tmp_path))
    res = tools.tool_figma_sync(
        "", "dashboard 1440x900, to'q fon, yashil aksent, sidebar va chart", mode="local"
    )
    assert res["success"] is True
    spec = json.load(open(res["spec_path"], encoding="utf-8"))
    assert spec["tokens"]["colors"]["primary"] == "#16A34A"


def test_figma_api_mode_without_token_is_needs_config(no_tokens):
    res = tools.tool_figma_sync("", "Login dizayn")
    assert res["success"] is False
    assert res.get("status") == "needs_config"
    assert "local" in (res.get("hint") or "")
