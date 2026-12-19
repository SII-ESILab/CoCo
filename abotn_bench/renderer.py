"""Start the upstream ABotN renderer in its own Python process."""

from __future__ import annotations

import os
import runpy
import sys

from abotn_bench.config import ABOTN_RENDER_SITE, ABOTN_REPO_ROOT, UNIFIED_SCENES_ROOT


def main() -> None:
    renderer = ABOTN_REPO_ROOT / "render_server"
    script = renderer / "render_sim_dynamic.py"
    if not script.is_file() or not ABOTN_RENDER_SITE.is_dir():
        raise SystemExit("Install the 3DGS service with bash scripts/setup_abotn.sh --renderer")
    if not UNIFIED_SCENES_ROOT.is_dir():
        raise SystemExit("Index the selected 3DGS scenes first with coco datasets")

    sys.path[:0] = [str(ABOTN_RENDER_SITE), str(renderer)]
    os.chdir(renderer)
    sys.argv[1:1] = [
        "--port",
        os.getenv("ABOTN_RENDER_PORT", "7036"),
        "--gpus",
        os.getenv("ABOTN_RENDER_GPUS", "0"),
        "--max_scenes_per_gpu",
        os.getenv("ABOTN_MAX_SCENES_PER_GPU", "2"),
        "--render_scale",
        os.getenv("ABOTN_RENDER_SCALE", "1.0"),
        "--scenes_root",
        str(UNIFIED_SCENES_ROOT),
    ]
    # The official script fixes its Flask host to all interfaces. Let it
    # initialize the scene cache, then serve the initialized app locally.
    os.environ["FLASK_RUN_FROM_CLI"] = "true"
    namespace = runpy.run_path(str(script), run_name="__main__")
    del os.environ["FLASK_RUN_FROM_CLI"]
    namespace["app"].run(
        host="127.0.0.1", port=namespace["args"].port, threaded=True, debug=False, use_reloader=False
    )


if __name__ == "__main__":
    main()
