def apply_skill(api):
    road = api.get_road_geometry()
    ego = api.get_ego_state()
    p = api.current_params()
    if not road.online_astar_active:
        return False
    if p.full_stop_hold or p.stop_line_active or p.yield_wait:
        return False
    need_detour = (
        road.online_detour_ratio >= 1.24
        or abs(road.online_subgoal_left_rad) >= 0.72
        or (ego.revisit_heat >= 0.35 and abs(road.online_subgoal_left_rad) >= 0.35)
    )
    if not need_detour:
        return False
    go_left = road.online_subgoal_left_rad >= 0.0
    step = 0.55 if road.scene_is_indoor else 0.85
    api.set_field_params(
        v_max=min(max(p.v_max, 0.42), 0.62 if road.scene_is_indoor else 0.88),
        lateral_bias=step if go_left else -step,
        corridor_slack_m=0.28 if road.scene_is_indoor else 0.55,
        k_lane=2.10 if road.scene_is_indoor else 1.55,
        lookahead_scale=0.58 if road.scene_is_indoor else 0.75,
        exploration_temp=0.0,
        horizon_scale=1.65,
        commit_s=2.0,
        taboo_weight=2.6,
        mode_tag="ONLINE_DEADEND_ESCAPE",
        reason="Follow verified online sensor A* detour out of wall-trap or dead-end",
    )
    return True
