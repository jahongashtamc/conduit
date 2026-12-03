"""Eski vazifalarning PASS dalilini O'ZGARTIRMASDAN tekshirib hisobot beradi.

Foydalanish:
    python backend/scripts/audit_evidence.py            # qisqa xulosa
    python backend/scripts/audit_evidence.py --all      # barcha eski yozuvlar
    python backend/scripts/audit_evidence.py --json     # mashina o'qiydigan natija
    python backend/scripts/audit_evidence.py --strict   # eski yozuv bo'lsa exit 1
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import database

OLD_INCIDENT = "task_c444c18b"
VERIFIED_MARKER = "dalil mustaqil tekshirildi"
INCIDENT_NOTE = (
    "PASS haqiqiy model bilan bajarilgan, ammo dalil keyingi task_2462744b ning "
    "history/ papkasiga ko'chirilgan, render_snapshot.png esa test tomonidan oddiy "
    "kub bilan ustiga yozilgan. Bu yozuv o'zgartirilmaydi; yangi vazifalar "
    "finalize_task orqali tekshiriladi."
)


def fetch_rows() -> List[Dict[str, Any]]:
    con = database.get_connection()
    try:
        columns = {row[1] for row in con.execute("PRAGMA table_info(tasks)")}
        wanted = [c for c in ("task_id", "status", "evidence", "created_at") if c in columns]
        rows = con.execute(
            f"SELECT {', '.join(wanted)} FROM tasks WHERE status = 'PASS'"
        ).fetchall()
    finally:
        con.close()
    return [dict(zip(wanted, row)) for row in rows]


def summarize(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Har bir PASS yozuvini o'zgartirmasdan tasniflaydi."""
    items: List[Dict[str, Any]] = []
    verified = 0
    missing = 0
    for row in rows:
        task_id = str(row.get("task_id") or "")
        evidence = str(row.get("evidence") or "")
        if task_id == OLD_INCIDENT:
            kind = "incident"
            note = INCIDENT_NOTE
            missing += 1
        elif VERIFIED_MARKER in evidence:
            kind = "verified"
            note = "Yangi finalize_task dalili."
            verified += 1
        else:
            kind = "unverified"
            note = f"Dalil {VERIFIED_MARKER!r} belgisini o'z ichiga olmaydi."
            missing += 1
        items.append(
            {
                "task_id": task_id,
                "kind": kind,
                "evidence": evidence[:500],
                "note": note,
                "created_at": row.get("created_at"),
            }
        )
    return {
        "total": len(rows),
        "verified": verified,
        "unverified": missing,
        "incident": any(item["kind"] == "incident" for item in items),
        "tasks": items,
    }


def _print_human(report: Dict[str, Any], show_all: bool) -> None:
    incident = next((x for x in report["tasks"] if x["kind"] == "incident"), None)
    if incident:
        print(f"[ESKI HODISA] {incident['task_id']}: {incident['note']}")

    unverified = [x for x in report["tasks"] if x["kind"] == "unverified"]
    if show_all:
        for item in unverified:
            print(f"[TEKSHIRILMAGAN] {item['task_id']}: {item['note']}")
    elif unverified:
        print(
            f"[TEKSHIRILMAGAN] {len(unverified)} ta eski yozuv bor. "
            "To'liq ro'yxat: --all"
        )

    print(
        f"JAMI: {report['total']} ta PASS, {report['verified']} tasdiqlangan, "
        f"{report['unverified']} eski/tekshirilmagan."
    )


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PASS dalillarini o'zgartirmasdan audit qilish")
    parser.add_argument("--all", action="store_true", help="barcha tekshirilmagan yozuvlarni chiqarish")
    parser.add_argument("--json", action="store_true", help="JSON formatida chiqarish")
    parser.add_argument("--strict", action="store_true", help="tekshirilmagan yozuv bo'lsa exit 1")
    args = parser.parse_args(argv)

    report = summarize(fetch_rows())
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    else:
        _print_human(report, args.all)
    return 1 if args.strict and report["unverified"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
