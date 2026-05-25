from typing import Any

from fastapi import APIRouter, File, UploadFile

from .media import (
    delete_user_video,
    get_user_pose_angles,
    get_user_pose_overlay_file,
    get_user_video_file,
    list_user_videos,
    process_user_video_pose,
    upload_user_recording,
)
from .schemas import (
    CreateUserRequest,
    SetGoldenTemplateRequest,
    UpdateBallDetectorSettingsRequest,
)
from .settings import get_ball_detector_settings, set_ball_detector_settings
from .users import create_user, list_users, set_golden_template

api_router = APIRouter()


@api_router.get("/api/users")
def list_users_route() -> list[dict[str, str | None]]:
    return list_users()


@api_router.post("/api/users")
def create_user_route(payload: CreateUserRequest):
    return create_user(payload)


@api_router.get("/api/users/{user_uid}/videos")
def list_user_videos_route(user_uid: str) -> dict[str, object]:
    return list_user_videos(user_uid)


@api_router.get("/api/users/{user_uid}/videos/{video_name}/raw")
def get_user_video_file_route(user_uid: str, video_name: str):
    return get_user_video_file(user_uid, video_name)


@api_router.get("/api/users/{user_uid}/videos/{video_name}/pose-overlay")
def get_user_pose_overlay_file_route(user_uid: str, video_name: str):
    return get_user_pose_overlay_file(user_uid, video_name)


@api_router.get("/api/users/{user_uid}/videos/{video_name}/pose-angles")
def get_user_pose_angles_route(user_uid: str, video_name: str) -> dict[str, Any]:
    return get_user_pose_angles(user_uid, video_name)


@api_router.post("/api/users/{user_uid}/videos/{video_name}/pose/process")
async def process_user_video_pose_route(user_uid: str, video_name: str) -> dict[str, Any]:
    return await process_user_video_pose(user_uid, video_name)


@api_router.post("/api/users/{user_uid}/recordings/upload")
async def upload_user_recording_route(
    user_uid: str, file: UploadFile = File(...)
) -> dict[str, str | int]:
    return await upload_user_recording(user_uid, file)


@api_router.delete("/api/users/{user_uid}/videos")
def delete_user_video_route(user_uid: str, video_name: str) -> dict[str, str | bool]:
    return delete_user_video(user_uid, video_name)


@api_router.post("/api/users/{user_uid}/golden-template")
def set_golden_template_route(user_uid: str, payload: SetGoldenTemplateRequest):
    return set_golden_template(user_uid, payload)


@api_router.get("/api/settings/ball-detector")
def get_ball_detector_settings_route() -> dict[str, object]:
    return get_ball_detector_settings()


@api_router.put("/api/settings/ball-detector")
def set_ball_detector_settings_route(
    payload: UpdateBallDetectorSettingsRequest,
) -> dict[str, object]:
    return set_ball_detector_settings(payload)
