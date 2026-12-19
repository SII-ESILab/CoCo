**English** · [简体中文](THIRD_PARTY.zh-CN.md)

# Third-party notices

The [MIT license](LICENSE) covers original CoCo code. Third-party components retain their own copyright and license notices. [The detailed asset inventory](assets/visual/NOTICE.md) records credit, conversion steps, upstream links and individual terms. Keep these notices with redistributed derivatives.

## Bundled code and scene assets

| Source | Scope and attribution |
| --- | --- |
| [lightsfm](https://github.com/robotics-upo/lightsfm) | Pedestrian interaction equations adapted in [social-navigation.mjs](citynav/sim/social-navigation.mjs). [BSD-3-Clause notice](assets/visual/licenses/lightsfm-BSD-3-Clause.txt) |
| [CARLA Simulator](https://github.com/carla-simulator/carla) | CVC, Universitat Autònoma de Barcelona. Extracted and transformed navigation geometry from Town10HD_Opt, Town_C and Town15. [Code notice](assets/visual/licenses/CARLA-MIT.txt), [asset origins](assets/visual/native-city/sources.json) and [CARLA-specific asset terms](https://github.com/carla-simulator/carla/blob/ue58-dev/README.md#licenses). |
| [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) | Adapted people and motion meshes. [Sources](assets/visual/people/sources.json), [MIT notice](assets/visual/people/LICENSE.md). |
| [Amazon Lumberyard Bistro](https://developer.nvidia.com/orca/amazon-lumberyard-bistro) | Exterior, corner meshes and derived materials converted and rescaled from the [GLB edition](https://github.com/yamayuski/babylon-lumberyard-bistro/tree/96b9ea240f779c99f475d928e6037e60e7c4692b). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). |
| [Martin Trafas, BMW M3 E30](https://sketchfab.com/3d-models/free-bmw-m3-e30-ac3c7013434e403e8faff87948caf422) | Vehicle mesh via Auto Atlas. Adapted scale, orientation and colors. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). |
| [Poly Haven](https://polyhaven.com/license), [tevy](https://tevy.dev/models/casual-walker) | CC0 textures, skies, vegetation, people and vehicles. [Vehicle sources](assets/visual/vehicles/sources.json) and [urban materials](assets/visual/urban-kit/sources.json). |
| [UnrealZoo preview data](assets/visual/unrealzoo/manifest.json) | Derived route and reachability previews. The upstream packages and maps have separate terms. |

## Documentation media

The [CoCo project page](https://coco-nav.github.io/) supplies the Blender skill animation, icons, skill illustrations, CityNav style studies and camera replays in [docs/media](docs/media/). The banner pairs a shortened playback of the four encounters with the corresponding icons. The Studio screenshots were captured directly from CityNav. See [scene credits](https://coco-nav.github.io/assets/credits.md) and the licenses above for the underlying models and textures.

The downtown, Jiading and campus stills and loops are excerpts from the CityNav FPV tour. They show CARLA 1.0 maps Town10HD_Opt, Town_C and Town15 with pedestrians and vehicles controlled by CityNav. The CARLA entry above links the map credits and asset terms.

The ABotN stills show views rendered from PointBench and POIBench reconstructions with the official 3DGS renderer. The datasets and their usage terms are linked below.

## Separately obtained dependencies

Engine binaries, CARLA releases, upstream repositories, model checkpoints and ABotN datasets are installed separately. Review the upstream terms before using or redistributing them.

- [Unreal Engine](https://www.unrealengine.com/), [CARLA](https://carla.org/), [EdenLive](https://github.com/VAST-AI-Research/EdenLive)
- [Grounding DINO](https://huggingface.co/IDEA-Research/grounding-dino-tiny), [Mask2Former](https://huggingface.co/facebook/mask2former-swin-large-mapillary-vistas-semantic)
- [ABot-Navigation](https://github.com/amap-cvlab/ABot-Navigation/tree/ABotN-Bench), [ABotN-PointBench](https://huggingface.co/datasets/acvlab/ABotN-PointBench), [ABotN-POIBench](https://huggingface.co/datasets/acvlab/ABotN-POIBench)
- [Classical and image-goal sources](scripts/install_nav_baselines.sh), [point-goal and ROAM sources](scripts/install_recent_nav_baselines.sh), [SocialNav, NavGPT-3, NavHarness and SAN sources](scripts/install_recommended_nav_baselines.sh)
