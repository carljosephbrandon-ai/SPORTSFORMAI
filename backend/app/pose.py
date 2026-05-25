import asyncio
import json
import statistics
from contextlib import suppress
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from threading import Lock
from typing import Any

import av
import cv2

from .config import POSE_ANGLES_SUFFIX, POSE_OVERLAY_SUFFIX, POSE_STEP_LABELS
from .joint_metrics import (
    compute_person_pose_metrics,
    compute_volleyball_relative_metrics,
    empty_angle_measurements,
)
from .person_pose import (
    extract_primary_person_keypoints,
    get_pose_model,
    predict_pose_frame,
)
from .volleyball_tracking import (
    VolleyballTrackingState,
    detect_ball,
    get_ball_hard_lock_confidence_threshold,
    get_ball_model,
    get_ball_tracker_grace_seconds,
    initialize_ball_template_tracker,
    update_ball_template_tracker,
    update_tracking_state_for_frame,
)

pose_jobs_lock = Lock()
pose_jobs: dict[str, dict[str, Any]] = {}

def _pose_job_key(video_path: Path) -> str:
    return str(video_path.resolve())

def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def _pose_step_label(step: str | None) -> str | None:
    if not step:
        return None
    return POSE_STEP_LABELS.get(step, step.replace("_", " ").strip())

def _set_pose_job_status(
    video_path: Path,
    status: str,
    error: str | None = None,
    *,
    step: str | None = None,
    detail: str | None = None,
) -> None:
    with pose_jobs_lock:
        key = _pose_job_key(video_path)
        existing = pose_jobs.get(key, {})
        active_step = step if step is not None else existing.get("step")
        pose_jobs[key] = {
            "status": status,
            "error": error,
            "updated_at": _now_utc_iso(),
            "step": active_step,
            "step_label": _pose_step_label(active_step),
            "step_detail": detail,
        }

def _set_pose_job_step(video_path: Path, step: str, detail: str | None = None) -> None:
    _set_pose_job_status(video_path, "running", step=step, detail=detail)

def _get_pose_job_status(video_path: Path) -> dict[str, Any] | None:
    with pose_jobs_lock:
        job = pose_jobs.get(_pose_job_key(video_path))
        if job is None:
            return None
        return dict(job)

def _clear_pose_job_status(video_path: Path) -> None:
    with pose_jobs_lock:
        pose_jobs.pop(_pose_job_key(video_path), None)

def _pose_overlay_path(video_path: Path) -> Path:
    return video_path.with_name(f"{video_path.stem}{POSE_OVERLAY_SUFFIX}")

def _pose_angles_path(video_path: Path) -> Path:
    return video_path.with_name(f"{video_path.stem}{POSE_ANGLES_SUFFIX}")

def _get_pose_model() -> tuple[Any, str]:
    return get_pose_model()


def _get_ball_model() -> Any:
    return get_ball_model()


def _get_ball_hard_lock_confidence_threshold() -> float:
    return get_ball_hard_lock_confidence_threshold()


def _get_ball_tracker_grace_seconds() -> float:
    return get_ball_tracker_grace_seconds()


def _detect_ball_sparse_with_owlv2(
    detector_bundle: dict[str, Any],
    frame_bgr: Any,
    frame_width: int,
    frame_height: int,
) -> dict[str, float] | None:
    return detect_ball(detector_bundle, frame_bgr, frame_width, frame_height)


def _initialize_ball_template_tracker(
    frame_bgr: Any, detection: dict[str, float]
) -> dict[str, Any] | None:
    return initialize_ball_template_tracker(frame_bgr, detection)


def _update_ball_template_tracker(
    frame_bgr: Any,
    tracker_state: dict[str, Any],
    previous_center: tuple[float, float] | None,
) -> dict[str, float] | None:
    return update_ball_template_tracker(frame_bgr, tracker_state, previous_center)

