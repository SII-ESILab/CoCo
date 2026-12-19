**English** · [简体中文](CONTRIBUTING.zh-CN.md)

# Contributing to CoCo

## Development checks

Set up the [CPU environment](docs/en/setup.md). Use a short branch for one change and keep model downloads, generated media, test runs and editable skill snapshots outside the Git tree.

```bash
python -m pip install -e '.[dev]'
make check
make smoke
make web
make wheel
```

`make check` runs formatting and lint checks, Python and Node.js tests, a local link and bilingual example audit, and a fresh task catalog comparison. `make smoke` exercises both Python interfaces and the eight-GPU scheduling plan. The CI workflow tests an installed wheel outside the checkout.

## Scope and verification

- **Policy** · Reproduce the behavior on a training or validation task. Test general conditions such as closing speed and clearance. Keep episode IDs, scene names and test labels out of decision logic. Review the [skill contract](docs/en/architecture.md) and change the [registry](coco/skills/registry.json) together with its tests and index.
- **Simulator** · Test reproducibility with fixed seeds. Describe any changes to physics, scoring, task distribution or sensor visibility. Verify the regenerated catalog and update its metadata when the design changes.
- **Methods and metrics** · Include a minimal fixture, expected values, observation requirements and timing assumptions. Confirm that mismatched protocols cannot resume together.
- **Assets** · Record the origin, conversion and license in [the inventory](assets/visual/NOTICE.md). Use Git LFS for large binary assets. Run `git lfs fsck` in a full checkout.
- **Documentation** · Update both languages together. Code blocks in paired guides must match.

## Optional live checks

Start the matching [Studio services](docs/en/studio.md) on their default ports first. The Python process for ABotN must have access to the official evaluator and datasets.

```bash
COCO_LIVE_TESTS=1 python -m pytest -q tests/test_web_studio.py
COCO_ABOTN_LIVE_TESTS=1 python -m pytest -q tests/test_abotn_bench.py
```

Set `COCO_VLLM_LIVE_TESTS=1` alongside `COCO_LIVE_TESTS=1` to require a running language server. OpenUSD tests run when `pxr` and the full assets are available. Include the commands run, any skipped hardware checks and the inputs used in your pull request.
