"""Agent-only video zanjiri: matn -> 3D animatsiya render -> montaj.

Bu fayl "foydalanuvchi qo'lda hech narsa qilmaydi" yo'lini qo'riqlaydi:
1. "video/animatsiya" so'rovi statik PNG bilan tugamasligi,
2. sahnaning haqiqiy kadr diapazoni va kamera orbitasi bo'lishi,
3. zanjirning keyingi qadami oldingi artefakt yo'lini olishi.
"""

from __future__ import annotations

import asyncio
import uuid
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app_adapter
import database
import pipeline
import tools


def test_parse_duration_seconds_variants():
    assert app_adapter.parse_duration_seconds("3 soniyalik video yasa") == 3.0
    assert app_adapter.parse_duration_seconds("5 sekundlik rolik") == 5.0
    assert app_adapter.parse_duration_seconds("8s animatsiya") == 8.0
    assert app_adapter.parse_duration_seconds("2,5 sekund") == 2.5
    # Chegara: headless render juda cho'zilib ketmasin.
    assert app_adapter.parse_duration_seconds("300 sekund") == 12.0
    # Hech qanday vaqt yo'q -> standart.
    assert app_adapter.parse_duration_seconds("qizil shar 3d model") == 3.0


def test_animated_scene_script_has_frames_and_orbit():
    script = app_adapter.build_animated_scene_script("qizil shar 3d video, 2 soniya", 2.0, 24)

    assert "frame_start = 1" in script
    assert "frame_end = 48" in script, "2s @24fps = 48 kadr bo'lishi kerak"
    assert "conduit_orbit" in script
    assert "keyframe_insert('rotation_euler'" in script
    assert "bpy.context.scene.camera" in script
    # Render footer kadrlarni faylga yozadi.
    assert "render_snapshot" in script or "primitive" in script


def test_animated_scene_script_caps_frames():
    script = app_adapter.build_animated_scene_script("juda uzun video", 60.0, 24)
    assert "frame_end = 150" in script, "kadr soni 150 bilan cheklanishi shart"


def test_tool_blender_video_rejects_script_without_frames():
    res = tools.tool_blender_video("import bpy\nprint('salom')", os.path.join("workspaces", "x.mp4"))
    assert res["success"] is False
    assert "frame" in res["error"].lower()


def test_tool_blender_video_rejects_empty_script():
    res = tools.tool_blender_video("   ", os.path.join("workspaces", "x.mp4"))
    assert res["success"] is False
    assert "bo'sh" in res["error"].lower()


def test_pipeline_passes_previous_video_path_to_next_step():
    """Editor qadami oldingi render MP4 yo'lini promptda ko'rishi shart."""
    seen: list = []

    async def fake_lifecycle(task_id: str, step_prompt: str, step_agent: str) -> None:
        seen.append((step_agent, step_prompt, task_id))
        if step_agent == "sculptor":
            database.update_task_step(
                task_id, "doer", "PASS",
                output=(
                    "Amal: tools.py blender_video\n"
                    r"Video: E:\w\sculptor\nexus_3d_scene.mp4" "\nKadrlar: 48 @ 24fps"
                ),
            )
            database.update_task_step(
                task_id, "completed", "PASS",
                evidence="PASS: 3D video render tayyor",
            )

    pipe = pipeline.create_pipeline([
        {"agent": "sculptor", "prompt": "2 soniyalik 3d video render qil"},
        {"agent": "editor", "prompt": "oldingi videoni montaj qil"},
    ], name="video zanjiri")
    asyncio.run(pipeline.run_pipeline_async(pipe["pipeline_id"], fake_lifecycle))

    assert [agent for agent, _, _ in seen] == ["sculptor", "editor"]
    editor_prompt = seen[1][1]
    assert "nexus_3d_scene.mp4" in editor_prompt, "artefakt yo'li keyingi qadamga o'tmadi"
    assert "3D video render tayyor" in editor_prompt


