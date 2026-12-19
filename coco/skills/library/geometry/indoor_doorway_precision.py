def apply_skill(api):
    road = api.get_road_geometry()
    p = api.current_params()
    if not road.scene_is_indoor:
        return False
    tight = (
        road.online_corridor_clear_m < 0.52
        or min(road.left_clear_m, road.right_clear_m) < 0.62
        or road.front_clear_m < 1.25
    )
    if not tight:
        return False
    lc = min(road.left_clear_m, 2.0)
    rc = min(road.right_clear_m, 2.0)
    center_nudge = clip((lc - rc) * 0.24, -0.28, 0.28)
    v_cap = clip(0.46 + 0.55 * max(0.0, min(road.online_corridor_clear_m, road.front_clear_m) - 0.18), 0.44, 0.84)
    api.set_field_params(
        v_max=min(p.v_max, v_cap),
        k_lane=max(p.k_lane, 2.40),
        lateral_bias=center_nudge,
        corridor_slack_m=0.22,
        lookahead_scale=0.56,
        exploration_temp=0.0,
        mode_tag="INDOOR_DOORWAY_PRECISION",
        reason="Zero-clip indoor doorway & furniture centering precision mode",
    )
    return True