def _infer_video_fps(video_path: Path) -> float:
    min_fps = 1.0
    max_fps = 240.0
    clearly_invalid_fps = 1000.0

    try:
        with av.open(str(video_path)) as container:
            stream = next((s for s in container.streams if s.type == "video"), None)
            if stream is not None:
                for candidate_rate in (
                    stream.average_rate,
                    stream.base_rate,
                    stream.guessed_rate,
                ):
                    if candidate_rate is None:
                        continue
                    candidate_fps = float(candidate_rate)
                    if (
                        min_fps <= candidate_fps <= max_fps
                        and abs(candidate_fps - clearly_invalid_fps) > 0.1
                    ):
                        return candidate_fps

                timestamps: list[float] = []
                decoded_frames = 0
                for frame in container.decode(stream):
                    decoded_frames += 1
                    if frame.pts is not None and frame.time_base is not None:
                        timestamps.append(float(frame.pts * frame.time_base))
                    if decoded_frames >= 300:
                        break

                if len(timestamps) >= 2:
                    deltas = [
                        current - previous
                        for previous, current in zip(timestamps, timestamps[1:])
                        if current > previous
                    ]
                    if deltas:
                        median_delta = statistics.median(deltas)
                        if median_delta > 0:
                            estimated_fps = 1.0 / median_delta
                            if min_fps <= estimated_fps <= max_fps:
                                return estimated_fps
    except Exception:
        pass

    capture = cv2.VideoCapture(str(video_path))
    fallback_fps = float(capture.get(cv2.CAP_PROP_FPS))
    capture.release()
    if (
        min_fps <= fallback_fps <= max_fps
        and abs(fallback_fps - clearly_invalid_fps) > 0.1
    ):
        return fallback_fps

    return 30.0

