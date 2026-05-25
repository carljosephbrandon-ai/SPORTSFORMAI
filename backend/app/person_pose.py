from threading import Lock
from typing import Any

pose_model_lock = Lock()
pose_model: Any | None = None
pose_model_device: str | None = None


def get_pose_model() -> tuple[Any, str]:
    global pose_model, pose_model_device

    with pose_model_lock:
        if pose_model is None:
            try:
                import torch
                from ultralytics import YOLO
            except Exception as exc:
                raise RuntimeError(
                    "Pose dependencies missing. Install torch and ultralytics."
                ) from exc

            pose_model_device = "cuda:0" if torch.cuda.is_available() else "cpu"
            pose_model = YOLO("yolov8m-pose.pt")
            pose_model.to(pose_model_device)

        if pose_model_device is None:
            pose_model_device = "cpu"

        return pose_model, pose_model_device


def predict_pose_frame(
    model: Any,
    frame_bgr: Any,
    device: str,
    *,
    conf: float = 0.25,
    imgsz: int = 960,
) -> Any:
    return model.predict(
        source=frame_bgr,
        conf=conf,
        device=device,
        imgsz=imgsz,
        verbose=False,
    )[0]


def extract_primary_person_keypoints(result: Any) -> Any | None:
    keypoints_data = getattr(result.keypoints, "data", None)
    if keypoints_data is None or len(keypoints_data) == 0:
        return None

    keypoints_np = keypoints_data.cpu().numpy()
    best_person_idx = 0
    if keypoints_np.shape[0] > 1 and keypoints_np.shape[2] >= 3:
        mean_conf = keypoints_np[:, :, 2].mean(axis=1)
        best_person_idx = int(mean_conf.argmax())
    return keypoints_np[best_person_idx]
