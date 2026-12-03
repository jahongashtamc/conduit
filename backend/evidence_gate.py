"""Markaziy dalil darvozasi.

Agent o'zining ``VERDICT: PASS`` matniga ishonib yakuniy holat yozilishi
soxta PASS ga olib kelardi (task_c444c18b). Bu modul yakuniy PASS ni faqat
diskdagi, joriy vazifaga tegishli, tekshirilgan artefaktlar bilan tasdiqlaydi.
Barcha yakuniy PASS yozuvlari shu yerning ``finalize_task`` funksiyasidan
o'tishi shart.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import time
import uuid
from typing import Any, Dict, List, Optional

import app_adapter

TASK_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
THREE_D_MARKERS = (
    "3d", "blender", "glb", "gltf", "render", "mesh",
    "sahna", "scene", "model", "modellash", "modellash",
)
FAIL_MARKERS = (
    "xato", "error", "failed", "bajarilmadi", "topilmadi",
    "not found", " blockade", "bloklandi", "no model",
)
MODEL_KEYS = ("model", "glb", "model_path", "glb_path", "output_model")
RENDER_KEYS = ("render", "blender_render", "render_path", "screenshot", "render_snapshot")
MODEL_EXTS = (".glb", ".gltf", ".fbx", ".obj", ".stl", ".blend")
RENDER_EXTS = (".png", ".jpg", ".jpeg", ".webp")

LOGGER = logging.getLogger("conduit.evidence_gate")


def _workspace(workspace: str) -> str:
    if not workspace or not os.path.isdir(workspace):
        raise ValueError(f"Dalil darvozasi: workspace papkasi topilmadi: {workspace}")
    return os.path.abspath(workspace)


def _evidence_dir(workspace: str, task_id: str) -> str:
    if not TASK_ID_RE.match(task_id or ""):
        raise ValueError(f"Dalil darvozasi: noto'g'ri vazifa ID: {task_id!r}")
    return os.path.join(_workspace(workspace), "evidence", task_id)


def mark_task_start(task_id: str, workspace: str) -> str:
    """Vazifa boshlanishining server tomonidan yozilgan belgisi.

    Soat/fayl vaqti farqiga tayanmaslik uchun ``time.time_ns`` va
    ``st_mtime_ns`` ishlatiladi; DB dagi ISO matn parsed qilinmaydi.
    """
    dest = _evidence_dir(workspace, task_id)
    os.makedirs(dest, exist_ok=True)
    marker = os.path.join(dest, ".start")
    payload = {
        "task_id": task_id,
        "started_ns": time.time_ns(),
        "nonce": uuid.uuid4().hex,
    }
    with open(marker, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
    return marker


def _start_ns(task_id: str, workspace: str) -> Optional[int]:
    marker = os.path.join(_evidence_dir(workspace, task_id), ".start")
    try:
        with open(marker, "r", encoding="utf-8") as fh:
            value = int(json.load(fh)["started_ns"])
        return value
    except (OSError, ValueError, KeyError, TypeError):
        return None


def task_start_ns(task_id: str, workspace: str) -> Optional[int]:
    """Boshqa modullar uchun ochiq marker o'qish interfeysi."""
    try:
        return _start_ns(task_id, workspace)
    except (ValueError, OSError):
        return None


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fixture_hashes(workspace: str) -> set:
    """Testlar yaratgan SUN'iy artefaktlar hashlari — PASS bo'la olmaydi."""
    hashes = set()
    raw = os.environ.get("CONDUIT_TEST_FIXTURE_HASHES", "")
    hashes.update(h.strip().lower() for h in raw.split(",") if h.strip())
    fixture_file = os.path.join(_workspace(workspace), "evidence", ".fixture_hashes")
    try:
        with open(fixture_file, "r", encoding="utf-8") as fh:
            for line in fh:
                value = line.strip().lower()
                if value:
                    hashes.add(value)
    except OSError as exc:
        LOGGER.debug("fixture hash fayli o'qilmadi (%s): %s", fixture_file, exc)
    return hashes


def _resolve_artifact(path: object, workspace: str, task_id: str) -> str:
    if not isinstance(path, str) or not path.strip():
        raise ValueError("Dalil yo'li ko'rsatilmagan.")
    candidate = path.strip().replace("\\", "/")
    if candidate.startswith(("http://", "https://", "data:")):
        raise ValueError("3D dalil uchun URL emas, diskdagi fayl kerak.")
    ws = _workspace(workspace)
    # Agentlar ko'pincha faqat fayl nomini yozadi — workspace ichidan qidiramiz.
    if os.path.isabs(candidate):
        resolved = os.path.realpath(candidate)
    else:
        resolved = os.path.realpath(os.path.join(ws, os.path.basename(candidate)))
    base = os.path.realpath(ws)
    if os.path.commonpath((base, resolved)) != base:
        raise ValueError(f"Dalil workspace tashqarisida: {candidate}")
    rel = os.path.relpath(resolved, base).replace("\\", "/")
    if rel.startswith("history/") or "/history/" in rel:
        raise ValueError(f"Eski history/ artefakti joriy dalil bo'la olmaydi: {rel}")
    if not os.path.isfile(resolved):
        raise ValueError(f"Dalil fayli topilmadi: {rel}")
    parts = os.path.relpath(resolved, base).split(os.sep)
    cursor = base
    for part in parts:
        cursor = os.path.join(cursor, part)
        if os.path.islink(cursor):
            raise ValueError(f"Symlink dalil rad etildi: {rel}")
    return resolved


