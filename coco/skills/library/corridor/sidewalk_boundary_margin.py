def apply_skill(api):
    road = api.get_road_geometry()
    goal = api.get_nav_goal()
    tl = api.get_traffic_light()
    p = api.current_params()
    if goal.checkpoints_remaining == 0 and goal.dist_m < 2.8:
        return False
    if tl.crosswalk_detected:
        return False
    lc = road.left_clear_m
    rc = road.right_clear_m
    lw = road.left_wall_dist_m
    rw = road.right_wall_dist_m
    cur_d = road.center_offset_m
    is_coarse = road.mission_corridor_width_m > 2.4
    # Distinguish a wall-to-roadway sidewalk (push limit 0.78m!) from an enclosed/plaza boundary (1.18m cushion!)
    road_on_right = (road.veh_lane_side < -0.5) or (lw < 4.2 and rw > 6.8)
    road_on_left = (road.veh_lane_side > 0.5) or (rw < 4.2 and lw > 6.8)
    l_thresh = 0.78 if road_on_right else 1.18
    r_thresh = 0.78 if road_on_left else 1.18
    left_tight = (min(lc, lw) < l_thresh) and (rc > 2.15) and (road.veh_lane_side != -1)
    right_tight = (min(rc, rw) < r_thresh) and (lc > 2.15) and (road.veh_lane_side != 1)
    if left_tight and not right_tight:
        cap = 0.28 if road_on_right else 0.55
        nudge = min(cap, (l_thresh + 0.16 - min(lc, lw)) * 0.70)
        bias = clip(cur_d - nudge, -1.85, 1.85) if is_coarse else clip(-nudge, -0.52, 0.0)
        api.set_field_params(
            lateral_bias=bias,
            corridor_slack_m=max(p.corridor_slack_m, abs(bias) + 0.40),
            horizon_scale=max(p.horizon_scale, 1.35),
            mode_tag="BOUNDARY_SAFE_MARGIN",
            reason="Roadway-safe margin cushion off close left wall/boundary",
        )
        return True
    if right_tight and not left_tight:
        cap = 0.28 if road_on_left else 0.55
        nudge = min(cap, (r_thresh + 0.16 - min(rc, rw)) * 0.70)
        bias = clip(cur_d + nudge, -1.85, 1.85) if is_coarse else clip(nudge, 0.0, 0.52)
        api.set_field_params(
            lateral_bias=bias,
            corridor_slack_m=max(p.corridor_slack_m, abs(bias) + 0.40),
            horizon_scale=max(p.horizon_scale, 1.35),
            mode_tag="BOUNDARY_SAFE_MARGIN",
            reason="Roadway-safe margin cushion off close right wall/boundary",
        )
        return True
    return False
