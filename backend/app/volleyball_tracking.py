import math
import os
from dataclasses import dataclass
from threading import Lock
from typing import Any

import cv2

from .config import HF_TOKEN
from .detector_settings import (
    VALID_BALL_BACKENDS,
    build_ball_detector_settings_response,
    load_ball_detector_settings,
    save_ball_detector_settings,
)

ball_model_lock = Lock()
ball_model: Any | None = None


@dataclass
class VolleyballTrackingState:
    tracked_ball_center: tuple[float, float] | None = None
    tracked_ball_radius: float | None = None
    template_tracker_state: dict[str, Any] | None = None
    frames_since_hard_lock: int = 0


def _coerce_confidence(value: Any, fallback: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        parsed = fallback
    return max(0.0, min(1.0, parsed))


def reset_ball_model_cache() -> None:
    global ball_model
    with ball_model_lock:
        ball_model = None


def get_current_ball_detector_settings() -> dict[str, Any]:
    return build_ball_detector_settings_response()


def update_ball_detector_settings(
    *,
    backend: str,
    owlv2_confidence: float | None,
    grounding_dino_confidence: float | None,
) -> dict[str, Any]:
    current_settings = load_ball_detector_settings()
    updated = dict(current_settings)

    normalized_backend = str(backend).strip().lower()
    if normalized_backend not in VALID_BALL_BACKENDS:
        raise ValueError("Invalid detector backend. Use 'owlv2' or 'grounding_dino'.")
    updated["backend"] = normalized_backend

    if owlv2_confidence is not None:
        updated["owlv2_confidence"] = _coerce_confidence(
            owlv2_confidence, float(current_settings["owlv2_confidence"])
        )
    if grounding_dino_confidence is not None:
        updated["grounding_dino_confidence"] = _coerce_confidence(
            grounding_dino_confidence,
            float(current_settings["grounding_dino_confidence"]),
        )

    save_ball_detector_settings(updated)
    reset_ball_model_cache()
    return build_ball_detector_settings_response()


def get_ball_detector_backend() -> str:
    settings = load_ball_detector_settings()
    backend = str(settings.get("backend", "grounding_dino")).strip().lower()
    if backend not in VALID_BALL_BACKENDS:
        return "grounding_dino"
    return backend


def _get_grounding_dino_threshold() -> float:
    settings = load_ball_detector_settings()
    return _coerce_confidence(settings.get("grounding_dino_confidence"), 0.32)


def _get_grounding_dino_text_threshold() -> float:
    raw_value = os.getenv("SPORTSFORMAI_BALL_GROUNDING_DINO_TEXT_THRESHOLD", "0.1")
    return _coerce_confidence(raw_value, 0.1)


def _get_owlv2_threshold() -> float:
    settings = load_ball_detector_settings()
    return _coerce_confidence(settings.get("owlv2_confidence"), 0.3)


def get_ball_model() -> Any:
    global ball_model

    with ball_model_lock:
        if ball_model is None:
            try:
                import torch
                from transformers import (
                    AutoModelForZeroShotObjectDetection,
                    AutoProcessor,
                    Owlv2ForObjectDetection,
                    Owlv2Processor,
                )
            except Exception as exc:
                raise RuntimeError(
                    "Ball tracking dependencies missing. Install transformers and torch."
                ) from exc

            backend = get_ball_detector_backend()
            preferred_device = os.getenv("SPORTSFORMAI_BALL_DEVICE", "").strip()
            if preferred_device:
                detector_device = preferred_device
            else:
                detector_device = "cuda:0" if torch.cuda.is_available() else "cpu"

            if backend == "grounding_dino":
                model_name = os.getenv(
                    "SPORTSFORMAI_BALL_GROUNDING_DINO_MODEL",
                    "IDEA-Research/grounding-dino-base",
                )
                model_load_kwargs: dict[str, Any] = {"torch_dtype": torch.float32}
                processor_load_kwargs: dict[str, Any] = {}
                if HF_TOKEN:
                    model_load_kwargs["token"] = HF_TOKEN
                    processor_load_kwargs["token"] = HF_TOKEN
                model = AutoModelForZeroShotObjectDetection.from_pretrained(
                    model_name,
                    **model_load_kwargs,
                )
                model.to(detector_device)
                processor = AutoProcessor.from_pretrained(
                    model_name,
                    **processor_load_kwargs,
                )
                text_query = os.getenv(
                    "SPORTSFORMAI_BALL_GROUNDING_DINO_QUERY",
                    "a volleyball. a sports ball. a ball.",
                ).strip()
                if not text_query:
                    text_query = "a volleyball. a sports ball. a ball."
                ball_model = {
                    "backend": backend,
                    "model": model,
                    "processor": processor,
                    "device": detector_device,
                    "model_name": model_name,
                    "query": text_query,
                    "score_threshold": _get_grounding_dino_threshold(),
                    "text_threshold": _get_grounding_dino_text_threshold(),
                }
            else:
                model_name = os.getenv(
                    "SPORTSFORMAI_BALL_DETECTOR_MODEL",
                    "google/owlv2-base-patch16-ensemble",
                )
                model_load_kwargs = {
                    "torch_dtype": (
                        torch.bfloat16
                        if str(detector_device).startswith("cuda")
                        else torch.float32
                    )
                }
                processor_load_kwargs: dict[str, Any] = {}
                if HF_TOKEN:
                    model_load_kwargs["token"] = HF_TOKEN
                    processor_load_kwargs["token"] = HF_TOKEN
                model = Owlv2ForObjectDetection.from_pretrained(
                    model_name, **model_load_kwargs
                )
                model.to(detector_device)
                processor = Owlv2Processor.from_pretrained(
                    model_name, **processor_load_kwargs
                )

                raw_labels = os.getenv(
                    "SPORTSFORMAI_BALL_LABELS",
                    "a volleyball,a sports ball,a ball",
                )
                text_labels = [
                    label.strip() for label in raw_labels.split(",") if label.strip()
                ] or ["a volleyball", "a sports ball", "a ball"]
                ball_model = {
                    "backend": backend,
                    "model": model,
                    "processor": processor,
                    "device": detector_device,
                    "model_name": model_name,
                    "text_labels": text_labels,
                    "score_threshold": _get_owlv2_threshold(),
                }

        return ball_model


def get_ball_hard_lock_confidence_threshold() -> float:
    raw_value = os.getenv("SPORTSFORMAI_BALL_HARD_LOCK_CONF", "0.6")
    return _coerce_confidence(raw_value, 0.6)


def get_ball_tracker_grace_seconds() -> float:
    raw_value = os.getenv("SPORTSFORMAI_BALL_TRACKER_GRACE_SEC", "1.0")
    try:
        parsed = float(raw_value)
    except (TypeError, ValueError):
        parsed = 1.0
    return max(0.1, min(5.0, parsed))


def detect_ball_with_owlv2(
    detector_bundle: dict[str, Any],
    frame_bgr: Any,
    frame_width: int,
    frame_height: int,
) -> dict[str, float] | None:
    model = detector_bundle["model"]
    processor = detector_bundle["processor"]
    device = detector_bundle["device"]

    try:
        import torch
        from PIL import Image
    except Exception:
        return None

    try:
        rgb_frame = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb_frame)
        text_labels = detector_bundle.get("text_labels") or [
            "a volleyball",
            "a sports ball",
            "a ball",
        ]
        score_threshold = float(detector_bundle.get("score_threshold", 0.05))
        inputs = processor(
            text=[text_labels],
            images=image,
            return_tensors="pt",
        )
        inputs = {key: value.to(device) for key, value in inputs.items()}
        with torch.no_grad():
            outputs = model(**inputs)
        target_sizes = torch.tensor([image.size[::-1]], device=device)
        post_processed = processor.post_process_grounded_object_detection(
            outputs=outputs,
            target_sizes=target_sizes,
            threshold=score_threshold,
            text_labels=[text_labels],
        )[0]

        scores = post_processed["scores"].detach().cpu().tolist()
        if not scores:
            return None

        labels = post_processed["labels"].detach().cpu().tolist()
        boxes = post_processed["boxes"].detach().cpu().tolist()
        best_idx = max(range(len(scores)), key=lambda idx: scores[idx])
        x1, y1, x2, y2 = [float(value) for value in boxes[best_idx]]
        center_x = (x1 + x2) / 2.0
        center_y = (y1 + y2) / 2.0
        radius = max(2.0, min(abs(x2 - x1), abs(y2 - y1)) / 2.0)
        confidence = float(scores[best_idx])

        label_name = None
        if labels:
            try:
                label_idx = int(labels[best_idx])
            except (TypeError, ValueError):
                label_idx = None
            if (
                label_idx is not None
                and isinstance(text_labels, list)
                and 0 <= label_idx < len(text_labels)
            ):
                label_name = text_labels[label_idx]
        payload = {
            "x": center_x,
            "y": center_y,
            "radius": radius,
            "confidence": confidence,
            "label": label_name,
        }
        return _parse_ball_detection_payload(payload, frame_width, frame_height)
    except Exception:
        return None


