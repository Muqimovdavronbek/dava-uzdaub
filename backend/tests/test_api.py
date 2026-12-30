from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app


def test_health_and_presets():
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["ffmpeg_installed"] is True
        assert body["zero_key_ready"] is True
        langs = {item["code"] for item in body["supported_languages"]}
        assert {"auto", "zh", "en", "ru", "ko"}.issubset(langs)

        pr = client.get("/api/voices/presets")
        assert pr.status_code == 200
        pdata = pr.json()
        assert len(pdata["voices"]) == 6
        assert len(pdata["subtitle_styles"]) == 3


def test_settings_masking_and_local_browse():
    with TestClient(app) as client:
        s = client.get("/api/settings")
        assert s.status_code == 200
        sdata = s.json()
        assert sdata["gemini_api_key"] == ""
        assert sdata["elevenlabs_api_key"] == ""

        b = client.get("/api/jobs/browse-local")
        assert b.status_code == 200
        bdata = b.json()
        assert "current_dir" in bdata
        assert isinstance(bdata["videos"], list)


def test_subtitle_only_endpoint_validation():
    with TestClient(app) as client:
        r = client.post(
            "/api/jobs/subtitle",
            json={
                "source_path": "/tmp/does_not_exist_12345.mp4",
                "source_language": "zh",
                "subtitle_target_language": "en",
                "subtitle_lang_mode": "bilingual",
                "subtitle_style": "cinema_gold",
                "subtitle_font_size": 64,
                "subtitle_position": "top",
                "subtitle_mode": "files_only",
            },
        )
        assert r.status_code == 400
        assert "topilmadi" in r.json()["detail"]
