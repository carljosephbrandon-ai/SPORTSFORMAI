import math
from typing import Any


def empty_angle_measurements() -> dict[str, float | None]:
    return {
        "left_elbow_deg": None,
        "right_elbow_deg": None,
        "left_shoulder_deg": None,
        "right_shoulder_deg": None,
        "left_knee_deg": None,
        "right_knee_deg": None,
        "left_hip_deg": None,
        "right_hip_deg": None,
        "waist_deg": None,
    }


def compute_person_pose_metrics(
    person_keypoints: Any | None,
) -> tuple[dict[str, float | None], tuple[float, float] | None, float | None]:
    angle_measurements = empty_angle_measurements()
    if person_keypoints is None:
        return angle_measurements, None, None

    angle_measurements["left_elbow_deg"] = _compute_joint_angle(person_keypoints, 5, 7, 9)
    angle_measurements["right_elbow_deg"] = _compute_joint_angle(person_keypoints, 6, 8, 10)
    angle_measurements["left_shoulder_deg"] = _compute_joint_angle(
        person_keypoints, 7, 5, 11
    )
    angle_measurements["right_shoulder_deg"] = _compute_joint_angle(
        person_keypoints, 8, 6, 12
    )
    angle_measurements["left_knee_deg"] = _compute_joint_angle(person_keypoints, 11, 13, 15)
    angle_measurements["right_knee_deg"] = _compute_joint_angle(person_keypoints, 12, 14, 16)
    angle_measurements["left_hip_deg"] = _compute_joint_angle(person_keypoints, 5, 11, 13)
    angle_measurements["right_hip_deg"] = _compute_joint_angle(person_keypoints, 6, 12, 14)

    shoulder_midpoint = _compute_midpoint(person_keypoints, 5, 6)
    hip_midpoint = _compute_midpoint(person_keypoints, 11, 12)
    knee_midpoint = _compute_midpoint(person_keypoints, 13, 14)
    angle_measurements["waist_deg"] = _compute_angle_from_xy_points(
        shoulder_midpoint,
        hip_midpoint,
        knee_midpoint,
    )

    head_point = _estimate_head_point(person_keypoints)
    arm_length_reference = _compute_arm_length_reference(person_keypoints)
    return angle_measurements, head_point, arm_length_reference


def compute_volleyball_relative_metrics(
    ball_x: float,
    ball_y: float,
    head_point: tuple[float, float] | None,
    arm_length_reference: float | None,
) -> tuple[float | None, float | None]:
    if (
        head_point is None
        or arm_length_reference is None
        or arm_length_reference <= 0
    ):
        return None, None

    vertical_offset_px = head_point[1] - ball_y
    euclidean_distance_px = math.hypot(ball_x - head_point[0], ball_y - head_point[1])
    return (
        round(vertical_offset_px / arm_length_reference, 4),
        round(euclidean_distance_px / arm_length_reference, 4),
    )


def _compute_joint_angle(
    keypoints: Any,
    point_a_idx: int,
    vertex_idx: int,
    point_c_idx: int,
    min_confidence: float = 0.2,
) -> float | None:
    required_max_index = max(point_a_idx, vertex_idx, point_c_idx)
    if len(keypoints) <= required_max_index:
        return None

    point_a = keypoints[point_a_idx]
    vertex = keypoints[vertex_idx]
    point_c = keypoints[point_c_idx]

    if point_a.shape[0] < 2 or vertex.shape[0] < 2 or point_c.shape[0] < 2:
        return None

    point_a_conf = point_a[2] if point_a.shape[0] >= 3 else 1.0
    vertex_conf = vertex[2] if vertex.shape[0] >= 3 else 1.0
    point_c_conf = point_c[2] if point_c.shape[0] >= 3 else 1.0
    if min(point_a_conf, vertex_conf, point_c_conf) < min_confidence:
        return None

    vector_ab_x = point_a[0] - vertex[0]
    vector_ab_y = point_a[1] - vertex[1]
    vector_cb_x = point_c[0] - vertex[0]
    vector_cb_y = point_c[1] - vertex[1]

    vector_ab_norm = math.hypot(float(vector_ab_x), float(vector_ab_y))
    vector_cb_norm = math.hypot(float(vector_cb_x), float(vector_cb_y))
    if vector_ab_norm == 0 or vector_cb_norm == 0:
        return None

    dot_value = float(vector_ab_x * vector_cb_x + vector_ab_y * vector_cb_y)
    cosine = dot_value / (vector_ab_norm * vector_cb_norm)
    cosine = max(-1.0, min(1.0, cosine))
    return round(math.degrees(math.acos(cosine)), 2)


