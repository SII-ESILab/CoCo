"""Continuous BEV vector fields, RK4 streamline integration, and kinematic tracking."""

from coco.field.gate_field import apply_gate_field
from coco.field.manifold_field import eval_manifold_sdf_field, project_point_to_manifold
from coco.field.social_field import eval_social_vortex_field
from coco.field.streamline_controller import StreamlineController

__all__ = [
    "StreamlineController",
    "apply_gate_field",
    "eval_manifold_sdf_field",
    "eval_social_vortex_field",
    "project_point_to_manifold",
]
