import hashlib
import json
import logging
import os
import re
import shutil
import time
import uuid
from pathlib import Path

LOGGER = logging.getLogger("conduit.workspace")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WORKSPACES_ROOT = os.path.join(BASE_DIR, "workspaces")
os.makedirs(WORKSPACES_ROOT, exist_ok=True)

class SecurityViolation(Exception):
    """Xavfsizlik chegarasini buzishga urinishda chaqiriladi."""
    pass

TOOLS_TEMPLATE = os.path.join(BASE_DIR, "backend", "tools.py")
TOOLS_STUB = os.path.join(BASE_DIR, "backend", "tools_stub.py")


AGENT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _safe_agent_id(agent_id: str) -> str:
    clean = (agent_id or "").strip().lower()
    if not AGENT_ID_RE.match(clean):
        raise SecurityViolation(f"Noto'g'ri agent ID: {agent_id!r}")
    return clean


def get_agent_workspace(agent_id: str) -> str:
    """Subagent uchun izolyatsiyalangan workspace papkasi yo'lini qaytaradi va mavjudligini ta'minlaydi.

    Papka yaratilganda backend/tools_stub.py nusxalanadi (kod duplikatsiyasi yo'q)
    va bo'sh workspace MCP konfiguratsiyasi yoziladi — Conduit ichidagi agentlar
    global MCP serverlarni yuklamaydi, foydalanuvchi sozlamasiga tegilmaydi.
    """
    clean_id = _safe_agent_id(agent_id)
    ws_path = os.path.abspath(os.path.join(WORKSPACES_ROOT, clean_id))
    os.makedirs(ws_path, exist_ok=True)
    # Workspace'ga to'liq tools.py nusxasi emas, STUB yoziladi — kod duplikatsiyasini
    # yo'qotish uchun (ilgari 19 nusxa bo'lgan). Stub master'ni ishga tushiradi.
    dest_tools = os.path.join(ws_path, "tools.py")
    stub_src = TOOLS_STUB if os.path.exists(TOOLS_STUB) else TOOLS_TEMPLATE
    if os.path.exists(stub_src):
        try:
            existing = os.path.getmtime(dest_tools) if os.path.exists(dest_tools) else 0
            source_mtime = os.path.getmtime(stub_src)
            if source_mtime > existing:
                shutil.copyfile(stub_src, dest_tools)
        except OSError as exc:
            LOGGER.error("Workspace tools.py nusxalanmadi (%s): %s", dest_tools, exc)
    # MCP'siz rejim: faqat shu workspace uchun bo'sh konfiguratsiya.
    mcp_dir = os.path.join(ws_path, ".agents")
    os.makedirs(mcp_dir, exist_ok=True)
    mcp_path = os.path.join(mcp_dir, "mcp_config.json")
    try:
        with open(mcp_path, "w", encoding="utf-8") as fh:
            json.dump({"mcpServers": {}}, fh)
    except OSError as exc:
        LOGGER.error("Bo'sh MCP konfiguratsiya yozilmadi (%s): %s", mcp_path, exc)
    return ws_path

get_workspace_path = get_agent_workspace

_ARCHIVABLE_EXTENSIONS = {
    ".py", ".png", ".jpg", ".jpeg", ".webp", ".blend", ".blend1",
    ".glb", ".gltf", ".fbx", ".obj", ".stl", ".mp4", ".mov",
}