def _candidate_paths(evidence: Any, keys: tuple, extensions: tuple) -> List[str]:
    result: List[str] = []

    def keep(value: str) -> bool:
        return os.path.splitext(value.split("?", 1)[0].split("#", 1)[0])[1].lower() in extensions

    if isinstance(evidence, dict):
        for key in keys:
            value = evidence.get(key)
            if isinstance(value, str) and value.strip() and keep(value):
                result.append(value.strip())
            elif isinstance(value, (list, tuple)):
                result.extend(str(v) for v in value if str(v).strip() and keep(str(v)))
    if isinstance(evidence, str):
        # Matndan faqat shu turdagi fayllarni ajratamiz: render matni ichidagi
        # PNG model deb qabul qilinmasligi kerak (aynan shu xato PASS bergan).
        for match in re.findall(r"[A-Za-z0-9_.\-]+\.(?:[A-Za-z0-9]+)", evidence):
            if keep(match):
                result.append(match)
    # Takrorlarni olib tashlaymiz, tartib saqlanadi.
    return list(dict.fromkeys(result))


def _is_3d(goal: str, evidence: Any) -> bool:
    text = (goal or "").lower()
    if isinstance(evidence, dict):
        text += " " + " ".join(str(k) for k in evidence)
    return any(marker in text for marker in THREE_D_MARKERS)


def _claims_failure(claim: str) -> bool:
    text = (claim or "").lower()
    return any(marker in text for marker in FAIL_MARKERS)


def _check_goal(goal: str, evidence: dict, started_ns: Optional[int]) -> dict:
    """Mavjud tools.check_goal evaluatorini marker vaqti bilan chaqiradi."""
    import tools

    env_key = "CONDUIT_TASK_STARTED_AT"
    previous = os.environ.get(env_key)
    if started_ns is not None:
        os.environ[env_key] = str(started_ns / 1_000_000_000)
    try:
        return tools.tool_check_goal(goal, json.dumps(evidence))
    finally:
        if previous is None:
            os.environ.pop(env_key, None)
        else:
            os.environ[env_key] = previous


