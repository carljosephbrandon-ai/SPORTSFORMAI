from fastapi import HTTPException

from .schemas import UpdateBallDetectorSettingsRequest
from .volleyball_tracking import (
    get_current_ball_detector_settings,
    update_ball_detector_settings,
)


def get_ball_detector_settings() -> dict[str, object]:
    return get_current_ball_detector_settings()


def set_ball_detector_settings(
    payload: UpdateBallDetectorSettingsRequest,
) -> dict[str, object]:
    try:
        return update_ball_detector_settings(
            backend=payload.backend,
            owlv2_confidence=payload.owlv2_confidence,
            grounding_dino_confidence=payload.grounding_dino_confidence,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
