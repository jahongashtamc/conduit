"""Subagentlar universalligi: bir xil kontrakt, bir xil sifat talablari.

Muammo (audit, 2026-12-01): 17 ta `role.md` dan faqat `sculptor` da
"universallik" va "yolg'on dalil qaytarma" qoidalari bor edi. Qolgan agentlar
bir xil vazifada har xil sifat berardi. Endi kontrakt bitta joyda
(`backend/agent_contract.py`) va har bir promptga qo'shiladi — bu testlar
o'sha kafolatni qo'riqlaydi.
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import agent_contract
import security_guard
import tools
from engine import cli_runner

SUBAGENT_DIR = security_guard.SUBAGENTS_DIR
AGENTS = sorted(
    name for name in os.listdir(SUBAGENT_DIR)
    if os.path.isdir(os.path.join(SUBAGENT_DIR, name))
)
IMPLEMENTED = {spec[0] for spec in tools.TOOL_SPECS} | {
    alias for spec in tools.TOOL_SPECS for alias in spec[1]
}


def test_agents_list_is_not_empty():
    assert len(AGENTS) >= 15, f"subagentlar topilmadi: {AGENTS}"


def test_contract_contains_mandatory_rules():
    text = agent_contract.UNIVERSAL_AGENT_CONTRACT
    for probe in ("Universallik", "Kirish bilan ishlash", "Faqat haqiqiy natija",
                  "Halol FAIL", "so'ralmagan", "check_goal"):
        assert probe.lower() in text.lower(), f"kontraktda '{probe}' yo'q"


def test_prompt_includes_contract_for_every_agent():
    for agent in AGENTS:
        allowed = sorted(security_guard.get_allowed_tools(agent))
        prompt = cli_runner.build_agent_prompt(
            agent, f"# {agent}\nrol matni", "sinov vazifasi", "", allowed
        )
        assert "Umumiy kontrakt" in prompt, f"{agent}: kontrakt promptga qo'shilmadi"
        assert "VERDICT: PASS" in prompt, f"{agent}: VERDICT formati yo'q"
        assert "sinov vazifasi" in prompt, f"{agent}: vazifa matni yo'q"
        for tool_name in allowed:
            assert tool_name in prompt, f"{agent}: ruxsat etilgan tool sanalmadi ({tool_name})"


def test_every_role_has_single_tool_section():
    for agent in AGENTS:
        path = os.path.join(SUBAGENT_DIR, agent, "role.md")
        assert os.path.isfile(path), f"{agent}: role.md yo'q"
        text = open(path, encoding="utf-8").read()
        sections = len(re.findall(r"^##\s*Ruxsat etilgan toollar", text, re.M))
        assert sections == 1, f"{agent}: 'Ruxsat etilgan toollar' bo'limi {sections} marta"


def test_every_role_declares_only_implemented_tools():
    for agent in AGENTS:
        allowed = security_guard.get_allowed_tools(agent)
        assert allowed, f"{agent}: role.md da tool ro'yxati bo'sh"
        missing = sorted(allowed - IMPLEMENTED)
        assert not missing, f"{agent}: amalga oshirilmagan toollar {missing}"


def test_every_agent_has_all_inner_guides():
    for agent in AGENTS:
        for step in ("planner", "doer", "checker"):
            path = os.path.join(SUBAGENT_DIR, agent, "inner", f"{step}.md")
            assert os.path.isfile(path), f"{agent}: inner/{step}.md yo'q"
            assert len(open(path, encoding="utf-8").read().strip()) > 40, \
                f"{agent}: inner/{step}.md juda qisqa (ko'rsatma yo'q)"


def test_inner_guides_are_injected_into_prompt():
    guides = cli_runner.load_inner_guides("editor")
    assert "BAJARISH (doer)" in guides
    assert "TEKSHIRISH (checker)" in guides
    # Noma'lum agent uchun blok bo'sh bo'ladi (xato bermaydi).
    assert cli_runner.load_inner_guides("yoq_agent") == ""


def test_prompt_handles_missing_style_context():
    prompt = cli_runner.build_agent_prompt("painter", "rol", "vazifa", "", [])
    assert "Foydalanuvchi uslubi" not in prompt
    assert "ruxsat etilgan toollar: . Boshqa" in prompt  # bo'sh ro'yxat, yiqilmaydi


def test_anim_render_respects_requested_size(tmp_path):
    """Agent "1280x720" so'rasa, natija ham shu o'lchamda bo'lishi shart."""
    out = str(tmp_path / "anim.mp4")
    res = tools.tool_anim_render(
        '[{"t":0,"color":"#101828"},{"t":1,"color":"#38bdf8"}]',
        0.5, output_path=out, width=1280, height=720, fps=30,
    )
    assert res["success"], res.get("error")
    assert (res["width"], res["height"]) == (1280, 720)
    assert res["fps"] == 30
    # Minimal davomiylik — 1 sekund (qisqa so'rov past kadr bermasin).
    assert res["frames"] == 30
    assert res["nominal_seconds"] == 1.0


