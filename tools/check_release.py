"""Check a source archive, a full checkout or a Git LFS pointer-only clone."""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DOC_LINK = re.compile(r"\[[^]\n]*]\(([^)\n]+)\)")
HTML_LINK = re.compile(r"""(?:href|src|srcset)\s*=\s*["']([^"']+)["']""", re.I)
BLOCKED = {
    ".eden",
    ".env",
    ".venv",
    "__pycache__",
    "node_modules",
    "experiments",
    "checkpoints",
    "runs",
    "results",
    "artifacts",
    ".pytest_cache",
    ".ruff_cache",
}
LOCAL_FILES = {".log", ".pyc", ".safetensors", ".ckpt", ".onnx", ".pt", ".pem", ".key", ".mp4", ".pkl"}
CREDENTIAL = re.compile(
    r"(?:gh[pousr]_[a-zA-Z0-9]{36}|hf_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_-]{32,}|-----BEGIN (?:OPENSSH |RSA )?PRIVATE KEY-----)"
)


def require(ok: bool, detail: str) -> None:
    if not ok:
        raise SystemExit(detail)


def source_files(git: list[str]) -> list[Path]:
    output = subprocess.check_output(
        [*git, "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT
    )
    return sorted({Path(os.fsdecode(name)) for name in output.split(b"\0") if name})


def check_docs(files: set[Path]) -> None:
    linked = set()
    for doc in sorted(files):
        if doc.suffix != ".md":
            continue
        text = (ROOT / doc).read_text(encoding="utf-8")
        for raw in DOC_LINK.findall(text) + HTML_LINK.findall(text):
            link = urlsplit(raw)
            if link.scheme or not link.path:
                continue
            dest = (ROOT / doc.parent / unquote(link.path)).resolve()
            linked.add(dest)
            require(dest.is_relative_to(ROOT), f"{doc} links outside the repository")
            require(dest.relative_to(ROOT) in files or dest.is_dir(), f"{doc} has a broken link to {raw}")

    for item in files:
        if item.is_relative_to("docs/media"):
            require(ROOT / item in linked, f"Unreferenced documentation media: {item}")

    pairs = [
        (Path(f"{stem}.md"), Path(f"{stem}.zh-CN.md")) for stem in ("README", "CONTRIBUTING", "THIRD_PARTY")
    ]
    for path in files:
        if path.is_relative_to("docs/en"):
            pairs.append((path, Path("docs/zh-CN") / path.relative_to("docs/en")))
        if path.is_relative_to("docs/zh-CN"):
            require(
                Path("docs/en") / path.relative_to("docs/zh-CN") in files, f"Missing English guide for {path}"
            )
    for left, right in pairs:
        require(left in files and right in files, f"Missing translation for {left}")
        examples = [
            re.findall(r"^```.*?^```", (ROOT / doc).read_text(), re.M | re.S) for doc in (left, right)
        ]
        require(examples[0] == examples[1], f"Code blocks differ between {left} and {right}")
    print(f"Checked {len(pairs)} bilingual document pairs and local links")


def check_catalog() -> None:
    path = ROOT / "citynav/benchmark/episodes.json"
    rows = json.loads(path.read_bytes())["episodes"]
    require(len({ep["id"] for ep in rows}) == len(rows) == 2800, "Duplicate or missing task ID")
    require(
        Counter(row["split"] for row in rows) == {"train": 2000, "validation": 300, "test": 500},
        "Invalid splits",
    )
    tracks = Counter(ep["evalTrack"] for ep in rows if ep["split"] == "test")
    require(tracks == {"track-a": 235, "track-b": 179, "track-c": 86}, f"Unexpected track counts {tracks}")
    with TemporaryDirectory() as temp:
        rebuilt = Path(temp) / "episodes.json"
        subprocess.run(["node", "tools/benchmark-manifest.mjs", rebuilt], cwd=ROOT, check=True)
        require(rebuilt.read_bytes() == path.read_bytes(), "Regenerated CityNav manifest differs")
    print("Rebuilt all 2,800 CityNav tasks and verified the catalog")


def main() -> None:
    if (ROOT / ".git").exists():
        audit(["git"])
        return
    # A source ZIP has no index. Use its .gitignore and .gitattributes without
    # creating a repository inside the archive or consulting a parent checkout.
    with TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "--quiet", "--bare", tmp], check=True)
        audit(["git", f"--git-dir={tmp}", f"--work-tree={ROOT}"])


def audit(git: list[str]) -> None:
    files = source_files(git)
    big = []
    for path in files:
        file = ROOT / path
        require(file.is_file() and not file.is_symlink(), f"Missing or linked release file {path}")
        require(not (BLOCKED.intersection(path.parts) or path.suffix in LOCAL_FILES), f"Runtime file {path}")
        if file.stat().st_size >= 10 * 1024 * 1024:
            big.append(path)
        if path.suffix in {".sh", ".py", ".mjs", ".md", ".js", ".css", ".html", ".yaml", ".toml", ".json"}:
            source = file.read_text(encoding="utf-8")
            if path.suffix == ".json":
                json.loads(source)
            require(not CREDENTIAL.search(source), f"Potential credential in {path}")
            require(str(ROOT) not in source, f"Machine-specific checkout path in {path}")
        if path.suffix == ".sh":
            subprocess.run(["bash", "-n", file], check=True)

    if big:
        attrs = subprocess.check_output([*git, "check-attr", "filter", "--", *big], cwd=ROOT, text=True)
        for line in attrs.splitlines():
            require(line.endswith(": lfs"), f"Large file missing Git LFS attributes: {line}")
    print(f"Checked {len(files)} repository files")
    check_docs(set(files))
    check_catalog()


if __name__ == "__main__":
    main()
