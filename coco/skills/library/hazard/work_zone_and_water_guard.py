def apply_skill(api):
    tl = api.get_traffic_light()
    road = api.get_road_geometry()
    vlm = api.get_vlm_fact()
    p = api.current_params()
    if p.full_stop_hold or p.yield_wait or p.stop_line_active or p.reverse_escape:
        return False
    if tl.work_zone_ahead:
        score_l = road.front_left_clear_m + 0.4 * min(road.left_clear_m, 3.0) - (2.0 if road.veh_lane_side == 1 else 0.0)
        score_r = road.front_right_clear_m + 0.4 * min(road.right_clear_m, 3.0) - (2.0 if road.veh_lane_side == -1 else 0.0)
        go_left = score_l >= score_r
        step = 0.58 if road.mission_corridor_width_m <= 2.4 else 0.95
        base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
        bias = clip(base_d + (step if go_left else -step), -2.2, 2.2) if road.mission_corridor_width_m > 2.4 else (step if go_left else -step)
        api.set_field_params(
            v_max=min(p.v_max, 0.54),
            lateral_bias=bias,
            corridor_slack_m=max(p.corridor_slack_m, 0.75 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.60),
            mode_tag="WORK_ZONE_BYPASS",
            reason="Cautious flank bypass of visually detected work zone",
        )
        return True
    if vlm is not None and vlm.suggested_side in ("LEFT", "RIGHT") and vlm.confidence >= 0.65:
        step = 0.45 if road.mission_corridor_width_m <= 2.4 else 0.85
        bias = step if vlm.suggested_side == "LEFT" else -step
        api.set_field_params(
            v_max=min(p.v_max, 0.70),
            lateral_bias=bias,
            corridor_slack_m=max(p.corridor_slack_m, 0.55),
            mode_tag="VLM_SEMANTIC_HINT",
            reason="Apply rare-VLM semantic side hint",
        )
        return True
    return False
