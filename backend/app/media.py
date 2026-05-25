import json
import mimetypes
from contextlib import suppress
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any
from uuid import uuid4

import av
from fastapi import File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .config import RECORDINGS_DIR, POSE_ANGLES_SUFFIX, POSE_OVERLAY_SUFFIX
from .pose import (
    _enqueue_pose_processing,
    _infer_video_fps,
    _pose_angles_path,
    _pose_overlay_path,
    _pose_status_for_video,
    clear_pose_job_status as _clear_pose_job_status,
)
from .users import (
    _get_user_by_uid,
    _validate_video_name,
    clear_golden_template,
)

def list_user_videos(user_uid: str) -> dict[str, object]:
    user = _get_user_by_uid(user_uid)
    user_recordings_dir = RECORDINGS_DIR / user["foldername"]
    videos: list[dict[str, object]] = []

    if user_recordings_dir.exists():
        for file_path in sorted(
            user_recordings_dir.iterdir(),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        ):
            if not file_path.is_file():
                continue
            if (
                file_path.name.endswith(POSE_OVERLAY_SUFFIX)
                or file_path.name.endswith(POSE_ANGLES_SUFFIX)
            ):
                continue

            pose_status = _pose_status_for_video(file_path)
            videos.append(
                {
                    "name": file_path.name,
                    "size_bytes": file_path.stat().st_size,
                    "modified_at": datetime.fromtimestamp(
                        file_path.stat().st_mtime, tz=timezone.utc
                    ).isoformat(),
                    **pose_status,
                }
            )

    return {
        "user_uid": user["uid"],
        "golden_template": user["golden_template"],
        "videos": videos,
    }

def get_user_video_file(user_uid: str, video_name: str) -> FileResponse:
    user = _get_user_by_uid(user_uid)
    normalized_video_name = _validate_video_name(video_name)
    file_path = RECORDINGS_DIR / user["foldername"] / normalized_video_name
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Video file not found")
    media_type, _ = mimetypes.guess_type(file_path.name)
    return FileResponse(
        path=str(file_path),
        media_type=media_type or "application/octet-stream",
        filename=normalized_video_name,
        content_disposition_type="inline",
        headers={"Cache-Control": "no-store, max-age=0"},
    )

def get_user_pose_overlay_file(user_uid: str, video_name: str) -> FileResponse:
    user = _get_user_by_uid(user_uid)
    normalized_video_name = _validate_video_name(video_name)
    video_path = RECORDINGS_DIR / user["foldername"] / normalized_video_name
    if not video_path.exists() or not video_path.is_file():
        raise HTTPException(status_code=404, detail="Video file not found")

    overlay_path = _pose_overlay_path(video_path)
    if not overlay_path.exists() or not overlay_path.is_file():
        raise HTTPException(status_code=404, detail="Pose overlay is not available yet")

    return FileResponse(
        path=str(overlay_path),
        media_type="video/mp4",
        filename=overlay_path.name,
        content_disposition_type="inline",
        headers={"Cache-Control": "no-store, max-age=0"},
    )

def get_user_pose_angles(user_uid: str, video_name: str) -> dict[str, Any]:
    user = _get_user_by_uid(user_uid)
    normalized_video_name = _validate_video_name(video_name)
    video_path = RECORDINGS_DIR / user["foldername"] / normalized_video_name
    if not video_path.exists() or not video_path.is_file():
        raise HTTPException(status_code=404, detail="Video file not found")

    angles_path = _pose_angles_path(video_path)
    if not angles_path.exists() or not angles_path.is_file():
        raise HTTPException(status_code=404, detail="Pose angles are not available yet")

    try:
        return json.loads(angles_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to read pose angles: {exc}",
        ) from exc

async def process_user_video_pose(user_uid: str, video_name: str) -> dict[str, Any]:
    user = _get_user_by_uid(user_uid)
    normalized_video_name = _validate_video_name(video_name)
    video_path = RECORDINGS_DIR / user["foldername"] / normalized_video_name
    if not video_path.exists() or not video_path.is_file():
        raise HTTPException(status_code=404, detail="Video file not found")

    _enqueue_pose_processing(video_path)
    return {
        "user_uid": user_uid,
        "video_name": normalized_video_name,
        **_pose_status_for_video(video_path),
    }

async def upload_user_recording(
    user_uid: str, file: UploadFile = File(...)
) -> dict[str, str | int]:
    user = _get_user_by_uid(user_uid)
    input_upload_path = _create_uploaded_recording_temp_path(
        user=user,
        upload_filename=file.filename,
        content_type=file.content_type,
    )
    output_path = _create_recording_output_path(user)

    uploaded_size_bytes = 0
    try:
        with input_upload_path.open("wb") as destination:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                destination.write(chunk)
                uploaded_size_bytes += len(chunk)
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save uploaded recording: {exc}",
        ) from exc
    finally:
        await file.close()

    if uploaded_size_bytes == 0:
        with suppress(OSError):
            input_upload_path.unlink()
        raise HTTPException(status_code=400, detail="Uploaded recording file is empty")

    try:
        _normalize_uploaded_video_to_mp4(input_upload_path, output_path)
    except RuntimeError as exc:
        with suppress(OSError):
            if output_path.exists():
                output_path.unlink()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        with suppress(OSError):
            if input_upload_path.exists():
                input_upload_path.unlink()

    final_size_bytes = 0
    try:
        final_size_bytes = output_path.stat().st_size
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to finalize normalized upload: {exc}",
        ) from exc

    _enqueue_pose_processing(output_path)
    return {
        "user_uid": user["uid"],
        "username": user["display_name"],
        "foldername": user["foldername"],
        "recording_file": str(output_path),
        "file_name": output_path.name,
        "size_bytes": final_size_bytes,
    }

