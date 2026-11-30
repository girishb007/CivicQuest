import json
import shutil
import subprocess
import uuid
from datetime import timedelta
from types import SimpleNamespace

import pytest
from civicquest.config import settings
from civicquest.db import now
from civicquest.media import Storage, complete_catch_upload
from civicquest.models import Media, User
from fastapi import HTTPException
from PIL import Image


def video_media(db, data, content_type):
    user = User(identity_type="registered", handle="video_test_" + uuid.uuid4().hex[:10])
    db.add(user)
    db.flush()
    media = Media(
        owner_id=user.id,
        role="evidence",
        original_key=f"staging/{uuid.uuid4().hex}",
        content_type=content_type,
        size=len(data),
        upload_token_hash=uuid.uuid4().hex,
        upload_expires=now(),
    )
    # The production authorization grants ten minutes. A small positive offset
    # keeps this direct service test independent from clock tick boundaries.
    media.upload_expires += timedelta(minutes=1)
    db.add(media)
    db.flush()
    Storage().put(media.original_key, data, content_type)
    return user, media


def test_catch_video_rejects_declared_mime_mismatch(db):
    data = b"\x00\x00\x00\x18ftypisom" + b"synthetic" * 10
    user, media = video_media(db, data, "video/webm")
    try:
        with pytest.raises(HTTPException) as error:
            complete_catch_upload(db, media, user)
        assert error.value.detail["code"] == "MEDIA_TYPE_MISMATCH"
        assert media.state == "awaiting_upload"
    finally:
        Storage().delete(media.original_key)


def test_catch_video_rejects_more_than_fifteen_seconds(db, monkeypatch):
    data = b"\x1aE\xdf\xa3" + b"synthetic-webm" * 10
    user, media = video_media(db, data, "video/webm")

    monkeypatch.setattr("civicquest.media.shutil.which", lambda _: "/test/ffmpeg")
    monkeypatch.setattr(
        "civicquest.media.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stderr="Duration: 00:00:15.26", stdout=""
        ),
    )
    try:
        with pytest.raises(HTTPException) as error:
            complete_catch_upload(db, media, user)
        assert error.value.detail["code"] == "VIDEO_DURATION"
        assert media.state == "awaiting_upload"
    finally:
        Storage().delete(media.original_key)


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg required")
def test_real_ffmpeg_derivatives_and_repeat_completion_are_stable(db, monkeypatch, tmp_path):
    source = tmp_path / "synthetic.mp4"
    subprocess.run(
        [
            shutil.which("ffmpeg"),
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=160x120:rate=8",
            "-t",
            "1",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-threads",
            "1",
            str(source),
        ],
        check=True,
        timeout=30,
    )
    monkeypatch.setenv("CQ_MEDIA_ROOT", str(tmp_path / "media"))
    settings.cache_clear()
    try:
        user, media = video_media(db, source.read_bytes(), "video/mp4")
        complete_catch_upload(db, media, user)
        first = (media.original_key, media.public_key, dict(media.flags))
        complete_catch_upload(db, media, user)
        assert (media.original_key, media.public_key, media.flags) == first
        assert media.state == "processed"
        assert 0 < media.flags["duration_seconds"] <= 15.25
        assert media.flags["safety_sample_count"] == 3

        store = Storage()
        derivative = store.path(media.public_key)
        poster = store.path(media.flags["poster_key"])
        safety = store.path(media.flags["safety_key"])
        assert derivative.is_file() and poster.is_file() and safety.is_file()
        with Image.open(poster) as image:
            assert image.format == "JPEG"
        with Image.open(safety) as image:
            assert image.format == "JPEG"
            assert image.width > image.height
        probe = subprocess.run(
            [
                shutil.which("ffprobe"),
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_name,pix_fmt",
                "-of",
                "json",
                str(derivative),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        stream = json.loads(probe.stdout)["streams"][0]
        assert stream == {"codec_name": "h264", "pix_fmt": "yuv420p"}
    finally:
        settings.cache_clear()
