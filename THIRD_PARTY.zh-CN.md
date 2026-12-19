[English](THIRD_PARTY.md) · **简体中文**

# 第三方资源声明

[MIT 许可](LICENSE)适用于 CoCo 自有代码。第三方组件保留各自的版权和许可声明。[素材明细](assets/visual/NOTICE.md)列出作者、转换步骤、上游链接及对应条款。再分发衍生资源时请保留这些声明。

## 随仓库分发的代码和场景资源

| 来源 | 范围与署名 |
| --- | --- |
| [lightsfm](https://github.com/robotics-upo/lightsfm) | [行人交互计算](citynav/sim/social-navigation.mjs)改写自该项目。见 [BSD-3-Clause 声明](assets/visual/licenses/lightsfm-BSD-3-Clause.txt)。 |
| [CARLA Simulator](https://github.com/carla-simulator/carla) | CVC、巴塞罗那自治大学。提取并转换 Town10HD_Opt、Town_C、Town15 导航几何。见[代码许可](assets/visual/licenses/CARLA-MIT.txt)、[素材来源](assets/visual/native-city/sources.json)和[专属素材条款](https://github.com/carla-simulator/carla/blob/ue58-dev/README.md#licenses)。 |
| [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) | 行人和动作网格衍生素材。见[来源](assets/visual/people/sources.json)和 [MIT 许可](assets/visual/people/LICENSE.md)。 |
| [Amazon Lumberyard Bistro](https://developer.nvidia.com/orca/amazon-lumberyard-bistro) | 从 [GLB 版本](https://github.com/yamayuski/babylon-lumberyard-bistro/tree/96b9ea240f779c99f475d928e6037e60e7c4692b)转换及缩放的外景、街角网格与衍生材质。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。 |
| [Martin Trafas，BMW M3 E30](https://sketchfab.com/3d-models/free-bmw-m3-e30-ac3c7013434e403e8faff87948caf422) | 经 Auto Atlas 获取的车辆网格，调整了尺度、朝向与配色。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。 |
| [Poly Haven](https://polyhaven.com/license)、[tevy](https://tevy.dev/models/casual-walker) | CC0 纹理、天空、植被、行人与车辆。见[车辆来源](assets/visual/vehicles/sources.json)和[街区材质](assets/visual/urban-kit/sources.json)。 |
| [UnrealZoo 预览数据](assets/visual/unrealzoo/manifest.json) | 衍生路线与可达区域预览，上游运行包与地图分别适用其条款。 |

## 文档素材

[CoCo 项目主页](https://coco-nav.github.io/?lang=zh)提供了[文档素材](docs/media/)中的 Blender 技能动画、图标、技能示意图、CityNav 风格图和相机回放画面。横幅将四段场景加速播放，并同步突出对应图标。工作台截图来自 CityNav 实时运行。底层模型和纹理的署名见[主页素材说明](https://coco-nav.github.io/assets/credits.md)与上表。

市中心、嘉定和校园的静帧与动图截自 CityNav 穿越机导览。画面使用 CARLA 1.0 的 Town10HD_Opt、Town_C 和 Town15 地图，由 CityNav 驱动行人和车辆。地图署名和素材条款见上表 CARLA 一行。

ABotN 画面由官方三维高斯渲染器从 PointBench 和 POIBench 重建场景中渲染。数据集及其使用条款见下方链接。

## 单独获取的依赖

引擎二进制文件、CARLA 发布包、上游仓库、模型权重和 ABotN 数据集均单独安装。使用或再分发前请查看上游条款。

- [Unreal Engine](https://www.unrealengine.com/), [CARLA](https://carla.org/), [EdenLive](https://github.com/VAST-AI-Research/EdenLive)
- [Grounding DINO](https://huggingface.co/IDEA-Research/grounding-dino-tiny), [Mask2Former](https://huggingface.co/facebook/mask2former-swin-large-mapillary-vistas-semantic)
- [ABot-Navigation](https://github.com/amap-cvlab/ABot-Navigation/tree/ABotN-Bench), [ABotN-PointBench](https://huggingface.co/datasets/acvlab/ABotN-PointBench), [ABotN-POIBench](https://huggingface.co/datasets/acvlab/ABotN-POIBench)
- [经典控制与图像目标方法来源](scripts/install_nav_baselines.sh)、[点目标与 ROAM 来源](scripts/install_recent_nav_baselines.sh)、[SocialNav、NavGPT-3、NavHarness 和 SAN 来源](scripts/install_recommended_nav_baselines.sh)