def delete_user_video(user_uid: str, video_name: str) -> dict[str, str | bool]:
    user = _get_user_by_uid(user_uid)
    normalized_video_name = _validate_video_name(video_name)

    file_path = RECORDINGS_DIR / user["foldername"] / normalized_video_name
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Video file not found")

    try:
        file_path.unlink()
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete video file: {exc}",
        ) from exc

    overlay_path = _pose_overlay_path(file_path)
    angles_path = _pose_angles_path(file_path)
    for sidecar_path in (overlay_path, angles_path):
        with suppress(OSError):
            if sidecar_path.exists() and sidecar_path.is_file():
                sidecar_path.unlink()
    _clear_pose_job_status(file_path)

    cleared_golden_template = user["golden_template"] == normalized_video_name
    if cleared_golden_template:
        clear_golden_template(user_uid)

    return {
        "user_uid": user_uid,
        "deleted_video": normalized_video_name,
        "cleared_golden_template": cleared_golden_template,
    }

def _create_recording_output_path(user: dict[str, str]) -> Path:
    user_recordings_dir = RECORDINGS_DIR / user["foldername"]
    user_recordings_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y_%m_%d_%H_%M_%S")
    output_path = user_recordings_dir / f"{timestamp}.mp4"
    path_index = 1
    while output_path.exists():
        output_path = user_recordings_dir / f"{timestamp}_{path_index}.mp4"
        path_index += 1
    return output_path

def _create_uploaded_recording_temp_path(
    user: dict[str, str], upload_filename: str | None, content_type: str | None
) -> Path:
    user_recordings_dir = RECORDINGS_DIR / user["foldername"]
    user_recordings_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y_%m_%d_%H_%M_%S")

    allowed_extensions = {
        ".mp4",
        ".webm",
        ".mov",
        ".avi",
        ".mkv",
        ".m4v",
        ".wmv",
        ".flv",
        ".mpeg",
        ".mpg",
        ".3gp",
        ".ts",
        ".m2ts",
        ".mts",
        ".ogv",
        ".ogg",
    }
    extension = ""
    if upload_filename:
        extension = Path(upload_filename).suffix.lower()
    if extension not in allowed_extensions:
        if content_type == "video/mp4":
            extension = ".mp4"
        elif content_type == "video/webm":
            extension = ".webm"
        elif content_type == "video/quicktime":
            extension = ".mov"
        elif content_type and content_type.startswith("video/"):
            extension = ".mp4"
        else:
            extension = ".bin"

    temp_path = user_recordings_dir / f"{timestamp}_upload_{uuid4().hex[:8]}{extension}"
    path_index = 1
    while temp_path.exists():
        temp_path = (
            user_recordings_dir
            / f"{timestamp}_upload_{uuid4().hex[:8]}_{path_index}{extension}"
        )
        path_index += 1
    return temp_path

def _normalize_uploaded_video_to_mp4(source_path: Path, output_path: Path) -> None:
    output_temp_path = output_path.with_name(f"{output_path.name}.tmp")
    frame_index = 0
    output_container = None

    try:
        fps = _infer_video_fps(source_path)
        frame_rate = Fraction(str(fps)).limit_denominator(1000)
        if frame_rate.numerator <= 0 or frame_rate.denominator <= 0:
            frame_rate = Fraction(30, 1)
        frame_time_base = Fraction(frame_rate.denominator, frame_rate.numerator)

        with av.open(str(source_path)) as input_container:
            input_stream = next(
                (stream for stream in input_container.streams if stream.type == "video"),
                None,
            )
            if input_stream is None:
                raise RuntimeError("Uploaded file has no video stream")

            output_container = av.open(
                str(output_temp_path),
                mode="w",
                format="mp4",
                options={"movflags": "+faststart"},
            )
            output_stream = output_container.add_stream(
                "libx264",
                rate=frame_rate,
                options={
                    "crf": "18",
                    "preset": "medium",
                    "profile": "high",
                },
            )
            output_stream.pix_fmt = "yuv420p"

            for input_frame in input_container.decode(input_stream):
                if output_stream.width == 0:
                    output_stream.width = input_frame.width
                    output_stream.height = input_frame.height

                normalized_frame = input_frame.reformat(
                    width=output_stream.width,
                    height=output_stream.height,
                    format="yuv420p",
                )
                normalized_frame.pts = frame_index
                normalized_frame.time_base = frame_time_base

                for packet in output_stream.encode(normalized_frame):
                    output_container.mux(packet)
                frame_index += 1

            for packet in output_stream.encode(None):
                output_container.mux(packet)
            output_container.close()
            output_container = None

        if frame_index == 0:
            raise RuntimeError("Uploaded file produced no video frames")

        output_temp_path.replace(output_path)
    except Exception as exc:
        raise RuntimeError(f"Unsupported or unreadable video format: {exc}") from exc
    finally:
        if output_container is not None:
            with suppress(Exception):
                output_container.close()
        with suppress(OSError):
            if output_temp_path.exists():
                output_temp_path.unlink()

        with suppress(OSError):
            if output_path.exists() and output_path.stat().st_size == 0:
                output_path.unlink()

create_recording_output_path = _create_recording_output_path
