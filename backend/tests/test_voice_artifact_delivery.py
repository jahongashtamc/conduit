import os
from pathlib import Path

import tools


def test_voice_artifact_is_copied_into_task_workspace(tmp_path, monkeypatch):
    workspace = tmp_path / "workspaces" / "scout"
    workspace.mkdir(parents=True)
    source_dir = tmp_path / "voice" / "output"
    source_dir.mkdir(parents=True)
    source = source_dir / "voice_abc.wav"
    source.write_bytes(b"RIFFwave-data")

    monkeypatch.chdir(workspace)
    monkeypatch.setenv("CONDUIT_TASK_ID", "task_test_voice")
    result = tools._deliver_voice_artifact(
        {"success": True, "tool": "voice_speak", "wav_path": str(source)}
    )

    delivered = workspace / "voice_abc.wav"
    assert delivered.is_file()
    assert source.is_file(), "manba fayl o'chirilmasligi kerak"
    assert result["wav_path"] == "voice_abc.wav"
    assert result["wav_source"] == str(source)


def test_voice_artifact_inside_workspace_keeps_relative_path(tmp_path, monkeypatch):
    workspace = tmp_path / "workspaces" / "scout"
    output = workspace / "audio"
    output.mkdir(parents=True)
    source = output / "voice_local.wav"
    source.write_bytes(b"RIFFwave-data")

    monkeypatch.chdir(workspace)
    monkeypatch.setenv("CONDUIT_TASK_ID", "task_test_voice")
    result = tools._deliver_voice_artifact(
        {"success": True, "tool": "voice_speak", "wav_path": str(source)}
    )

    assert result["wav_path"] == "audio/voice_local.wav"
    assert "wav_source" not in result


def test_voice_artifact_without_task_context_is_unchanged(tmp_path, monkeypatch):
    workspace = tmp_path / "workspaces" / "scout"
    workspace.mkdir(parents=True)
    source = tmp_path / "voice_abc.wav"
    source.write_bytes(b"RIFFwave-data")

    monkeypatch.chdir(workspace)
    monkeypatch.delenv("CONDUIT_TASK_ID", raising=False)
    payload = {"success": True, "tool": "voice_speak", "wav_path": str(source)}
    result = tools._deliver_voice_artifact(payload)

    assert result["wav_path"] == str(source)
    assert not (workspace / "voice_abc.wav").exists()