def _compute_midpoint(
    keypoints: Any, first_idx: int, second_idx: int, min_confidence: float = 0.2
) -> tuple[float, float] | None:
    required_max_index = max(first_idx, second_idx)
    if len(keypoints) <= required_max_index:
        return None

    first_point = keypoints[first_idx]
    second_point = keypoints[second_idx]
    if first_point.shape[0] < 2 or second_point.shape[0] < 2:
        return None

    first_conf = first_point[2] if first_point.shape[0] >= 3 else 1.0
    second_conf = second_point[2] if second_point.shape[0] >= 3 else 1.0
    if min(first_conf, second_conf) < min_confidence:
        return None

    midpoint_x = float(first_point[0] + second_point[0]) / 2.0
    midpoint_y = float(first_point[1] + second_point[1]) / 2.0
    return (midpoint_x, midpoint_y)


def _compute_angle_from_xy_points(
    point_a: tuple[float, float] | None,
    vertex: tuple[float, float] | None,
    point_c: tuple[float, float] | None,
) -> float | None:
    if point_a is None or vertex is None or point_c is None:
        return None

    vector_ab_x = point_a[0] - vertex[0]
    vector_ab_y = point_a[1] - vertex[1]
    vector_cb_x = point_c[0] - vertex[0]
    vector_cb_y = point_c[1] - vertex[1]

    vector_ab_norm = math.hypot(vector_ab_x, vector_ab_y)
    vector_cb_norm = math.hypot(vector_cb_x, vector_cb_y)
    if vector_ab_norm == 0 or vector_cb_norm == 0:
        return None

    dot_value = vector_ab_x * vector_cb_x + vector_ab_y * vector_cb_y
    cosine = dot_value / (vector_ab_norm * vector_cb_norm)
    cosine = max(-1.0, min(1.0, cosine))
    return round(math.degrees(math.acos(cosine)), 2)


def _distance_xy(
    first_point: tuple[float, float] | None, second_point: tuple[float, float] | None
) -> float | None:
    if first_point is None or second_point is None:
        return None
    return math.hypot(first_point[0] - second_point[0], first_point[1] - second_point[1])


def _get_keypoint_xy(
    keypoints: Any, point_idx: int, min_confidence: float = 0.2
) -> tuple[float, float] | None:
    if len(keypoints) <= point_idx:
        return None

    point = keypoints[point_idx]
    if point.shape[0] < 2:
        return None

    confidence = point[2] if point.shape[0] >= 3 else 1.0
    if confidence < min_confidence:
        return None

    return (float(point[0]), float(point[1]))


def _estimate_head_point(
    keypoints: Any, min_confidence: float = 0.2
) -> tuple[float, float] | None:
    nose = _get_keypoint_xy(keypoints, 0, min_confidence=min_confidence)
    if nose is not None:
        return nose

    face_points = [
        _get_keypoint_xy(keypoints, idx, min_confidence=min_confidence)
        for idx in (1, 2, 3, 4)
    ]
    valid_face_points = [point for point in face_points if point is not None]
    if not valid_face_points:
        return None

    mean_x = sum(point[0] for point in valid_face_points) / len(valid_face_points)
    mean_y = sum(point[1] for point in valid_face_points) / len(valid_face_points)
    return (mean_x, mean_y)


def _compute_arm_length_reference(
    keypoints: Any, min_confidence: float = 0.2
) -> float | None:
    candidate_lengths: list[float] = []

    left_shoulder = _get_keypoint_xy(keypoints, 5, min_confidence=min_confidence)
    left_elbow = _get_keypoint_xy(keypoints, 7, min_confidence=min_confidence)
    left_wrist = _get_keypoint_xy(keypoints, 9, min_confidence=min_confidence)
    right_shoulder = _get_keypoint_xy(keypoints, 6, min_confidence=min_confidence)
    right_elbow = _get_keypoint_xy(keypoints, 8, min_confidence=min_confidence)
    right_wrist = _get_keypoint_xy(keypoints, 10, min_confidence=min_confidence)

    for shoulder, elbow, wrist in (
        (left_shoulder, left_elbow, left_wrist),
        (right_shoulder, right_elbow, right_wrist),
    ):
        full_arm = _distance_xy(shoulder, wrist)
        if full_arm is not None and full_arm > 0:
            candidate_lengths.append(full_arm)
            continue

        upper_arm = _distance_xy(shoulder, elbow)
        lower_arm = _distance_xy(elbow, wrist)
        if upper_arm is not None and lower_arm is not None and upper_arm > 0 and lower_arm > 0:
            candidate_lengths.append(upper_arm + lower_arm)

    if not candidate_lengths:
        return None

    return sum(candidate_lengths) / len(candidate_lengths)
