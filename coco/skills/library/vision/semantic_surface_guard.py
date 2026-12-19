def apply_skill(api):
    road = api.get_road_geometry()
    p = api.current_params()
    if road.scene_is_indoor or road.surface_hazard_ahead < 0.8:
        return False
    c_c = road.surface_center_cost
    c_l = road.surface_left_cost
    c_r = road.surface_right_cost
    best_side = min(c_l, c_r)
    if best_side >= c_c - 0.85:
        api.set_field_params(
            v_max=min(p.v_max, 0.72),
            mode_tag="SEMANTIC_HAZARD_CAUTION",
            reason="Cautious speed across visually detected non-sidewalk surface",
        )
        return True
    go_left = c_l <= c_r
    safe_clr = road.left_clear_m if go_left else road.right_clear_m
    if safe_clr < 0.85:
        return False
    mag = 0.78 if road.surface_hazard_ahead >= 1.5 else 0.62
    bias = clip(road.center_offset_m + (mag if go_left else -mag), -1.65, 1.65)
    api.set_field_params(
        v_max=min(p.v_max, 0.76),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, abs(bias) + 0.45),
        k_lane=1.05,
        mode_tag="SEMANTIC_SURFACE_GUARD",
        reason="Steer onto visually verified walkable sidewalk/crosswalk away from road or lawn",
    )
    return True
