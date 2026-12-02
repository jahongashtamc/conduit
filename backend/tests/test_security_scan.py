"""`security_scan` (Sentinel instrumenti) testlari.

Sentinel avval nishon ko'rsatilmasa FAIL bo'lardi: agent ish papkasi bo'sh
edi. Endi standart nishon — loyiha ildizi va topilmalar `fayl:qator` bilan
qaytadi. Bu testlar instrumentning o'zi yolg'on gapirmasligini tekshiradi.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tools

VULNERABLE = '''
API_KEY = "sk-live-abcdef1234567890"
import os
os.system("rm -rf /tmp/x")
subprocess.run(cmd, shell=True)
resp = requests.get(url, verify=False)
cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
app.run(debug=True)
'''


def _write(root, name, content):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    return path


def test_scan_finds_seeded_vulnerabilities(tmp_path):
    _write(str(tmp_path), "app/bad.py", VULNERABLE)
    res = tools.tool_security_scan(str(tmp_path))

    assert res["success"] is True
    assert res["verdict"] == "issues"
    rules = {f["rule"] for f in res["findings"]}
    assert "Hardcoded secret" in rules
    assert "shell=True" in rules
    assert "TLS verification disabled" in rules
    assert res["counts"]["critical"] >= 1
    # Har bir topilma fayl va qator bilan keladi (taxmin emas).
    for finding in res["findings"]:
        assert finding["file"] and finding["line"] > 0
    assert res["score"] < 100


def test_scan_clean_code_has_no_findings(tmp_path):
    _write(str(tmp_path), "safe.py", "def add(a, b):\n    return a + b\n")
    res = tools.tool_security_scan(str(tmp_path))

    assert res["success"] is True
    assert res["verdict"] == "clean"
    assert res["findings"] == []
    assert res["score"] == 100


def test_scan_downgrades_test_fixture_noise(tmp_path):
    _write(str(tmp_path), "tests/test_bad.py", VULNERABLE)
    res = tools.tool_security_scan(str(tmp_path))

    assert res["findings"], "test namunasi umuman ko'rinmasligi ham xato"
    assert all(f["severity"] == "low" for f in res["findings"])
    assert all("test fayl" in f["rule"] for f in res["findings"])


def test_scan_skips_heavy_dirs_and_big_files(tmp_path):
    _write(str(tmp_path), "node_modules/pkg/index.js", VULNERABLE)
    _write(str(tmp_path), "app/huge.py", "x = 1\n" * 100000)
    _write(str(tmp_path), "app/small.py", "print('ok')\n")
    res = tools.tool_security_scan(str(tmp_path))

    files = {f["file"] for f in res["findings"]}
    assert not any("node_modules" in f for f in files), "node_modules skan qilinmasin"
    assert res["files_scanned"] == 1
    assert res["skipped_large_files"] >= 1


def test_scan_respects_file_limit(tmp_path):
    for index in range(5):
        _write(str(tmp_path), f"m{index}.py", "print('x')\n")
    res = tools.tool_security_scan(str(tmp_path), max_files=2)

    assert res["files_scanned"] == 2
    assert res["truncated"]


def test_scan_missing_path_is_honest_failure(tmp_path):
    res = tools.tool_security_scan(str(tmp_path / "yoq-papka"))
    assert res["success"] is False
    assert "topilmadi" in res["error"].lower()


def test_scan_default_target_is_project_root():
    """Nishon bo'sh bo'lsa agent papkasi emas, loyiha ildizi skan qilinadi."""
    res = tools.tool_security_scan("", 20)
    assert res["success"] is True
    assert os.path.isdir(res["target"])
    assert os.path.isdir(os.path.join(res["target"], "backend"))


def test_scan_warns_when_target_too_narrow(tmp_path):
    """2-3 faylli papka "to'liq audit" bo'lib ko'rinmasin."""
    _write(str(tmp_path), "a.py", "print(1)\n")
    res = tools.tool_security_scan(str(tmp_path))
    assert res["warning"], "tor nishon uchun ogohlantirish bo'lishi shart"

    for index in range(6):
        _write(str(tmp_path), f"m{index}.py", "print(1)\n")
    clean = tools.tool_security_scan(str(tmp_path))
    assert clean["warning"] is None


def test_scan_prefers_project_root_env(tmp_path, monkeypatch):
    """Runner bergan CONDUIT_PROJECT_ROOT ustuvor (agent papkasi emas)."""
    _write(str(tmp_path), "app.py", "API_KEY = 'sk-abcdef1234567890'\n")
    monkeypatch.setenv("CONDUIT_PROJECT_ROOT", str(tmp_path))
    res = tools.tool_security_scan("")
    assert os.path.abspath(res["target"]) == os.path.abspath(str(tmp_path))
    assert res["findings"], "env nishonidagi zaiflik topilishi kerak"


def test_scan_downgrades_generated_workspace_artifacts(tmp_path):
    """`workspaces/` dagi generatsiya qilingan kod auditni yiqitmasin."""
    _write(str(tmp_path), "workspaces/sculptor/history/x/wrapper.py",
           "exec(open('scene.py').read())\n")
    _write(str(tmp_path), "backend/pipeline.py",
           "cursor.execute(f\"UPDATE t SET {sets} WHERE id = ?\")\n")
    res = tools.tool_security_scan(str(tmp_path))

    by_file = {f["file"].replace("\\", "/"): f for f in res["findings"]}
    wrapper = next(f for path, f in by_file.items() if "workspaces/" in path)
    pipeline = next(f for path, f in by_file.items() if "pipeline.py" in path)
    assert wrapper["severity"] == "low"
    assert "workspace artefakt" in wrapper["rule"]
    assert pipeline["severity"] == "high", "loyiha kodidagi topilma yuqori darajada qolsin"


def test_scan_honors_inline_suppression_with_reason(tmp_path):
    _write(str(tmp_path), "db.py",
           "con.execute(f\"UPDATE t SET {cols} WHERE id = ?\")  # nosec: ustunlar allowlist'dan\n")
    _write(str(tmp_path), "bad.py",
           "con.execute(f\"UPDATE t SET {cols} WHERE id = ?\")\n")
    res = tools.tool_security_scan(str(tmp_path))

    files = {f["file"].replace("\\", "/") for f in res["findings"]}
    assert "db.py" not in files, "izohli istisno e'tiborga olinmadi"
    assert "bad.py" in files, "izohsiz dinamik SQL topilishi shart"
