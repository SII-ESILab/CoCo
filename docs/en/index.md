[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/index.md)

# CoCo guides

Start with the [CPU walkthrough](../../README.md) to see the policy act. Choose one path below for the resources you need. Commands assume the repository root unless a guide changes directory.

| Goal | Read first | Then try |
| --- | --- | --- |
| Run the simulator | [Setup](setup.md) | [CityNav tasks, sensors and Gymnasium](citynav.md) |
| Inspect a decision | [Online policy](architecture.md) | [All 34 skills](skills.md) and [Studio](studio.md) |
| Compare methods | [Baseline adapters](baselines.md) | [CityNav evaluation and metrics](evaluation.md) |
| Test real scenes | [GPU runtime](setup.md) | [ABotN-Bench](abotn.md) |
| Change a component | [Contributing](../../CONTRIBUTING.md) | [Tests](../../tests/) and [examples](../../examples/) |

## Useful commands

```bash
coco --help
coco doctor
coco methods
coco skills
coco evaluate --help
coco report --help
```

The same entry points are available via `python -m coco`. Use `coco --version` to check the installed Python package. Other resources and credits are listed in [third-party notices](../../THIRD_PARTY.md).
