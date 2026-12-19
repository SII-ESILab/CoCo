def apply_skill(api):
    road = api.get_road_geometry()
    p = api.current_params()
    near_turn = road.next_turn_dist_m < 4.2 and abs(road.next_turn_angle_rad) > 0.42
    curved = max(road.curvature_ego, road.max_curvature) > 0.28
    if not near_turn and not curved:
        return False
    turn_mag = abs(road.next_turn_angle_rad) if near_turn else 0.65
    v_turn = clip(0.90 - 0.26 * turn_mag, 0.46, 0.82)
    keep_bias = p.lateral_bias if (road.mission_corridor_width_m > 2.4 and road.next_turn_dist_m > 2.6) else 0.0
    api.set_field_params(
        v_max=min(p.v_max, v_turn),
        k_lane=max(p.k_lane, 1.90 if road.mission_corridor_width_m <= 2.4 else 1.15),
        lateral_bias=keep_bias,
        lookahead_scale=0.72,
        mode_tag="TURN_ANTICIPATION",
        reason="Turn-by-turn smooth corner deceleration",
    )
    return True
