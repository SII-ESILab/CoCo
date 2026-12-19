"""Reproducible digests for resumable evaluations, independent of checkout location."""

import json
from collections.abc import Iterable
from hashlib import sha256
from pathlib import Path


def policy_fingerprint(root: Path, paths: Iterable[Path]) -> str:
    """Include relative names as well as content so moving a source also invalidates resume."""
    digest = sha256()
    for path in sorted(set(paths)):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def policy_sources(root: Path) -> list[Path]:
    package = root / "coco"
    return [
        p
        for p in package.rglob("*")
        if p.suffix in {".json", ".py", ".yaml"}
        and "evolution" not in p.relative_to(package).parts
        and p.name not in {"cli.py", "evolution.yaml"}
    ]


def simulation_fingerprint(root: Path) -> str:
    city = root / "citynav"
    return policy_fingerprint(
        city,
        [city / "worker.mjs", *(p for p in city.glob("sim/*.mjs") if p.name not in {"i18n.mjs", "app.mjs"})],
    )


def mark_complete(directory: Path) -> None:
    """Publish a completion marker only after the result is readable."""
    result = (directory / "result.json").read_bytes()
    json.loads(result)
    temp = directory / ".done.tmp"
    temp.write_text(sha256(result).hexdigest() + "\n", encoding="ascii")
    temp.replace(directory / ".done")


def is_complete(directory: Path, episode: dict, protocol: dict) -> bool:
    """An interrupted write can be retried. A corrupted final record must be inspected."""
    marker = directory / ".done"
    path = directory / "result.json"
    if not marker.is_file() or not path.is_file():
        return False
    raw = path.read_bytes()
    if marker.read_text(encoding="ascii").strip() != sha256(raw).hexdigest():
        raise ValueError(f"Result checksum mismatch at {path}. Move the episode directory aside and retry.")
    data = json.loads(raw)
    valid = data.get("seed") == episode["seed"]
    if protocol["method"] == "navharness":
        valid &= data.get("episode") == episode["id"] and "status" in data
    else:
        result = data.get("result", {})
        valid &= result.get("episode_id") == episode["id"] and result.get("mode") == protocol["method"]
        valid &= (
            result.get("robot_id") == protocol["robot"] and data.get("clock_mode") == protocol["clock_mode"]
        )
        track = protocol["track"] if protocol["track"] != "auto" else episode["evalTrack"]
        valid &= data.get("eval_track") == track
    if protocol.get("record_trace"):
        trace = directory / "trace.jsonl.gz"
        valid &= trace.is_file() and trace.stat().st_size > 0
    if not valid:
        raise ValueError(f"Invalid or incompatible episode at {path}. Move it aside and retry.")
    return True
