"""Test muhitining ishlab chiqarish papkalariga yozmasligi haqidagi testlar."""
import os
import pathlib
import tempfile

import app_adapter
import database
import memory_manager
import user_memory
import workspace_manager


def test_runtime_roots_are_temporary():
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    assert str(app_adapter.WORKSPACES_ROOT).startswith(tempfile.gettempdir())
    assert app_adapter.WORKSPACES_ROOT != str(repo_root / "workspaces")
    assert str(workspace_manager.WORKSPACES_ROOT).startswith(tempfile.gettempdir())
    assert str(app_adapter.STATIC_SCREENSHOTS).startswith(tempfile.gettempdir())
    assert str(memory_manager.MEMORY_DIR).startswith(tempfile.gettempdir())
    assert str(database.DB_PATH).startswith(tempfile.gettempdir())
    assert str(user_memory.DB_PATH).startswith(tempfile.gettempdir())
    assert os.environ.get("CONDUIT_DB_PATH") == str(database.DB_PATH)


def test_snapshot_restore_fixture_is_gone():
    conftest = pathlib.Path(__file__).with_name("conftest.py").read_text(encoding="utf-8")
    assert "def restore_generated_data_files" not in conftest
    assert "def isolated_runtime" in conftest


def test_workspace_writes_stay_in_temp():
    ws = pathlib.Path(workspace_manager.get_agent_workspace("scout"))
    assert str(ws).startswith(tempfile.gettempdir())
    probe = ws / "isolation_probe.txt"
    try:
        probe.write_text("probe", encoding="utf-8")
        assert probe.is_file()
    finally:
        probe.unlink(missing_ok=True)


def test_workspace_probe_does_not_leak_to_next_test():
    ws = pathlib.Path(workspace_manager.get_agent_workspace("scout"))
    assert not (ws / "isolation_probe.txt").exists()