def _process_video_pose_sync(video_path: Path) -> None:
    _set_pose_job_step(video_path, "load_models")
    model, device = _get_pose_model()
    ball_detector = None
    with suppress(Exception):
        ball_detector = _get_ball_model()
    overlay_path = _pose_overlay_path(video_path)
    angles_path = _pose_angles_path(video_path)
    overlay_temp_path = overlay_path.with_name(f"{overlay_path.name}.tmp")
    angles_temp_path = angles_path.with_name(f"{angles_path.name}.tmp")

    _set_pose_job_step(video_path, "open_video")
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"Failed to open video for pose processing: {video_path}")

    fps = _infer_video_fps(video_path)

    frame_width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if frame_width <= 0 or frame_height <= 0:
        capture.release()
        raise RuntimeError("Invalid video dimensions")

    frame_rate = Fraction(str(fps)).limit_denominator(1000)
    if frame_rate.numerator <= 0 or frame_rate.denominator <= 0:
        frame_rate = Fraction(30, 1)
    frame_time_base = Fraction(frame_rate.denominator, frame_rate.numerator)

    _set_pose_job_step(video_path, "prepare_output")
    try:
        overlay_container = av.open(
            str(overlay_temp_path),
            mode="w",
            format="mp4",
            options={"movflags": "+faststart"},
        )
        overlay_stream = overlay_container.add_stream(
            "libx264",
            rate=frame_rate,
            options={
                "crf": "20",
                "preset": "medium",
                "profile": "high",
            },
        )
        overlay_stream.width = frame_width
        overlay_stream.height = frame_height
        overlay_stream.pix_fmt = "yuv420p"
    except Exception:
        capture.release()
        raise

    frames: list[dict[str, float | int | None]] = []
    frame_index = 0
    hard_lock_threshold = _get_ball_hard_lock_confidence_threshold()
    tracker_grace_frames = max(1, int(round(fps * _get_ball_tracker_grace_seconds())))
    tracking_state = VolleyballTrackingState(
        frames_since_hard_lock=tracker_grace_frames + 1
    )
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        total_frames = 0

    try:
        _set_pose_job_step(
            video_path,
            "process_frames",
            (
                f"frame 0/{total_frames}"
                if total_frames > 0
                else "frame 0"
            ),
        )
        while True:
            has_frame, frame = capture.read()
            if not has_frame:
                break

            result = predict_pose_frame(model, frame, device)

            annotated = result.plot(boxes=False, labels=False, probs=False)
            angle_measurements = empty_angle_measurements()
            head_point: tuple[float, float] | None = None
            arm_length_reference: float | None = None
            volleyball_measurements: dict[str, float | None] = {
                "volleyball_x": None,
                "volleyball_y": None,
                "volleyball_radius_px": None,
                "volleyball_confidence": None,
                "volleyball_tracker_confidence": None,
                "volleyball_tracking_source": None,
                "volleyball_hard_lock_threshold": round(hard_lock_threshold, 4),
                "volleyball_tracker_grace_remaining_sec": round(
                    max(
                        0.0,
                        (tracker_grace_frames - tracking_state.frames_since_hard_lock) / fps,
                    ),
                    4,
                ),
                "head_x": None,
                "head_y": None,
                "arm_length_px": None,
                "volleyball_height_to_head_arm_ratio": None,
                "volleyball_distance_to_head_arm_ratio": None,
            }

            person_keypoints = extract_primary_person_keypoints(result)
            (
                angle_measurements,
                head_point,
                arm_length_reference,
            ) = compute_person_pose_metrics(person_keypoints)
            if head_point is not None:
                volleyball_measurements["head_x"] = round(head_point[0], 2)
                volleyball_measurements["head_y"] = round(head_point[1], 2)
            if arm_length_reference is not None:
                volleyball_measurements["arm_length_px"] = round(arm_length_reference, 2)

            ball_detection = None
            if ball_detector is not None:
                try:
                    ball_detection = detect_ball(
                        ball_detector,
                        frame,
                        frame_width,
                        frame_height,
                    )
                except Exception:
                    ball_detection = None

            (
                selected_ball,
                tracker_confidence,
                tracking_source_code,
            ) = update_tracking_state_for_frame(
                frame,
                ball_detection,
                tracking_state,
                hard_lock_threshold=hard_lock_threshold,
                tracker_grace_frames=tracker_grace_frames,
            )

            if selected_ball is not None:
                ball_x = float(selected_ball["x"])
                ball_y = float(selected_ball["y"])
                ball_radius = float(selected_ball["radius"])
                ball_confidence = float(selected_ball.get("confidence", 0.0))
                volleyball_measurements = {
                    "volleyball_x": round(ball_x, 2),
                    "volleyball_y": round(ball_y, 2),
                    "volleyball_radius_px": round(ball_radius, 2),
                    "volleyball_confidence": round(ball_confidence, 4),
                    "volleyball_tracker_confidence": (
                        round(tracker_confidence, 4)
                        if tracker_confidence is not None
                        else None
                    ),
                    "volleyball_tracking_source": tracking_source_code,
                    "volleyball_hard_lock_threshold": round(hard_lock_threshold, 4),
                    "volleyball_tracker_grace_remaining_sec": round(
                        max(
                            0.0,
                            (
                                tracker_grace_frames
                                - tracking_state.frames_since_hard_lock
                            )
                            / fps,
                        ),
                        4,
                    ),
                    "head_x": volleyball_measurements["head_x"],
                    "head_y": volleyball_measurements["head_y"],
                    "arm_length_px": volleyball_measurements["arm_length_px"],
                    "volleyball_height_to_head_arm_ratio": None,
                    "volleyball_distance_to_head_arm_ratio": None,
                }

                (
                    volleyball_height_to_head_arm_ratio,
                    volleyball_distance_to_head_arm_ratio,
                ) = compute_volleyball_relative_metrics(
                    ball_x,
                    ball_y,
                    head_point,
                    arm_length_reference,
                )
                volleyball_measurements[
                    "volleyball_height_to_head_arm_ratio"
                ] = volleyball_height_to_head_arm_ratio
                volleyball_measurements[
                    "volleyball_distance_to_head_arm_ratio"
                ] = volleyball_distance_to_head_arm_ratio

                draw_center = (int(round(ball_x)), int(round(ball_y)))
                draw_radius = max(2, int(round(ball_radius)))
                cv2.circle(annotated, draw_center, draw_radius, (0, 215, 255), 2)
                cv2.circle(annotated, draw_center, 3, (0, 140, 255), -1)
                source_tag = (
                    "lock"
                    if tracking_source_code == 1.0
                    else ("track" if tracking_source_code == 2.0 else "detect")
                )
                cv2.putText(
                    annotated,
                    f"Volleyball {ball_confidence:.2f} {source_tag}",
                    (draw_center[0] + 6, max(16, draw_center[1] - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (0, 215, 255),
                    1,
                    cv2.LINE_AA,
                )
            else:
                volleyball_measurements["volleyball_tracking_source"] = tracking_source_code
                volleyball_measurements["volleyball_hard_lock_threshold"] = round(
                    hard_lock_threshold, 4
                )
                volleyball_measurements["volleyball_tracker_grace_remaining_sec"] = round(
                    max(0.0, (tracker_grace_frames - tracking_state.frames_since_hard_lock) / fps), 4
                )

            annotated_frame = av.VideoFrame.from_ndarray(annotated, format="bgr24")
            normalized_overlay_frame = annotated_frame.reformat(
                width=frame_width,
                height=frame_height,
                format="yuv420p",
            )
            normalized_overlay_frame.pts = frame_index
            normalized_overlay_frame.time_base = frame_time_base
            for packet in overlay_stream.encode(normalized_overlay_frame):
                overlay_container.mux(packet)
            frames.append(
                {
                    "frame_index": frame_index,
                    "time_sec": round(frame_index / fps, 4),
                    **angle_measurements,
                    **volleyball_measurements,
                }
            )
            frame_index += 1
            if frame_index % 30 == 0:
                if total_frames > 0:
                    percent = min(99, int((frame_index / total_frames) * 100))
                    detail = f"frame {frame_index}/{total_frames} ({percent}%)"
                else:
                    detail = f"frame {frame_index}"
                _set_pose_job_step(video_path, "process_frames", detail)
    finally:
        capture.release()
        _set_pose_job_step(video_path, "flush_encoder")
        for packet in overlay_stream.encode(None):
            overlay_container.mux(packet)
        overlay_container.close()

    _set_pose_job_step(
        video_path,
        "write_angles_json",
        f"{frame_index} frame{'s' if frame_index != 1 else ''}",
    )
    payload = {
        "video_name": video_path.name,
        "overlay_video_name": overlay_path.name,
        "generated_at_utc": _now_utc_iso(),
        "frame_count": frame_index,
        "fps": fps,
        "frames": frames,
    }
    try:
        angles_temp_path.write_text(json.dumps(payload), encoding="utf-8")
        _set_pose_job_step(video_path, "publish_outputs")
        angles_temp_path.replace(angles_path)
        overlay_temp_path.replace(overlay_path)
    except OSError as exc:
        raise RuntimeError(f"Failed to finalize pose outputs: {exc}") from exc
    finally:
        with suppress(OSError):
            if overlay_temp_path.exists():
                overlay_temp_path.unlink()
        with suppress(OSError):
            if angles_temp_path.exists():
                angles_temp_path.unlink()

def _pose_status_for_video(video_path: Path) -> dict[str, str | bool | None]:
    overlay_path = _pose_overlay_path(video_path)
    angles_path = _pose_angles_path(video_path)
    job = _get_pose_job_status(video_path)
    has_overlay = overlay_path.exists() and overlay_path.is_file()
    has_angles = angles_path.exists() and angles_path.is_file()

    if job is not None and job.get("status") in {"queued", "running"}:
        return {
            "pose_status": job.get("status"),
            "pose_error": None,
            "pose_step": job.get("step"),
            "pose_step_label": job.get("step_label"),
            "pose_step_detail": job.get("step_detail"),
            "has_pose_overlay": has_overlay,
            "has_pose_angles": has_angles,
            "pose_updated_at": job.get("updated_at"),
        }

    # If an overlay file is present, prefer serving it even if the latest
    # in-memory job status is failed.
    if has_overlay:
        pose_updated_at = datetime.fromtimestamp(
            overlay_path.stat().st_mtime, tz=timezone.utc
        ).isoformat()
        return {
            "pose_status": "completed",
            "pose_error": None,
            "pose_step": "completed",
            "pose_step_label": _pose_step_label("completed"),
            "pose_step_detail": None,
            "has_pose_overlay": has_overlay,
            "has_pose_angles": has_angles,
            "pose_updated_at": pose_updated_at,
        }

    if job is not None and job.get("status") == "failed":
        return {
            "pose_status": job.get("status"),
            "pose_error": job.get("error"),
            "pose_step": job.get("step"),
            "pose_step_label": job.get("step_label"),
            "pose_step_detail": job.get("step_detail"),
            "has_pose_overlay": has_overlay,
            "has_pose_angles": has_angles,
            "pose_updated_at": job.get("updated_at"),
        }

    return {
        "pose_status": "not_started",
        "pose_error": None,
        "pose_step": "not_started",
        "pose_step_label": _pose_step_label("not_started"),
        "pose_step_detail": None,
        "has_pose_overlay": False,
        "has_pose_angles": False,
        "pose_updated_at": None,
    }

async def _run_pose_processing_job(video_path: Path) -> None:
    _set_pose_job_status(video_path, "running", step="load_models")
    try:
        await asyncio.to_thread(_process_video_pose_sync, video_path)
    except Exception as exc:
        _set_pose_job_status(video_path, "failed", str(exc), step="failed")
        return
    _set_pose_job_status(video_path, "completed", step="completed")

def _enqueue_pose_processing(video_path: Path) -> None:
    existing = _get_pose_job_status(video_path)
    if existing is not None and existing.get("status") in {"queued", "running"}:
        return

    _set_pose_job_status(video_path, "queued", step="queued")
    asyncio.create_task(_run_pose_processing_job(video_path))

pose_overlay_path = _pose_overlay_path
pose_angles_path = _pose_angles_path
infer_video_fps = _infer_video_fps
enqueue_pose_processing = _enqueue_pose_processing
pose_status_for_video = _pose_status_for_video
clear_pose_job_status = _clear_pose_job_status