def archive_generated_artifacts(agent_id: str, task_id: str) -> int:
    """Oldingi vazifa artefaktlarini history/ ga ko'chiradi.

    Nima uchun: agent ish papkasida oldingi model skripti va renderini ko'rsa,
    yangi vazifani ham o'shanga taqlid qilib yaratadi ("3d model yarat" ->
    yana mashina). Har vazifa toza papkada boshlanishi kerak. tools.py,
    .agents/ va evidence/ tegilmaydi; eski natijalar history/ da saqlanadi.
    """
    ws_dir = get_agent_workspace(agent_id)
    safe_task = "".join(ch for ch in (task_id or "task") if ch.isalnum() or ch in ("_", "-"))[:60] or "task"
    # UUID qo'shamiz: bir soniyada ikki vazifa arxivi ustiga yozilmaydi.
    dest = os.path.join(
        ws_dir, "history",
        f"{time.strftime('%Y%m%d-%H%M%S')}_{safe_task}_{uuid.uuid4().hex[:8]}",
    )
    moved = 0
    try:
        entries = [e for e in os.scandir(ws_dir) if e.is_file()]
    except OSError as exc:
        LOGGER.error("Workspace artefaktlarini o'qish xatosi (%s): %s", ws_dir, exc)
        return 0
    for entry in entries:
        name = entry.name
        ext = os.path.splitext(name)[1].lower()
        if name in ("tools.py",) or ext not in _ARCHIVABLE_EXTENSIONS:
            continue
        target = os.path.join(dest, name)
        try:
            os.makedirs(dest, exist_ok=True)
            # Avval nusxa olib, hash solishtiramiz; faqat shundan keyin o'chiramiz.
            shutil.copy2(entry.path, target)
            source_hash = hashlib.sha256(open(entry.path, "rb").read()).hexdigest()
            target_hash = hashlib.sha256(open(target, "rb").read()).hexdigest()
            if source_hash != target_hash:
                raise OSError("nusxa hash'i mos kelmadi")
            os.unlink(entry.path)
            moved += 1
        except OSError as exc:
            LOGGER.error("Artefakt arxivlanmadi (%s): %s", entry.path, exc)
    if moved:
        LOGGER.info(
            "%s: %s ta eski artefakt %s ga KO'CHIRILDI, O'CHIRILMADI (hash tekshirildi)",
            agent_id, moved, os.path.relpath(dest, ws_dir),
        )
    return moved


def resolve_safe_path(agent_id: str, target_relative_path: str) -> str:
    """
    Subagent bergan yo'lni tekshiradi.
    Agar yo'l subagentning o'z workspace papkasidan tashqariga chiqsa (Path Traversal),
    darhol SecurityViolation chiqariladi.
    """
    ws_dir = Path(get_agent_workspace(agent_id)).resolve()
    
    # Absolute yoki relative yo'lni workspace ga nisbatan bog'lash
    target = (ws_dir / target_relative_path).resolve()

    # Tekshirish: target yo'li ws_dir ichida bo'lishi shart
    try:
        target.relative_to(ws_dir)
    except ValueError:
        raise SecurityViolation(
            f"XAVFSIZLIK TO'SIg'I: '{agent_id}' subagenti o'z ish joyidan tashqariga ({target}) chiqishga urindi! Rad etildi."
        )
    # Symlink orqali tashqariga chiqish ham rad etiladi.
    cursor = ws_dir
    for part in Path(target_relative_path).parts:
        if part in ("", ".", ".."):
            continue
        cursor = cursor / part
        if cursor.is_symlink():
            raise SecurityViolation(f"Symlink orqali chiqish rad etildi: {target_relative_path}")

    return str(target)

def write_agent_file(agent_id: str, relative_path: str, content: str) -> str:
    """Faqat subagentning o'z papkasiga xavfsiz yozadi."""
    safe_path = resolve_safe_path(agent_id, relative_path)
    os.makedirs(os.path.dirname(safe_path), exist_ok=True)
    with open(safe_path, "w", encoding="utf-8") as f:
        f.write(content)
    return safe_path

def read_agent_file(agent_id: str, relative_path: str) -> str:
    """Faqat subagentning o'z papkasidan xavfsiz o'qiydi."""
    safe_path = resolve_safe_path(agent_id, relative_path)
    if not os.path.exists(safe_path):
        raise FileNotFoundError(f"Fayl topilmadi: {relative_path}")
    with open(safe_path, "r", encoding="utf-8") as f:
        return f.read()

def delete_agent_file(agent_id: str, relative_path: str) -> bool:
    """Subagent papkasi ichidagi faylni o'chiradi (tasdiq olingandan keyin chaqiriladi)."""
    safe_path = resolve_safe_path(agent_id, relative_path)
    if os.path.exists(safe_path):
        if os.path.isdir(safe_path):
            shutil.rmtree(safe_path)
        else:
            os.remove(safe_path)
        return True
    return False

def list_agent_files(agent_id: str) -> list:
    """Subagent papkasidagi barcha fayllarni qaytaradi."""
    ws_dir = get_agent_workspace(agent_id)
    files = []
    for root, _, filenames in os.walk(ws_dir):
        for f in filenames:
            full_path = os.path.join(root, f)
            rel_path = os.path.relpath(full_path, ws_dir)
            files.append(rel_path)
    return files