def test_blender_anim_scene_rejects_empty_goal():
    res = tools.tool_blender_anim_scene("")
    assert res["success"] is False
    assert "bo'sh" in res["error"].lower()


def test_blender_anim_scene_builds_script_and_uses_video_tool(monkeypatch):
    """Vosita o'zi skript qurishi va blender_video orqali render qilishi shart."""
    captured = {}

    def fake_video(script_code, output_path, fps=24, agent_id="sculptor"):
        captured["script"] = script_code
        captured["out"] = output_path
        captured["fps"] = fps
        return {"success": True, "tool": "blender_video", "output_video": output_path,
                "frames": 48, "fps": fps, "duration_seconds": 2.0}

    monkeypatch.setattr(tools, "tool_blender_video", fake_video)
    res = tools.tool_blender_anim_scene("ko'k kub 3d video, 2 soniya", 0.0,
                                        output_path=os.path.join("workspaces", "sculptor", "x.mp4"))

    assert res["success"] is True
    assert res["tool"] == "blender_anim_scene"
    assert "frame_end = 48" in captured["script"]
    assert captured["fps"] == 24
    assert res["scene"]["seconds"] == 2.0


def test_sculptor_role_allows_video_tools():
    """Agent video yasay olishi uchun whitelist'da video toollar bo'lishi shart."""
    import security_guard

    allowed = security_guard.get_allowed_tools("sculptor")
    assert "blender_anim_scene" in allowed
    assert "blender_video" in allowed


def test_build_video_steps_builds_scenes_and_editor_montage():
    steps = pipeline.build_video_steps("qizil mashina", scenes=2, seconds=1.5,
                                       music=r"E:\music.mp3")
    assert [s["agent"] for s in steps] == ["sculptor", "sculptor", "editor"]
    assert "Sahna 1/2" in steps[0]["prompt"]
    assert "Sahna 2/2" in steps[1]["prompt"]
    assert steps[0]["prompt"] != steps[1]["prompt"], "sahnalar bir xil bo'lmasin"
    assert "1.5 soniyalik" in steps[0]["prompt"]
    montage = steps[-1]["prompt"]
    assert "--transition fade" in montage
    assert "E:\\music.mp3" in montage


def test_build_video_steps_clamps_scene_count():
    assert len(pipeline.build_video_steps("obyekt", scenes=99)) == 6  # 5 sahna + montaj
    assert len(pipeline.build_video_steps("obyekt", scenes=0)) == 2  # 1 sahna + montaj


def test_build_video_steps_rejects_empty_goal():
    with pytest.raises(ValueError):
        pipeline.build_video_steps("   ")


def test_pipeline_passes_all_artifacts_to_montage_step(tmp_path):
    """3 sahnali videoda editor BARCHA klip yo'llarini ko'rishi shart."""
    clips = []
    for name in ("s1.mp4", "s2.mp4"):
        path = tmp_path / name
        path.write_bytes(b"x")
        clips.append(str(path))
    seen: list = []

    async def fake_lifecycle(task_id: str, step_prompt: str, step_agent: str) -> None:
        seen.append((step_agent, step_prompt))
        if step_agent == "sculptor":
            index = sum(1 for a, _ in seen if a == "sculptor") - 1
            database.update_task_step(
                task_id, "doer", "PASS",
                output="Amal: tools.py blender_anim_scene\nVideo: " + clips[index] + "\nKadrlar: 24",
            )
            database.update_task_step(task_id, "completed", "PASS", evidence="PASS: render tayyor")

    steps = pipeline.build_video_steps("sinov", scenes=2, seconds=1.0)
    pipe = pipeline.create_pipeline(steps, name="ko'p sahna sinov")
    asyncio.run(pipeline.run_pipeline_async(pipe["pipeline_id"], fake_lifecycle))

    montage_prompt = seen[-1][1]
    # Pipeline artefaktlarni barqaror nusxaga (workspaces/_pipelines/<id>) ko'chiradi,
    # shuning uchun asl yo'l emas, fayl nomi bo'yicha tekshiramiz.
    for clip in clips:
        assert os.path.basename(clip) in montage_prompt,             f"klip nomi editor promptida yo'q: {os.path.basename(clip)}"


