"""Yakuniy PASS dalil darvozasi uchun regressiya testlari.

Bu testlar tuzatishdan OLDIN yiqilardi: agent o'z VERDICT matniga ishonib
PASS olardi, fayl yo'q/eskisi bor bo'lsa ham.
"""
import hashlib
import json
import os
import struct
import time

import pytest
from PIL import Image

import evidence_gate


def _png(path, width=1280, height=720):
    img = Image.new("RGB", (width, height))
    px = img.load()
    for y in range(height):
        for x in range(0, width, 8):
            color = (x % 256, y % 256, (x + y) % 256)
            for dx in range(8):
                if x + dx < width:
                    px[x + dx, y] = color
    img.save(path, "PNG")
    return path


def _glb(path):
    doc = {
        "asset": {"version": "2.0"},
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "materials": [{"name": "metal"}],
        "accessors": [
            {"count": 3, "type": "VEC3", "componentType": 5126},
            {"count": 3, "type": "SCALAR", "componentType": 5123},
        ],
    }
    json_chunk = json.dumps(doc).encode("utf-8")
    # tools.check_goal 1 KB dan kichik modelni rad etadi — haqiqiy GLB ham
    # shundan katta bo'ladi, shuning uchun test faylini shunga mos qilamiz.
    json_chunk += b" " * max(1200 - len(json_chunk), (4 - len(json_chunk) % 4) % 4)
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    bin_chunk = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0) + struct.pack("<3H", 0, 1, 2)
    bin_chunk += b"\0" * ((4 - len(bin_chunk) % 4) % 4)
    total = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)
    with open(path, "wb") as fh:
        fh.write(b"glTF" + struct.pack("<II", 2, total))
        fh.write(struct.pack("<I", len(json_chunk)) + b"JSON" + json_chunk)
        fh.write(struct.pack("<I", len(bin_chunk)) + b"BIN\0" + bin_chunk)
    return path


@pytest.fixture
def task_ws(tmp_path):
    ws = tmp_path / "sculptor"
    ws.mkdir()
    return ws


def _finalize(ws, claim="PASS", evidence=None, goal="3D model yarat: robot"):
    return evidence_gate.finalize_task("task_gate_01", claim, evidence or {}, goal, str(ws))


def test_agent_claim_without_artifacts_is_not_pass(task_ws):
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    result = _finalize(task_ws, evidence={"evidence": "Humanoid robot rendered, GLB 201808 bytes, 60 meshes"})
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "render" in result["evidence"] and "model" in result["evidence"]


def test_text_evidence_does_not_mistake_render_png_for_model(task_ws):
    """Matnda PNG avval, GLB keyin tilga olinishi modelni PNG qilib qo'ymasin."""
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    _png(task_ws / "render_snapshot.png")
    _glb(task_ws / "birdhouse.glb")
    text = (
        "Render: render_snapshot.png (1920x1080). "
        "GLB model: birdhouse.glb (2724 triangles, 55 meshes). VERDICT: PASS"
    )
    result = _finalize(task_ws, evidence=text)
    assert result["status"] == "PASS", result
    dest = task_ws / "evidence" / "task_gate_01"
    assert (dest / "model.glb").is_file()
    assert not (dest / "model.png").exists()
    report = json.loads((dest / "report.json").read_text(encoding="utf-8"))
    assert report["artifacts"]["model"]["source"].endswith(".glb")
    assert report["model_validation"]["triangles"] >= 1


def test_browser_screenshot_url_is_not_treated_as_disk_artifact(task_ws):
    """Brauzer skrinshoti URL bo'ladi; uni 3D render fayli deb tekshirish xato."""
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    result = _finalize(
        task_ws,
        goal="Saytga kirib skrinshot ol",
        evidence={
            "screenshot": "https://example.com/shot.png",
            "target_url": "https://example.com",
            "evidence": "Skrinshot olindi",
        },
    )
    assert result["status"] != "NEEDS_INSPECTION", result
    assert "render:" not in result["evidence"]


def test_verified_render_and_glb_pass_and_copy_fresh_evidence(task_ws):
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    render = _png(task_ws / "robot.png")
    model = _glb(task_ws / "robot.glb")
    result = _finalize(task_ws, evidence={"render": str(render), "model": str(model), "evidence": "robot tayyor"})
    assert result["status"] == "PASS", result
    dest = task_ws / "evidence" / "task_gate_01"
    assert (dest / "render.png").is_file()
    assert (dest / "model.glb").is_file()
    report = json.loads((dest / "report.json").read_text(encoding="utf-8"))
    assert report["verdict"] == "PASS"
    assert report["artifacts"]["model"]["size"] == os.path.getsize(model)
    assert report["model_validation"]["triangles"] >= 1
    assert hashlib.sha256(model.read_bytes()).hexdigest() == report["artifacts"]["model"]["sha256"]
    assert "sha256" in result["evidence"]


def test_history_artifact_is_rejected_as_current_evidence(task_ws):
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    render = _png(task_ws / "robot.png")
    old = task_ws / "history" / "old_task"
    old.mkdir(parents=True)
    model = _glb(old / "robot.glb")
    result = _finalize(task_ws, evidence={"render": str(render), "model": str(model)})
    assert result["status"] == "NEEDS_INSPECTION"
    assert "history" in result["evidence"]