def detect_ball_with_grounding_dino(
    detector_bundle: dict[str, Any],
    frame_bgr: Any,
    frame_width: int,
    frame_height: int,
) -> dict[str, float] | None:
    model = detector_bundle["model"]
    processor = detector_bundle["processor"]
    device = detector_bundle["device"]
    query = detector_bundle.get("query") or "a volleyball. a sports ball. a ball."
    score_threshold = float(detector_bundle.get("score_threshold", 0.32))
    text_threshold = float(detector_bundle.get("text_threshold", 0.1))

    try:
        import torch
        from PIL import Image
    except Exception:
        return None

    try:
        rgb_frame = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb_frame)
        inputs = processor(images=image, text=query, return_tensors="pt")
        inputs = {key: value.to(device) for key, value in inputs.items()}
        with torch.no_grad():
            outputs = model(**inputs)

        try:
            post_processed = processor.post_process_grounded_object_detection(
                outputs=outputs,
                input_ids=inputs.get("input_ids"),
                threshold=score_threshold,
                text_threshold=text_threshold,
                target_sizes=[image.size[::-1]],
            )[0]
        except TypeError:
            post_processed = processor.post_process_grounded_object_detection(
                outputs,
                inputs.get("input_ids"),
                box_threshold=score_threshold,
                text_threshold=text_threshold,
                target_sizes=[image.size[::-1]],
            )[0]

        scores = post_processed["scores"].detach().cpu().tolist()
        if not scores:
            return None

        boxes = post_processed["boxes"].detach().cpu().tolist()
        labels = list(post_processed.get("labels", []))
        best_idx = max(range(len(scores)), key=lambda idx: scores[idx])
        x1, y1, x2, y2 = [float(value) for value in boxes[best_idx]]
        center_x = (x1 + x2) / 2.0
        center_y = (y1 + y2) / 2.0
        radius = max(2.0, min(abs(x2 - x1), abs(y2 - y1)) / 2.0)
        confidence = float(scores[best_idx])
        best_label = labels[best_idx] if labels and best_idx < len(labels) else None
        if isinstance(best_label, (list, tuple)):
            best_label = " ".join(str(item) for item in best_label)
        payload = {
            "x": center_x,
            "y": center_y,
            "radius": radius,
            "confidence": confidence,
            "label": str(best_label) if best_label is not None else None,
        }
        return _parse_ball_detection_payload(payload, frame_width, frame_height)
    except Exception:
        return None


