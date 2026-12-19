"""Coordinate conversions shared by evaluator and agents."""

import numpy as np


def fl_to_rf(pts: np.ndarray) -> np.ndarray:
    """Convert agent-local `[front, left]` -> evaluator `get_pred_poses` input `[right, forward]`.

    Verified directly against `PointGoalEvaluator.get_pred_poses`:
      wp[:, 0] *= -1; wp[:, [0, 1]] = wp[:, [1, 0]]
      => [right, forward] -> [-right, forward] -> [forward, -right] = [forward, left]
      which multiplies `cur_pose[:3, :3]` (col0=forward, col1=left).
    """
    arr = np.asarray(pts, dtype=np.float32)
    single = arr.ndim == 1
    if single:
        arr = arr[None, :]
    out = np.empty_like(arr, dtype=np.float32)
    out[:, 0] = -arr[:, 1]  # right = -left
    out[:, 1] = arr[:, 0]  # forward = front
    return out[0] if single else out


def rf_to_fl(pts: np.ndarray) -> np.ndarray:
    """Convert `[right, forward]` -> agent-local `[front, left]`."""
    arr = np.asarray(pts, dtype=np.float32)
    single = arr.ndim == 1
    if single:
        arr = arr[None, :]
    out = np.empty_like(arr, dtype=np.float32)
    out[:, 0] = arr[:, 1]  # front = forward
    out[:, 1] = -arr[:, 0]  # left = -right
    return out[0] if single else out


def world_xy_to_local_fl(pose_4x4: np.ndarray, world_xy: np.ndarray) -> np.ndarray:
    """Project a world XY point into `pose_4x4`'s local `[front, left]` frame."""
    delta = np.asarray(world_xy[:2], dtype=np.float64) - pose_4x4[:2, 3]
    local = pose_4x4[:2, :2].T @ delta
    return np.array([float(local[0]), float(local[1])], dtype=np.float32)
