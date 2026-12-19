def apply_skill(api):
    tl = api.get_traffic_light()
    road = api.get_road_geometry()
    p = api.current_params()
    if not tl.crosswalk_detected or tl.dist_to_stop_line_m > 8.5:
        return False
    if road.mission_corridor_width_m <= 2.2 or abs(tl.crosswalk_center_u) < 0.12:
        return False
    # crosswalk_center_u < 0 means zebra stripes are to our LEFT (+lateral_bias)
    u_shift = clip(-tl.crosswalk_center_u * 1.40, -1.25, 1.25)
    target_bias = clip(road.center_offset_m + u_shift, -2.2, 2.2)
    api.set_field_params(
        v_max=min(p.v_max, 0.84),
        lateral_bias=target_bias,
        corridor_slack_m=max(p.corridor_slack_m, abs(target_bias) + 0.45),
        mode_tag="VISUAL_CROSSWALK_SEEK",
        reason="Align laterally onto visually detected zebra crosswalk stripes",
    )
    return True