def test_collect_artifacts_strips_markdown_backticks(tmp_path):
    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"x")
    import database as db

    task_id = f"task_art{uuid.uuid4().hex[:10]}"
    db.create_task(task_id, "t", "p", "sculptor")
    db.update_task_step(task_id, "doer", "PASS",
                        output=f"Video: `{clip}`\nVa yana: ({clip}).")
    found = pipeline._collect_pipeline_artifacts([task_id])
    assert found == [str(clip)]


def test_stabilize_artifacts_survives_archive(tmp_path, monkeypatch):
    """Arxivlash (workspace history) klipni yo'qotsa ham zanjir ishlaydi."""
    clip = tmp_path / "scene_1.mp4"
    clip.write_bytes(b"video-bytes")
    monkeypatch.setattr(pipeline, "_artifact_root", lambda pid: str(tmp_path / "pipelines" / pid))

    stable = pipeline.stabilize_artifacts("pipe_test", [str(clip)])
    assert stable and os.path.isfile(stable[0])
    assert os.path.getsize(stable[0]) == len(b"video-bytes")

    clip.unlink()  # sculptor keyingi vazifada arxivlab ko'chirdi
    assert os.path.isfile(stable[0]), "barqaror nusxa arxivlashdan omon qolsin"


def test_pipeline_marks_failed_when_last_step_fails():
    async def fake_lifecycle(task_id: str, step_prompt: str, step_agent: str) -> None:
        if step_agent == "editor":
            database.update_task_step(task_id, "completed", "FAIL", evidence="FAIL: montaj bo'lmadi")
        else:
            database.update_task_step(task_id, "completed", "PASS", evidence="PASS: render tayyor")

    pipe = pipeline.create_pipeline(
        [{"agent": "sculptor", "prompt": "a"}, {"agent": "editor", "prompt": "b"}],
        name="fail sinov",
    )
    result = asyncio.run(pipeline.run_pipeline_async(pipe["pipeline_id"], fake_lifecycle))
    assert result["status"] == "failed"


def test_pipeline_stabilizes_artifacts_before_archive(tmp_path, monkeypatch):
    """Sculptor o'z papkasini arxivlab ko'chirsa ham keyingi qadam klipni ko'radi."""
    monkeypatch.setattr(pipeline, "_artifact_root",
                        lambda pid: str(tmp_path / "pipelines" / pid))
    ws = tmp_path / "workspaces" / "sculptor"
    ws.mkdir(parents=True)
    clip = ws / "scene_1.mp4"
    clip.write_bytes(b"scene-one")
    seen: list = []

    async def fake_lifecycle(task_id: str, step_prompt: str, step_agent: str) -> None:
        seen.append((step_agent, step_prompt))
        if step_agent == "sculptor":
            database.update_task_step(task_id, "doer", "PASS",
                                      output=f"Video: {clip}\nKadrlar: 24")
            database.update_task_step(task_id, "completed", "PASS", evidence="PASS: tayyor")
        else:
            # Keyingi sculptor vazifasi boshlanganda workspace arxivlanadi:
            # asl klip yo'qoladi, barqaror nusxa qolishi kerak.
            if clip.exists():
                clip.unlink()

    steps = [{"agent": "sculptor", "prompt": "1-sahna"},
             {"agent": "editor", "prompt": "montaj qil"}]
    pipe = pipeline.create_pipeline(steps, name="arxiv sinov")
    asyncio.run(pipeline.run_pipeline_async(pipe["pipeline_id"], fake_lifecycle))

    editor_prompt = seen[-1][1]
    assert "01_scene_1.mp4" in editor_prompt, "barqaror nusxa editor promptida yo'q"
    for line in editor_prompt.splitlines():
        if line.startswith("- ") and line.endswith(".mp4"):
            assert os.path.isfile(line[2:].strip()), f"promptdagi fayl mavjud emas: {line}"
