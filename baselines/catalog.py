"""Canonical track, control rate and sensor requirements for CityNav."""

from typing import Any

HEADLESS_METHODS = {"pure-pursuit", "dwa", "orca", "mppi", "coap-headless", "llm-agent"}
VLM_METHODS = {"vlm-agent", "vlm-skill-agent", "llm-agent", "vlm-waypoints", "navharness"}
COAP_METHODS = {"coap", "coap-headless"}
IMAGE_GOAL_METHODS = {"gnm", "vint", "nomad"}

# Canonical per-method control ticks (20 Hz / ticks) & recommended default track
METHOD_DEFAULTS: dict[str, dict[str, Any]] = {
    "coap": {"ticks": 2, "default_track": "auto", "needs_render": True, "needs_gpu": True},
    "coap-headless": {"ticks": 2, "default_track": "auto", "needs_render": False, "needs_gpu": False},
    "pure-pursuit": {"ticks": 2, "default_track": "auto", "needs_render": False, "needs_gpu": False},
    "dwa": {"ticks": 2, "default_track": "auto", "needs_render": False, "needs_gpu": False},
    "orca": {"ticks": 2, "default_track": "auto", "needs_render": False, "needs_gpu": False},
    "mppi": {"ticks": 2, "default_track": "auto", "needs_render": False, "needs_gpu": False},
    "flowpilot": {"ticks": 1, "default_track": "track-a", "needs_render": True, "needs_gpu": True},
    "citywalker": {"ticks": 4, "default_track": "track-a", "needs_render": True, "needs_gpu": True},
    "mbra": {"ticks": 4, "default_track": "track-a", "needs_render": True, "needs_gpu": True},
    "s2e-bc": {"ticks": 4, "default_track": "track-a", "needs_render": True, "needs_gpu": True},
    "x-navdp": {"ticks": 2, "default_track": "track-a", "needs_render": True, "needs_gpu": True},
    "socialnav": {"ticks": 4, "default_track": "track-a", "needs_render": True, "needs_gpu": True},
    "navgpt3-vla": {"ticks": 4, "default_track": "track-b", "needs_render": True, "needs_gpu": True},
    "gnm": {"ticks": 5, "default_track": "track-c", "needs_render": True, "needs_gpu": True},
    "vint": {"ticks": 5, "default_track": "track-c", "needs_render": True, "needs_gpu": True},
    "nomad": {"ticks": 5, "default_track": "track-c", "needs_render": True, "needs_gpu": True},
    "vlm-agent": {"ticks": 2, "default_track": "auto", "needs_render": True, "needs_gpu": False},
    "vlm-skill-agent": {"ticks": 2, "default_track": "auto", "needs_render": True, "needs_gpu": False},
    "llm-agent": {"ticks": 2, "default_track": "auto", "needs_render": False, "needs_gpu": False},
    "vlm-waypoints": {"ticks": 2, "default_track": "auto", "needs_render": True, "needs_gpu": False},
    "navharness": {"ticks": 2, "default_track": "auto", "needs_render": True, "needs_gpu": False},
}
