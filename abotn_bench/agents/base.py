"""Base classes and coordinate helpers for ABotN-Bench agents."""

from __future__ import annotations

from typing import Any

import numpy as np
from PIL import Image

from abotn_bench.config import ensure_abotn_on_path

ensure_abotn_on_path()
from abotn_evaluator.interface.point_goal import (  # noqa: E402
    BasePointGoalAgent,
)

from abotn_bench.coordinates import fl_to_rf as fl_to_rf
from abotn_bench.coordinates import rf_to_fl as rf_to_fl
from abotn_bench.coordinates import world_xy_to_local_fl as world_xy_to_local_fl


def obs_rgb_uint8(img: Any) -> np.ndarray:
    """Normalize PIL.Image or ndarray observation image to (H, W, 3) uint8 RGB."""
    if isinstance(img, Image.Image):
        return np.asarray(img.convert("RGB"), dtype=np.uint8)
    arr = np.asarray(img)
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    return arr


class BaseAbotnAgent(BasePointGoalAgent):
    """Extended agent interface supporting task context injection and live debug telemetry."""

    def __init__(self, arrive_threshold: float = 0.5, **kwargs: Any) -> None:
        self.arrive_threshold = float(arrive_threshold)
        self.last_debug: dict[str, Any] = {}
        self._task_context: dict[str, Any] = {}

    def set_task_context(
        self,
        *,
        episode: Any = None,
        task: Any = None,
        renderer: Any = None,
        split: str = "outdoor",
    ) -> None:
        """Optional hook called before episode rollout (used by ImageGoal / Depth-aware agents)."""
        self._task_context = {
            "episode": episode,
            "task": task,
            "renderer": renderer,
            "split": split,
        }

    def close(self) -> None:
        """Optional cleanup hook."""
        pass
