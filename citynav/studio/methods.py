"""Studio method registry and local evidence index."""

from dataclasses import asdict, dataclass

from coco import COAP_NAME
from coco.runtime import runtime_dir

RUNTIME = runtime_dir() / "baselines"
COAP_MODES = {"code-only"}


@dataclass(frozen=True)
class Method:
    name: str
    group: str
    input: str
    kind: str = "drive"
    rgb: bool = False
    depth: bool = False
    vlm: bool = False
    ticks: int | None = None
    checkpoint: str = ""
    scope: str = ""
    source: str = ""


METHODS = {
    "code-only": Method(COAP_NAME, "CoaP", "路线 · 物理传感器"),
    "pure-pursuit": Method("Pure Pursuit", "经典控制", "路线与估计位姿"),
    "dwa": Method("DWA", "经典控制", "局部点目标与测距"),
    "orca": Method("ORCA", "经典控制", "局部点目标与动态跟踪"),
    "mppi": Method("MPPI", "经典控制", "局部点目标与测距"),
    "flowpilot": Method(
        "FlowPilot",
        "点目标",
        "RGB · 路线前视 20 m",
        rgb=True,
        ticks=1,
        checkpoint="src/Navigation-Model-Zoo/FlowPilot_Official/flowpilot_dst_dune_vitb14_streaming_point_goal.onnx",
    ),
    "socialnav": Method(
        "SocialNav",
        "点目标",
        "五帧 RGB · 历史位姿 · 局部点目标",
        rgb=True,
        ticks=1,
        checkpoint="checkpoints/socialnav/model-00002-of-00002.safetensors",
    ),
    "x-navdp": Method(
        "X-NavDP",
        "点目标",
        "RGB-D · 局部点目标 · 位姿引导",
        rgb=True,
        depth=True,
        ticks=1,
        checkpoint="checkpoints/x-navdp_posttrain.ckpt",
        scope="Go2 / G1 · 原生/合成 RGB-D",
    ),
    "citywalker": Method(
        "CityWalker",
        "点目标",
        "RGB · 历史位姿 · 局部点目标",
        rgb=True,
        ticks=1,
        checkpoint="src/Navigation-Model-Zoo/CityWalker_PG_Official/citywalker.onnx",
    ),
    "mbra": Method(
        "MBRA",
        "点目标",
        "RGB · 局部点目标",
        rgb=True,
        ticks=1,
        checkpoint="src/Navigation-Model-Zoo/MBRA_PG_Official/mbra.onnx",
    ),
    "s2e-bc": Method(
        "S2E-BC",
        "点目标",
        "RGB · 局部点目标",
        rgb=True,
        ticks=1,
        checkpoint="src/Navigation-Model-Zoo/S2E/s2e.onnx",
    ),
    **{
        key: Method(
            name, "图像目标", "当前 RGB · 有序目标图", rgb=True, ticks=1, checkpoint=f"checkpoints/{key}.pth"
        )
        for key, name in {"gnm": "GNM", "vint": "ViNT", "nomad": "NoMaD"}.items()
    },
    "navgpt3-vla": Method(
        "NavGPT-3 VLA",
        "语言与工具",
        "前视 RGB · 英文路线指令",
        rgb=True,
        ticks=1,
        checkpoint="checkpoints/navgpt3/model-00002-of-00002.safetensors",
        scope="官方 4B VLA",
    ),
    "navharness": Method(
        "NavHarness",
        "语言与工具",
        "RGB · LiDAR · 路线指令 · 工具反馈",
        rgb=True,
        vlm=True,
        ticks=2,
        checkpoint="src/NavHarness/core/harnesses/navh/bridge/bridge.py",
        scope="上游工具桥与本地 Qwen",
    ),
    "vlm-waypoints": Method("VLM 航点", "语言与工具", "RGB · 编号候选点 · 路线方向", rgb=True, vlm=True),
    "roam": Method(
        "ROAM",
        "语义检查与研究",
        "RGB · 标签 · SAN 稠密语义图",
        kind="inspect",
        rgb=True,
        vlm=True,
        checkpoint="checkpoints/roam-san/san_vit_b_16.pth",
        scope="单帧语义模块",
    ),
    "waytrace": Method(
        "WayTrace",
        "语义检查与研究",
        "地图 · 语言子指令 · 图像轨迹",
        kind="unreleased",
        scope="等待作者发布可运行的轨迹模型和控制器",
        source="https://way-trace.github.io/",
    ),
}


def installed(method: Method) -> bool:
    return method.kind != "unreleased" and (not method.checkpoint or (RUNTIME / method.checkpoint).is_file())


def catalog() -> list[dict]:
    return [{"id": key, **asdict(method), "available": installed(method)} for key, method in METHODS.items()]