def detect_ball(
    detector_bundle: dict[str, Any],
    frame_bgr: Any,
    frame_width: int,
    frame_height: int,
) -> dict[str, float] | None:
    backend = str(detector_bundle.get("backend", "owlv2")).strip().lower()
    if backend == "grounding_dino":
        return detect_ball_with_grounding_dino(
            detector_bundle,
            frame_bgr,
            frame_width,
            frame_height,
        )
    return detect_ball_with_owlv2(
        detector_bundle,
        frame_bgr,
        frame_width,
        frame_height,
    )


def initialize_ball_template_tracker(
    frame_bgr: Any, detection: dict[str, float]
) -> dict[str, Any] | None:
    center_x = float(detection["x"])
    center_y = float(detection["y"])
    radius = float(detection["radius"])
    frame_height, frame_width = frame_bgr.shape[:2]

    half_size = max(8, int(round(radius * 1.8)))
    x1 = max(0, int(round(center_x)) - half_size)
    y1 = max(0, int(round(center_y)) - half_size)
    x2 = min(frame_width, int(round(center_x)) + half_size)
    y2 = min(frame_height, int(round(center_y)) + half_size)

    if x2 - x1 < 8 or y2 - y1 < 8:
        return None

    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    template = gray[y1:y2, x1:x2]
    if template.size == 0:
        return None

    return {
        "bbox": (x1, y1, x2 - x1, y2 - y1),
        "template_gray": template,
        "radius": max(2.0, radius),
    }