def finalize_task(task_id: str, claim: str, evidence: Any, goal: str, workspace: str) -> Dict[str, Any]:
    """Yakuniy PASS/FAIL/NEEDS_INSPECTION hukmini qaytaradi.

    Hech qachon artefakt yaratmaydi: faqat mavjud fayllarni o'qiydi, tekshiradi
    va tasdiqlangan nusxalarini ``evidence/<task_id>/`` ga nusxalaydi.
    """
    normalized = (claim or "FAIL").strip().upper()
    if normalized.startswith("NEEDS_INSPECTION"):
        return {
            "status": "NEEDS_INSPECTION",
            "evidence": "NEEDS_INSPECTION: agent qo'shimcha tekshiruv talab qildi.",
            "report": {"task_id": task_id, "claim": claim, "verdict": "NEEDS_INSPECTION"},
        }
    is_pass = normalized == "PASS" or normalized.startswith(("PASS:", "PASS "))
    if not is_pass or _claims_failure(claim):
        return {
            "status": "FAIL",
            "evidence": f"FAIL: {str(evidence or claim)[:300]}",
            "report": {"task_id": task_id, "claim": claim, "verdict": "FAIL"},
        }

    ws = _workspace(workspace)
    dest = _evidence_dir(ws, task_id)
    started = _start_ns(task_id, ws)
    fixture_hashes = _fixture_hashes(ws)
    issues: List[str] = []
    checks: List[str] = []
    report: Dict[str, Any] = {
        "task_id": task_id,
        "claim": claim,
        "goal": goal,
        "checked_at_ns": time.time_ns(),
        "started_ns": started,
        "marker_found": started is not None,
        "workspace": os.path.relpath(ws, os.path.dirname(ws)).replace("\\", "/"),
        "checks": checks,
        "issues": issues,
    }
    need_3d = _is_3d(goal or "", evidence)
    os.makedirs(dest, exist_ok=True)
    copied: Dict[str, Dict[str, Any]] = {}

    def inspect(kind: str, keys: tuple, extensions: tuple) -> Optional[str]:
        chosen: Optional[str] = None
        for raw in _candidate_paths(evidence, keys, extensions):
            try:
                path = _resolve_artifact(raw, ws, task_id)
            except ValueError as exc:
                issues.append(f"{kind}: {exc}")
                continue
            if os.path.splitext(path)[1].lower() not in extensions:
                issues.append(f"{kind}: noto'g'ri fayl turi: {os.path.basename(path)}")
                continue
            digest = _sha256(path)
            if digest in fixture_hashes:
                issues.append(f"{kind}: test fixturasi hash'i rad etildi ({digest[:12]}).")
                continue
            if started is not None and os.stat(path).st_mtime_ns < started - 2_000_000_000:
                issues.append(f"{kind}: fayl vazifa boshlanishidan oldin yaratilgan.")
                continue
            chosen = path
            copied[kind] = {
                "source": os.path.relpath(path, ws).replace("\\", "/"),
                "size": os.path.getsize(path),
                "sha256": digest,
                "mtime_ns": os.stat(path).st_mtime_ns,
            }
            checks.append(f"{kind}: fayl mavjud, yangi, workspace ichida, hash hisoblandi.")
            break
        return chosen

    agent_name = os.path.basename(os.path.normpath(ws))
    # Scout har doim ko'rinadigan natija (skrinshot) qoldirishi shart. Aks
    # holda matn-only "PASS" haqiqiy brauzer ishini isbotlamaydi. Skill testi
    # esa brauzer ochmaydi, shuning uchun bu talabdan ozod.
    is_skill_test = (task_id or "").startswith("skilltest_")
    need_visual = need_3d or (agent_name in {"scout", "inst_figma", "designer"} and not is_skill_test)

    # 3D bo'lmagan boshqa agentlarda `screenshot` ko'pincha URL bo'ladi; uni
    # disk artefakti deb tekshirish noto'g'ri NEEDS_INSPECTION beradi.
    render = inspect("render", RENDER_KEYS, RENDER_EXTS) if need_visual else None
    model = inspect("model", MODEL_KEYS, MODEL_EXTS) if need_3d else None
    if need_visual:
        if started is None:
            issues.append(f"{agent_name} dalili uchun vazifa boshlanish belgisi (.start) topilmadi.")
        if not render:
            if need_3d:
                issues.append("3D vazifa uchun haqiqiy render (PNG) dalili topilmadi.")
            else:
                issues.append(f"{agent_name} vazifasi uchun haqiqiy skrinshot (PNG/JPG) topilmadi.")
        if render:
            render_check = app_adapter.validate_render_image(render)
            report["render_validation"] = render_check
            if not render_check.get("valid"):
                issues.extend(f"render: {x}" for x in render_check.get("issues", []))
    if need_3d:
        if not model:
            issues.append("3D vazifa uchun haqiqiy model (GLB) dalili topilmadi.")
        if model:
            model_check = app_adapter.inspect_model_file(model)
            report["model_validation"] = model_check
            if model.lower().endswith((".glb", ".gltf")):
                if int(model_check.get("triangles") or 0) <= 0:
                    issues.append(f"model: poligon yo'q: {model_check.get('error') or model_check}")
            else:
                issues.append("model: GLB/GLTF eksporti talab qilinadi.")
            if model_check.get("error"):
                issues.append(f"model: o'qilmadi: {model_check['error']}")
    for kind, path in (("render", render), ("model", model)):
        if path:
            ext = os.path.splitext(path)[1].lower() or ".png"
            shutil.copy2(path, os.path.join(dest, f"{kind}{ext}"))

    goal_check_evidence = dict(evidence) if isinstance(evidence, dict) else {"evidence": str(evidence)}
    goal_check_evidence["captured_at"] = time.time()
    for kind, path in (("render", render), ("model", model)):
        if path:
            goal_check_evidence[kind] = os.path.join(dest, f"{kind}{os.path.splitext(path)[1]}")
            if kind == "render":
                goal_check_evidence["screenshot"] = goal_check_evidence[kind]
    goal_check = _check_goal(goal or "", goal_check_evidence, started)
    report["goal_check"] = goal_check
    if goal_check.get("verdict") == "FAIL":
        issues.append("check_goal: " + " | ".join(str(x) for x in (goal_check.get("issues") or [])[:2]))
    elif goal_check.get("verdict") != "PASS":
        issues.append(f"check_goal: {goal_check.get('verdict')} (dalil yetarli emas).")

    report["artifacts"] = copied
    report["verdict"] = "PASS" if not issues else "NEEDS_INSPECTION"
    with open(os.path.join(dest, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2, default=str)

    if issues:
        return {
            "status": "NEEDS_INSPECTION",
            "evidence": f"NEEDS_INSPECTION: dalil tasdiqlanmadi: {'; '.join(issues[:3])[:400]}",
            "report": report,
        }

    parts = [f"PASS: dalil mustaqil tekshirildi (workspaces/{os.path.basename(ws)}/evidence/{task_id}/)."]
    for kind, data in copied.items():
        if kind == "render":
            validation = report.get("render_validation") or {}
            parts.append(
                f"render {data['size']} B, {validation.get('width')}x{validation.get('height')}, "
                f"sha256 {data['sha256'][:12]}"
            )
        else:
            validation = report.get("model_validation") or {}
            parts.append(
                f"model {data['size']} B, {validation.get('meshes')}mesh/{validation.get('triangles')}poligon, "
                f"sha256 {data['sha256'][:12]}"
            )
    return {"status": "PASS", "evidence": " ".join(parts), "report": report}
