[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/skills.md)

# Skill library

The 34 active skills below run in this order. Follow any name to its implementation. Use `coco skills --json` to inspect metadata and code, or [run a control cycle](architecture.md) to see which skills fire together.

[![A robot passing a slower pedestrian with room to spare](../media/skills/overtake.webp)](../../coco/skills/library/social/overtake_slow_walker.py)

[OvertakeSlowWalkerSkill](../../coco/skills/library/social/overtake_slow_walker.py) checks the available gap before the robot passes. [FrontObstacleCourtesySkill](../../coco/skills/library/social/front_obstacle_courtesy.py) can still limit its speed in the same control step.

| Priority | Skill | Function |
| ---: | --- | --- |
| 10 | [RouteGuidedCruiseSkill](../../coco/skills/library/cruise/route_guided_cruise.py) | Set cruise speed using forward clearance and distance to the goal. |
| 15 | [UrbanSpeedComplianceSkill](../../coco/skills/library/cruise/urban_speed_compliance.py) | Reduce speed in constrained, crowded streets. |
| 18 | [NaturalLegalExplorationSkill](../../coco/skills/library/cruise/natural_legal_exploration.py) | Explore legal space when route guidance is sparse. |
| 20 | [CoarseCorridorSidewalkSkill](../../coco/skills/library/corridor/coarse_corridor_sidewalk.py) | Stay on the sidewalk inside a broad route corridor. |
| 22 | [VisualRoadEdgeSidewalkSkill](../../coco/skills/library/vision/visual_road_edge_sidewalk.py) | Use visual road edges to steer away from asphalt. |
| 24 | [RoadwayVehicleBarrierSkill](../../coco/skills/library/corridor/roadway_vehicle_barrier.py) | Treat moving road traffic as a barrier. |
| 25 | [OnlineSemanticAStarSkill](../../coco/skills/library/geometry/online_semantic_astar.py) | Follow a local path on the online occupancy map. |
| 26 | [SidewalkBoundaryMarginSkill](../../coco/skills/library/corridor/sidewalk_boundary_margin.py) | Leave room near walls and sidewalk boundaries. |
| 28 | [VisualCrosswalkSeekSkill](../../coco/skills/library/corridor/visual_crosswalk_seek.py) | Seek visible crossing stripes under coarse guidance. |
| 29 | [SemanticSurfaceGuardSkill](../../coco/skills/library/vision/semantic_surface_guard.py) | Adjust motion using traversability classes. |
| 30 | [CrosswalkIntersectionTopologySkill](../../coco/skills/library/traffic/crosswalk_intersection_topology.py) | Use intersection and crosswalk semantics to select an approach. |
| 31 | [CrosswalkCornerAlignmentSkill](../../coco/skills/library/traffic/crosswalk_corner_alignment.py) | Align before turning onto a crossing. |
| 32 | [AdverseWeatherSkill](../../coco/skills/library/weather/adverse_weather.py) | Reduce speed and add margins under poor sensing or traction. |
| 33 | [AntiLoopTopologicalSkill](../../coco/skills/library/geometry/anti_loop_topological.py) | Respond to repeated visits on the local map. |
| 36 | [TurnAnticipationSkill](../../coco/skills/library/geometry/turn_anticipation.py) | Slow before a sharp turn. |
| 38 | [LongHorizonGapForesightSkill](../../coco/skills/library/geometry/long_horizon_gap_foresight.py) | Scan farther ahead for gaps in blocked corridors. |
| 40 | [SidewalkClutterSlalomSkill](../../coco/skills/library/geometry/sidewalk_clutter_slalom.py) | Pass static clutter using near and far clearance. |
| 44 | [BlindOcclusionCreepSkill](../../coco/skills/library/geometry/blind_occlusion_creep.py) | Creep forward around blind corners and parked vehicles. |
| 46 | [IndoorDoorwayPrecisionSkill](../../coco/skills/library/geometry/indoor_doorway_precision.py) | Center the robot through doors and furniture gaps. |
| 47 | [IndoorTerminalPrecisionSkill](../../coco/skills/library/geometry/indoor_terminal_precision.py) | Adjust clearance and approach speed near indoor goals. |
| 56 | [CrossingFlowYieldSkill](../../coco/skills/library/social/crossing_flow_yield.py) | Yield to crossing pedestrians. |
| 60 | [OncomingKeepRightSkill](../../coco/skills/library/social/oncoming_keep_right.py) | Select a passing side for oncoming traffic. |
| 64 | [OvertakeSlowWalkerSkill](../../coco/skills/library/social/overtake_slow_walker.py) | Pass slow walkers without following too closely. |
| 68 | [FrontObstacleCourtesySkill](../../coco/skills/library/social/front_obstacle_courtesy.py) | Predict near-field conflicts and give way. |
| 70 | [FlankShoulderGuardSkill](../../coco/skills/library/social/flank_shoulder_guard.py) | Protect the flank during a close pass. |
| 72 | [StationaryCrowdGroupDetourSkill](../../coco/skills/library/social/stationary_crowd_group_detour.py) | Choose a consistent detour around a stationary group. |
| 76 | [FastCyclistEvadeSkill](../../coco/skills/library/social/fast_cyclist_evade.py) | Anticipate fast cyclists over a longer horizon. |
| 82 | [WorkZoneAndWaterGuardSkill](../../coco/skills/library/hazard/work_zone_and_water_guard.py) | Avoid construction boundaries and water. |
| 83 | [PredictivePassingSkill](../../coco/skills/library/social/predictive_passing.py) | Predict pedestrian motion to select a passing corridor. |
| 84 | [BottleneckYieldSkill](../../coco/skills/library/social/bottleneck_yield.py) | Wait when moving pedestrians close a bottleneck. |
| 90 | [CrosswalkRuleSkill](../../coco/skills/library/traffic/crosswalk_rule.py) | Combine signal, stop-line and pedestrian obligations. |
| 95 | [AntiOscillationBreakoutSkill](../../coco/skills/library/recovery/anti_oscillation_breakout.py) | Break persistent oscillations and revisits. |
| 96 | [OnlineDeadEndEscapeSkill](../../coco/skills/library/recovery/online_dead_end_escape.py) | Commit to an escape path in a mapped dead end. |
| 100 | [SmartSafeRecoverySkill](../../coco/skills/library/recovery/smart_safe_recovery.py) | Recover from persistent braking near a side obstacle. |