def update_ball_template_tracker(
    frame_bgr: Any,
    tracker_state: dict[str, Any],
    previous_center: tuple[float, float] | None,
) -> dict[str, float] | None:
    if tracker_state is None:
        return None

    template = tracker_state.get("template_gray")
    bbox = tracker_state.get("bbox")
    if template is None or bbox is None:
        return None

    x, y, width, height = [int(value) for value in bbox]
    frame_height, frame_width = frame_bgr.shape[:2]
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)

    search_margin = max(width, height) * 2
    center_x = x + width // 2
    center_y = y + height // 2
    sx1 = max(0, center_x - search_margin)
    sy1 = max(0, center_y - search_margin)
    sx2 = min(frame_width, center_x + search_margin)
    sy2 = min(frame_height, center_y + search_margin)
    search_roi = gray[sy1:sy2, sx1:sx2]

    template_height, template_width = template.shape[:2]
    if (
        search_roi.shape[0] < template_height
        or search_roi.shape[1] < template_width
        or template_height < 4
        or template_width < 4
    ):
        return None

    match_result = cv2.matchTemplate(search_roi, template, cv2.TM_CCOEFF_NORMED)
    _, match_confidence, _, max_loc = cv2.minMaxLoc(match_result)
    if match_confidence < 0.28:
        return None

    new_x = sx1 + int(max_loc[0])
    new_y = sy1 + int(max_loc[1])
    new_w = template_width
    new_h = template_height
    tracker_state["bbox"] = (new_x, new_y, new_w, new_h)

    patch = gray[new_y : new_y + new_h, new_x : new_x + new_w]
    if patch.shape == template.shape:
        tracker_state["template_gray"] = cv2.addWeighted(template, 0.78, patch, 0.22, 0)

    tracked_center_x = float(new_x + (new_w / 2.0))
    tracked_center_y = float(new_y + (new_h / 2.0))
    tracked_radius = float(max(2.0, tracker_state.get("radius", min(new_w, new_h) / 2.0)))

    if previous_center is not None:
        temporal_distance = math.hypot(
            tracked_center_x - previous_center[0],
            tracked_center_y - previous_center[1],
        )
        max_distance = math.hypot(frame_width, frame_height) * 0.25
        if temporal_distance > max_distance:
            return None

    return {
        "x": tracked_center_x,
        "y": tracked_center_y,
        "radius": tracked_radius,
        "confidence": float(max(0.08, min(0.75, match_confidence))),
    }