def test_fixture_hash_is_blacklisted(task_ws):
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    render = _png(task_ws / "robot.png")
    model = _glb(task_ws / "robot.glb")
    fixture_dir = task_ws / "evidence"
    fixture_dir.mkdir(exist_ok=True)
    (fixture_dir / ".fixture_hashes").write_text(
        hashlib.sha256(render.read_bytes()).hexdigest() + "\n", encoding="utf-8"
    )
    result = _finalize(task_ws, evidence={"render": str(render), "model": str(model)})
    assert result["status"] == "NEEDS_INSPECTION"
    assert "fixturasi" in result["evidence"]


def test_stale_artifact_from_before_task_start_is_rejected(task_ws):
    render = _png(task_ws / "old_cube.png")
    stale_ns = time.time_ns() - 30_000_000_000
    os.utime(render, ns=(stale_ns, stale_ns))
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    model = _glb(task_ws / "robot.glb")
    result = _finalize(task_ws, evidence={"render": str(render), "model": str(model)})
    assert result["status"] == "NEEDS_INSPECTION"
    assert "oldin" in result["evidence"]


def test_needs_inspection_never_becomes_pass(task_ws):
    result = _finalize(task_ws, claim="NEEDS_INSPECTION", evidence="qo'shimcha tekshiruv kerak")
    assert result["status"] == "NEEDS_INSPECTION"
    assert result["status"] != "PASS"


def test_path_traversal_evidence_is_rejected(task_ws):
    outside = task_ws.parent / "secret.png"
    _png(outside)
    evidence_gate.mark_task_start("task_gate_01", str(task_ws))
    model = _glb(task_ws / "robot.glb")
    result = _finalize(task_ws, evidence={"render": str(outside), "model": str(model)})
    assert result["status"] == "NEEDS_INSPECTION"


def test_invalid_task_id_rejected(task_ws):
    with pytest.raises(ValueError):
        evidence_gate.finalize_task("../../bad", "PASS", {}, "3d model", str(task_ws))


def test_scout_text_only_pass_is_rejected(tmp_path):
    """Scout matn-only PASS berolmasin: skrinshot majburiy."""
    ws = tmp_path / "scout"
    ws.mkdir()
    evidence_gate.mark_task_start("task_scout_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_scout_01", "PASS", {"evidence": "DuckDuckGo natijalari topildi"},
        "Qidiruv: OpenCode arxitekturasi", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "skrinshot" in result["evidence"]


def test_scout_screenshot_is_copied_as_evidence(tmp_path):
    ws = tmp_path / "scout"
    ws.mkdir()
    _png(ws / "opencode_search.png")
    evidence_gate.mark_task_start("task_scout_02", str(ws))
    result = evidence_gate.finalize_task(
        "task_scout_02", "PASS",
        {"screenshot": "opencode_search.png", "evidence": "natija topildi"},
        "Qidiruv: OpenCode arxitekturasi", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_scout_02" / "render.png").is_file()


def test_inst_figma_screenshot_is_copied_as_evidence(tmp_path):
    """Figma instrumenti ham vizual natija: preview evidence/ ga nusxalanadi."""
    ws = tmp_path / "inst_figma"
    ws.mkdir()
    _png(ws / "inst_figma_preview.png", 1440, 900)
    evidence_gate.mark_task_start("task_figma_01", str(ws))
    result = evidence_gate.finalize_task(
        "task_figma_01", "PASS",
        {"screenshot": "inst_figma_preview.png", "evidence": "lokal SVG dizayn"},
        "Fintech dashboard 1440x900, sidebar va chart", str(ws),
    )
    assert result["status"] == "PASS", result
    assert (ws / "evidence" / "task_figma_01" / "render.png").is_file()


def test_inst_figma_without_preview_is_not_pass(tmp_path):
    ws = tmp_path / "inst_figma"
    ws.mkdir()
    evidence_gate.mark_task_start("task_figma_02", str(ws))
    result = evidence_gate.finalize_task(
        "task_figma_02", "PASS", {"evidence": "spec yaratildi"},
        "Fintech dashboard 1440x900", str(ws),
    )
    assert result["status"] == "NEEDS_INSPECTION", result
    assert "skrinshot" in result["evidence"]


def test_audit_summary_classifies_without_rewriting():
    """Audit faqat hisobot beradi: tekshirilgan, eski hodisa va noma'lum yozuvlar."""
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "scripts" / "audit_evidence.py"
    spec = importlib.util.spec_from_file_location("audit_evidence_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    report = module.summarize([
        {"task_id": "task_ok", "evidence": "PASS: dalil mustaqil tekshirildi", "created_at": "x"},
        {"task_id": "task_c444c18b", "evidence": "PASS: 201808 B", "created_at": "x"},
        {"task_id": "task_old", "evidence": "PASS: matn", "created_at": "x"},
    ])
    assert (report["total"], report["verified"], report["unverified"]) == (3, 1, 2)
    assert report["incident"] is True
    kinds = {item["task_id"]: item["kind"] for item in report["tasks"]}
    assert kinds["task_ok"] == "verified"
    assert kinds["task_c444c18b"] == "incident"
    assert kinds["task_old"] == "unverified"
