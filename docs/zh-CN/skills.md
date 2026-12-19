[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/skills.md)

# 技能索引

下表列出 34 项启用技能，按执行顺序排列。点击名称可直接查看实现。使用 `coco skills --json` 检查元数据和源码，或[执行一次控制周期](architecture.md)观察哪些技能共同触发。

[![机器人与慢行行人保持距离并从侧面超越](../media/skills/overtake.webp)](../../coco/skills/library/social/overtake_slow_walker.py)

[慢行行人超越技能](../../coco/skills/library/social/overtake_slow_walker.py)先检查侧向通行空间，随后[前方行人礼让技能](../../coco/skills/library/social/front_obstacle_courtesy.py)仍可在同一控制步中限制速度。

| 优先级 | 技能 | 作用 |
| ---: | --- | --- |
| 10 | [RouteGuidedCruiseSkill](../../coco/skills/library/cruise/route_guided_cruise.py) | 根据前方净空和目标距离设置巡航速度。 |
| 15 | [UrbanSpeedComplianceSkill](../../coco/skills/library/cruise/urban_speed_compliance.py) | 在狭窄街区和密集人流中降速。 |
| 18 | [NaturalLegalExplorationSkill](../../coco/skills/library/cruise/natural_legal_exploration.py) | 在引导稀疏时探索可通行区域。 |
| 20 | [CoarseCorridorSidewalkSkill](../../coco/skills/library/corridor/coarse_corridor_sidewalk.py) | 在宽走廊内保持人行道通行。 |
| 22 | [VisualRoadEdgeSidewalkSkill](../../coco/skills/library/vision/visual_road_edge_sidewalk.py) | 依据视觉道路边缘远离机动车路面。 |
| 24 | [RoadwayVehicleBarrierSkill](../../coco/skills/library/corridor/roadway_vehicle_barrier.py) | 把行驶中的机动车流视为动态边界。 |
| 25 | [OnlineSemanticAStarSkill](../../coco/skills/library/geometry/online_semantic_astar.py) | 跟踪在线占据地图上的局部路径。 |
| 26 | [SidewalkBoundaryMarginSkill](../../coco/skills/library/corridor/sidewalk_boundary_margin.py) | 在墙面和人行道边界保留余量。 |
| 28 | [VisualCrosswalkSeekSkill](../../coco/skills/library/corridor/visual_crosswalk_seek.py) | 在粗引导下寻找可见斑马线。 |
| 29 | [SemanticSurfaceGuardSkill](../../coco/skills/library/vision/semantic_surface_guard.py) | 根据地表可通行等级调整运动。 |
| 30 | [CrosswalkIntersectionTopologySkill](../../coco/skills/library/traffic/crosswalk_intersection_topology.py) | 结合路口和横道语义选择接近方向。 |
| 31 | [CrosswalkCornerAlignmentSkill](../../coco/skills/library/traffic/crosswalk_corner_alignment.py) | 在转入横道前调整航向。 |
| 32 | [AdverseWeatherSkill](../../coco/skills/library/weather/adverse_weather.py) | 在感知或抓地力变差时降速并增加余量。 |
| 33 | [AntiLoopTopologicalSkill](../../coco/skills/library/geometry/anti_loop_topological.py) | 检测局部地图上的重复访问并调整路径。 |
| 36 | [TurnAnticipationSkill](../../coco/skills/library/geometry/turn_anticipation.py) | 在急转弯前预先减速。 |
| 38 | [LongHorizonGapForesightSkill](../../coco/skills/library/geometry/long_horizon_gap_foresight.py) | 远距扫描被遮挡通道中的可行间隙。 |
| 40 | [SidewalkClutterSlalomSkill](../../coco/skills/library/geometry/sidewalk_clutter_slalom.py) | 结合近远净空绕开静态杂物。 |
| 44 | [BlindOcclusionCreepSkill](../../coco/skills/library/geometry/blind_occlusion_creep.py) | 在盲角和停放车辆旁缓行探查。 |
| 46 | [IndoorDoorwayPrecisionSkill](../../coco/skills/library/geometry/indoor_doorway_precision.py) | 在门洞和家具间隙中保持居中。 |
| 47 | [IndoorTerminalPrecisionSkill](../../coco/skills/library/geometry/indoor_terminal_precision.py) | 接近室内目标时调整间距和速度。 |
| 56 | [CrossingFlowYieldSkill](../../coco/skills/library/social/crossing_flow_yield.py) | 礼让横向穿行的行人。 |
| 60 | [OncomingKeepRightSkill](../../coco/skills/library/social/oncoming_keep_right.py) | 为迎面而来的行人选择会车侧。 |
| 64 | [OvertakeSlowWalkerSkill](../../coco/skills/library/social/overtake_slow_walker.py) | 为慢行者留出跟随距离并择机超越。 |
| 68 | [FrontObstacleCourtesySkill](../../coco/skills/library/social/front_obstacle_courtesy.py) | 预测近场冲突并让行。 |
| 70 | [FlankShoulderGuardSkill](../../coco/skills/library/social/flank_shoulder_guard.py) | 近距离交会时保持侧向余量。 |
| 72 | [StationaryCrowdGroupDetourSkill](../../coco/skills/library/social/stationary_crowd_group_detour.py) | 绕开驻足群体并保持绕行方向。 |
| 76 | [FastCyclistEvadeSkill](../../coco/skills/library/social/fast_cyclist_evade.py) | 提前识别快速接近的骑行者并避让。 |
| 82 | [WorkZoneAndWaterGuardSkill](../../coco/skills/library/hazard/work_zone_and_water_guard.py) | 避开施工边界和水域。 |
| 83 | [PredictivePassingSkill](../../coco/skills/library/social/predictive_passing.py) | 预测行人运动并选择通过通道。 |
| 84 | [BottleneckYieldSkill](../../coco/skills/library/social/bottleneck_yield.py) | 行人占满瓶颈通道时等待。 |
| 90 | [CrosswalkRuleSkill](../../coco/skills/library/traffic/crosswalk_rule.py) | 协调信号灯、停止线和行人让行规则。 |
| 95 | [AntiOscillationBreakoutSkill](../../coco/skills/library/recovery/anti_oscillation_breakout.py) | 打破持续振荡和重复绕行。 |
| 96 | [OnlineDeadEndEscapeSkill](../../coco/skills/library/recovery/online_dead_end_escape.py) | 沿在线地图给出的脱困路径退出死路。 |
| 100 | [SmartSafeRecoverySkill](../../coco/skills/library/recovery/smart_safe_recovery.py) | 处理侧向障碍附近的持续制动。 |