def update_tracking_state_for_frame(
    frame_bgr: Any,
    detected_ball: dict[str, float] | None,
    tracking_state: VolleyballTrackingState,
    *,
    hard_lock_threshold: float,
    tracker_grace_frames: int,
) -> tuple[dict[str, float] | None, float | None, float]:
    hard_lock_detection = None
    if detected_ball is not None and float(detected_ball["confidence"]) >= hard_lock_threshold:
        hard_lock_detection = detected_ball

    selected_ball = None
    tracker_confidence = None
    tracking_source_code = 0.0  # 0 none, 1 detector hard lock, 2 tracker, 3 detector soft

    if hard_lock_detection is not None:
        selected_ball = hard_lock_detection
        tracking_state.tracked_ball_center = (
            float(hard_lock_detection["x"]),
            float(hard_lock_detection["y"]),
        )
        tracking_state.tracked_ball_radius = float(hard_lock_detection["radius"])
        tracker_seed = initialize_ball_template_tracker(frame_bgr, hard_lock_detection)
        if tracker_seed is not None:
            tracking_state.template_tracker_state = tracker_seed
        tracking_state.frames_since_hard_lock = 0
        tracking_source_code = 1.0
    else:
        tracking_state.frames_since_hard_lock += 1
        if (
            tracking_state.template_tracker_state is not None
            and tracking_state.frames_since_hard_lock <= tracker_grace_frames
        ):
            tracker_candidate = update_ball_template_tracker(
                frame_bgr,
                tracking_state.template_tracker_state,
                tracking_state.tracked_ball_center,
            )
            if tracker_candidate is not None:
                selected_ball = tracker_candidate
                tracking_state.tracked_ball_center = (
                    float(tracker_candidate["x"]),
                    float(tracker_candidate["y"]),
                )
                tracking_state.tracked_ball_radius = float(tracker_candidate["radius"])
                tracker_confidence = float(tracker_candidate.get("confidence", 0.0))
                tracking_source_code = 2.0
        elif tracking_state.frames_since_hard_lock > tracker_grace_frames:
            tracking_state.template_tracker_state = None

        if selected_ball is None and detected_ball is not None:
            selected_ball = detected_ball
            tracking_state.tracked_ball_center = (
                float(detected_ball["x"]),
                float(detected_ball["y"]),
            )
            tracking_state.tracked_ball_radius = float(detected_ball["radius"])
            if tracking_state.template_tracker_state is None:
                tracker_seed = initialize_ball_template_tracker(frame_bgr, detected_ball)
                if tracker_seed is not None:
                    tracking_state.template_tracker_state = tracker_seed
            tracking_source_code = 3.0

    return selected_ball, tracker_confidence, tracking_source_code


def _parse_ball_detection_payload(
    payload: dict[str, Any],
    frame_width: int,
    frame_height: int,
) -> dict[str, float] | None:
    if payload is None:
        return None

    try:
        center_x = payload.get("x")
        center_y = payload.get("y")
        radius = payload.get("radius")
        confidence = payload.get("confidence", 0.6)

        if center_x is None or center_y is None or radius is None:
            return None

        center_x = float(center_x)
        center_y = float(center_y)
        radius = float(radius)
        confidence = float(confidence)
    except Exception:
        return None

    if not math.isfinite(center_x) or not math.isfinite(center_y) or not math.isfinite(radius):
        return None
    if radius <= 1.0:
        return None

    center_x = max(0.0, min(center_x, float(frame_width - 1)))
    center_y = max(0.0, min(center_y, float(frame_height - 1)))
    radius = max(2.0, min(radius, float(min(frame_width, frame_height)) * 0.25))
    confidence = max(0.0, min(confidence, 1.0))

    return {
        "x": center_x,
        "y": center_y,
        "radius": radius,
        "confidence": confidence,
    }