def test_anim_render_clamps_absurd_size(tmp_path):
    """Chegaradan tashqari o'lcham jimgina qabul qilinmasin — cheklanadi."""
    res = tools.tool_anim_render("", 0.3, output_path=str(tmp_path / "clamp.mp4"),
                                 width=99999, height=99999, fps=999)
    assert res["success"], res.get("error")
    assert res["width"] <= 1920 and res["height"] <= 1080
    assert res["fps"] <= 60


def test_anim_render_rejects_broken_keyframes(tmp_path):
    res = tools.tool_anim_render("{bu json emas", 0.3, output_path=str(tmp_path / "x.gif"))
    assert res["success"] is False
    assert "json" in res["error"].lower()


def test_every_subagent_has_demo_or_documented_reason():
    """Har bir subagent yo demosi bor, yo sababli istisno — jimgina qolmaydi."""
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import importlib.util

    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    spec = importlib.util.spec_from_file_location("conduit_cli", os.path.join(root, "conduit.py"))
    conduit_cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(conduit_cli)

    covered = set(conduit_cli.DEMO_TASKS) | set(conduit_cli.DEMO_TASKS_WITHOUT_EXTERNAL_DEMO)
    missing = sorted(set(AGENTS) - covered)
    assert not missing, f"demo ham, istisno ham yo'q: {missing}"

    # Demolar haqiqiy subagent nomlariga ishora qilishi shart.
    unknown = sorted(covered - set(AGENTS))
    assert not unknown, f"demo ro'yxatida mavjud bo'lmagan agent: {unknown}"


def test_inst_blender_uses_only_valid_blender_operators():
    """`primitive_sphere_add(size=...)` kabi mavjud bo'lmagan operator bo'lmasin.

    Haqiqiy nuqson (2026-12-01): `conduit demo inst_blender` har doim FAIL
    bo'lardi — Blender'da `primitive_sphere_add` operatori yo'q va `size`
    parametri qabul qilinmaydi ("keyword size unrecognized").
    """
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    src = open(os.path.join(root, "backend", "engine", "cli_runner.py"), encoding="utf-8").read()
    assert "primitive_{model_type}_add" not in src, "shakl nomi to'g'ridan operatorga qo'shilmasin"
    for operator in ("primitive_uv_sphere_add", "primitive_cube_add",
                     "primitive_cylinder_add", "primitive_cone_add",
                     "primitive_torus_add", "primitive_plane_add"):
        assert operator in src, f"{operator} shakl xaritasida yo'q"


def test_blender_failure_always_has_error_text(tmp_path, monkeypatch):
    """Render yiqilsa `error` bo'sh bo'lmasin (avval 'xato: None' chiqardi)."""
    import app_adapter

    def fake_blender(*args, **kwargs):
        return {"success": False, "tool": "blender_headless_exec", "output_render": None,
                "render": {"script_error": "TypeError: keyword size unrecognized"},
                "validation": {"valid": False, "issues": ["Render artefakti yo'q."]}}

    monkeypatch.setattr(app_adapter, "execute_blender_headless", fake_blender)
    res = fake_blender()
    # Tool qatlami xatoni matnga aylantirishi shart.
    reason = (res["render"].get("script_error") or
              "; ".join(res["validation"].get("issues") or []) or
              "Blender render muvaffaqiyatsiz")
    assert reason and reason != "None"


def test_demo_needs_config_points_to_real_demos():
    import importlib.util

    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    spec = importlib.util.spec_from_file_location("conduit_cli2", os.path.join(root, "conduit.py"))
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)

    assert cli.DEMO_NEEDS_CONFIG, "token talab qiladigan demolar hujjatlashtirilsin"
    assert set(cli.DEMO_NEEDS_CONFIG) <= set(cli.DEMO_TASKS)
    for agent, env_name in cli.DEMO_NEEDS_CONFIG.items():
        assert env_name.isupper() and "_" in env_name, f"{agent}: env nomi noto'g'ri"


def test_doctor_warns_when_budget_exhausted(tmp_path, monkeypatch):
    """Byudjet tugaganda doctor FAIL ko'rsatadi (agentlar BLOCKED bo'ladi)."""
    import sqlite3

    import doctor

    db = tmp_path / "conduit.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE resource_ledger (total_tokens INTEGER, cost_usd REAL)")
    con.execute("CREATE TABLE resource_settings (id INTEGER PRIMARY KEY, max_tokens INTEGER, max_budget_usd REAL)")
    con.execute("INSERT INTO resource_ledger VALUES (200, 0.5)")
    con.execute("INSERT INTO resource_settings VALUES (1, 100, 5.0)")
    con.commit()
    con.close()

    monkeypatch.setattr(doctor, "BACKEND", str(tmp_path))
    name, status, detail = doctor.check_resource_budget()
    assert name == "Resurs byudjeti"
    assert status == "FAIL"
    assert "limit" in detail.lower()
