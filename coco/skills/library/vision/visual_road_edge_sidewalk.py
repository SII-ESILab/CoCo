def apply_skill(api):
    tl = api.get_traffic_light()
    road = api.get_road_geometry()
    goal = api.get_nav_goal()
    p = api.current_params()
    if tl.road_asphalt_side == 0 or tl.crosswalk_detected:
        return False
    if road.mission_corridor_width_m <= 2.4:
        return False
    if goal.checkpoints_remaining == 0 and goal.dist_m < 4.0:
        return False
    # road_asphalt_side == +1 means dark asphalt road on LEFT -> step RIGHT (-bias); -1 -> step LEFT (+bias)
    safe_dir = -1.0 if tl.road_asphalt_side > 0 else 1.0
    safe_clear = road.right_clear_m if safe_dir < 0 else road.left_clear_m
    if safe_clear < 1.15:
        return False
    desired = clip(road.center_offset_m + safe_dir * 0.72, -1.55, 1.55)
    api.set_field_params(
        v_max=min(p.v_max, 0.86),
        lateral_bias=desired,
        corridor_slack_m=max(p.corridor_slack_m, abs(desired) + 0.55),
        k_lane=0.82,
        mode_tag="VISUAL_SIDEWALK_KEEP",
        reason="Visually separate lighter paved sidewalk from dark asphalt roadway",
    )
    return True
