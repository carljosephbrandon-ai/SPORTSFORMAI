import json
import os
from pathlib import Path
from threading import Lock
from typing import Any

from .config import BACKEND_DIR

SETTINGS_PATH = BACKEND_DIR / "ball_detector_settings.json"
VALID_BALL_BACKENDS = {"owlv2", "grounding_dino"}

_settings_lock = Lock()


def _coerce_float(
    value: Any,
    default_value: float,
    *,
    min_value: float = 0.0,
    max_value: float = 1.0,
) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        parsed = default_value
    return max(min_value, min(max_value, parsed))


def get_default_ball_detector_settings() -> dict[str, float | str]:
    default_backend = str(
        os.getenv("SPORTSFORMAI_BALL_DETECTOR_BACKEND", "grounding_dino")
    ).strip().lower()
    if default_backend not in VALID_BALL_BACKENDS:
        default_backend = "grounding_dino"

    return {
        "backend": default_backend,
        "owlv2_confidence": _coerce_float(
            os.getenv("SPORTSFORMAI_BALL_CONF_THRESHOLD", "0.3"),
            0.3,
        ),
        "grounding_dino_confidence": _coerce_float(
            os.getenv("SPORTSFORMAI_BALL_GROUNDING_DINO_CONF_THRESHOLD", "0.32"),
            0.32,
        ),
    }


def _normalize_detector_settings(
    payload: dict[str, Any], defaults: dict[str, float | str]
) -> dict[str, float | str]:
    backend = str(payload.get("backend", defaults["backend"])).strip().lower()
    if backend not in VALID_BALL_BACKENDS:
        backend = str(defaults["backend"])

    return {
        "backend": backend,
        "owlv2_confidence": _coerce_float(
            payload.get("owlv2_confidence"), float(defaults["owlv2_confidence"])
        ),
        "grounding_dino_confidence": _coerce_float(
            payload.get("grounding_dino_confidence"),
            float(defaults["grounding_dino_confidence"]),
        ),
    }


def load_ball_detector_settings() -> dict[str, float | str]:
    defaults = get_default_ball_detector_settings()
    with _settings_lock:
        if not SETTINGS_PATH.exists():
            return dict(defaults)

        try:
            raw_payload = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return dict(defaults)

        if not isinstance(raw_payload, dict):
            return dict(defaults)
        return _normalize_detector_settings(raw_payload, defaults)


def save_ball_detector_settings(payload: dict[str, Any]) -> dict[str, float | str]:
    defaults = get_default_ball_detector_settings()
    normalized = _normalize_detector_settings(payload, defaults)
    with _settings_lock:
        SETTINGS_PATH.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
    return normalized


def build_ball_detector_settings_response() -> dict[str, Any]:
    defaults = get_default_ball_detector_settings()
    current = load_ball_detector_settings()
    return {
        "settings_file": str(SETTINGS_PATH),
        "backend": current["backend"],
        "owlv2_confidence": current["owlv2_confidence"],
        "grounding_dino_confidence": current["grounding_dino_confidence"],
        "defaults": {
            "backend": defaults["backend"],
            "owlv2_confidence": defaults["owlv2_confidence"],
            "grounding_dino_confidence": defaults["grounding_dino_confidence"],
        },
    }
