def apply_skill(api):
    road = api.get_road_geometry()
    p = api.current_params()
    if not road.online_astar_active:
        return False
    turn_mag = abs(road.online_subgoal_left_rad)
    clr = road.online_corridor_clear_m
    if road.scene_is_indoor:
        v_cap = clip(0.42 + 0.55 * max(0.0, clr - 0.24) - 0.32 * turn_mag, 0.36, 0.90)
        slack = 0.22 if clr < 0.72 else 0.38
        k_ln = 2.25 if clr < 0.72 else 1.80
        la = 0.60 if (clr < 0.70 or turn_mag > 0.42) else 0.78
    else:
        v_cap = clip(0.84 + 0.35 * min(clr, 1.4) - 0.28 * turn_mag, 0.56, 1.32)
        slack = 0.48 if road.surface_hazard_ahead < 0.5 else 0.30
        k_ln = 1.75 if road.online_detour_ratio > 1.15 else 1.40
        la = 0.76 if turn_mag > 0.42 else 0.96
    api.set_field_params(
        v_max=min(p.v_max, v_cap),
        k_lane=max(p.k_lane, k_ln),
        corridor_slack_m=slack,
        lateral_bias=0.0,
        lookahead_scale=min(p.lookahead_scale, la),
        exploration_temp=0.0 if road.scene_is_indoor else min(p.exploration_temp, 0.03),
        mode_tag="ONLINE_SEMANTIC_ASTAR",
        reason="Track pure-sensor online semantic-occupancy A* corridor",
    )
    return True
