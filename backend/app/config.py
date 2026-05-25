import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _load_backend_env() -> None:
    env_path = BACKEND_DIR / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_backend_env()

RECORDINGS_DIR = Path(__file__).resolve().parents[1] / "recordings"
POSE_OVERLAY_SUFFIX = "_pose_overlay.mp4"
POSE_ANGLES_SUFFIX = "_pose_angles.json"
DB_HOST = os.getenv("SPORTSFORMAI_DB_HOST", "localhost")
DB_PORT = int(os.getenv("SPORTSFORMAI_DB_PORT", "5432"))
DB_NAME = os.getenv("SPORTSFORMAI_DB_NAME", "sportsformai")
DB_USER = os.getenv("SPORTSFORMAI_DB_USER", "postgres")
DB_PASSWORD = os.getenv("SPORTSFORMAI_DB_PASSWORD", "postgres")
HF_TOKEN_NAME = os.getenv("SPORTSFORMAI_HF_TOKEN_NAME", "")
HF_TOKEN = os.getenv("SPORTSFORMAI_HF_TOKEN", "") or os.getenv(
    "HUGGINGFACE_HUB_TOKEN", ""
)
POSE_STEP_LABELS = {
    "not_started": "Pose not started",
    "queued": "Queued",
    "load_models": "Loading models",
    "open_video": "Opening video",
    "prepare_output": "Preparing output",
    "process_frames": "Processing frames",
    "flush_encoder": "Flushing encoder",
    "write_angles_json": "Writing angle series",
    "publish_outputs": "Publishing files",
    "completed": "Pose ready",
    "failed": "Pose failed",
}
