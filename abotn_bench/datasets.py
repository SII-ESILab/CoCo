"""Validate official task files and build the scene directory used by the 3DGS server."""

from __future__ import annotations

import argparse
from hashlib import file_digest
from pathlib import Path

from abotn_bench.config import SPLIT_CONFIGS, UNIFIED_SCENES_ROOT

SPLIT_COUNTS = {"outdoor": 225, "indoor": 240, "poi": 163}


def cloud_digests(scene: Path) -> dict[str, bytes]:
    result = {}
    for file in sorted(scene.glob("gs/*/*.ply")):
        with file.open("rb") as stream:
            result[file.relative_to(scene).as_posix()] = file_digest(stream, "sha256").digest()
    if not result:
        raise FileNotFoundError(f"No Gaussian point clouds in {scene}/gs")
    return result


def scene_index(splits: list[str]) -> dict[str, Path]:
    """Verify all duplicate scene IDs before creating a single link."""
    index: dict[str, Path] = {}
    for name in splits:
        config = SPLIT_CONFIGS[name]
        annotations = Path(config["data_dir"])
        tasks = sorted(annotations.glob("*/traj_*.json"))
        if len(tasks) != SPLIT_COUNTS[name]:
            raise ValueError(f"{annotations} contains {len(tasks)} tasks, expected {SPLIT_COUNTS[name]}")
        for key in sorted({task.parent.name for task in tasks}):
            scene = (Path(config["map_dir"]) / key).resolve()
            if not (scene / "map").is_dir() or not any(scene.glob("gs/*/*.ply")):
                raise FileNotFoundError(f"Missing occupancy map or Gaussian points in {scene}")
            if key in index:
                if index[key] != scene and cloud_digests(index[key]) != cloud_digests(scene):
                    raise ValueError(f"Inconsistent point clouds for shared scene {key}")
            else:
                index[key] = scene
    return index


def link_scenes(index: dict[str, Path], dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for name, source in index.items():
        link = dest / name
        if (link.is_symlink() or link.exists()) and link.resolve() != source:
            raise FileExistsError(f"Refusing to replace {link}. Select a different ABOTN_SCENES_ROOT.")
    for name, source in index.items():
        link = dest / name
        if not link.exists():
            link.symlink_to(source, target_is_directory=True)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["all", *SPLIT_COUNTS], default="all")
    parser.add_argument("--check", action="store_true", help="Validate inputs without creating links")
    args = parser.parse_args(argv)
    splits = list(SPLIT_COUNTS) if args.split == "all" else [args.split]
    try:
        scenes = scene_index(splits)
        if not args.check:
            link_scenes(scenes, UNIFIED_SCENES_ROOT)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{sum(SPLIT_COUNTS[key] for key in splits)} tasks, {len(scenes)} distinct scenes")
    if not args.check:
        print(UNIFIED_SCENES_ROOT)


if __name__ == "__main__":
    main()
