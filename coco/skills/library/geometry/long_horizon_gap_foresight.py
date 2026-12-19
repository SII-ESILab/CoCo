def apply_skill(api):
    road = api.get_road_geometry()
    goal = api.get_nav_goal()
    p = api.current_params()
    if goal.checkpoints_remaining == 0 and goal.dist_m < 2.8:
        return False
    center_closing = (
        road.long_clear_center_m < 2.65
        and max(road.long_clear_left_m, road.long_clear_right_m) > road.long_clear_center_m + 1.8
    ) or (road.ahead_deadend_risk >= 0.45)
    if not center_closing:
        return False
    if road.best_gap_depth_m < 2.6 or abs(road.best_gap_left_rad) < 0.18:
        return False
    road_on_right = (road.veh_lane_side < -0.5) or (road.left_wall_dist_m < 4.5 and road.right_wall_dist_m > 6.8)
    road_on_left = (road.veh_lane_side > 0.5) or (road.right_wall_dist_m < 4.5 and road.left_wall_dist_m > 6.8)
    go_left = road.best_gap_left_rad > 0.0
    if go_left and (road_on_left or road.left_clear_m < 0.95):
        if (not road_on_right) and road.long_clear_right_m > 2.6 and road.right_clear_m >= 1.00:
            go_left = False
        else:
            return False
    elif (not go_left) and (road_on_right or road.right_clear_m < 0.95):
        if (not road_on_left) and road.long_clear_left_m > 2.6 and road.left_clear_m >= 1.00:
            go_left = True
        else:
            return False
    is_coarse = road.mission_corridor_width_m > 2.4
    side_clr = road.left_clear_m if go_left else road.right_clear_m
    mag = min(side_clr - 0.55, clip(0.45 + 0.45 * road.ahead_deadend_risk, 0.45, 0.85) if is_coarse else 0.55)
    if mag < 0.24:
        return False
    base_d = road.center_offset_m if is_coarse else 0.0
    bias = clip(base_d + (mag if go_left else -mag), -1.85, 1.85) if is_coarse else (mag if go_left else -mag)
    v_cap = clip(0.55 + 0.14 * road.long_clear_center_m, 0.48, 0.88)
    api.set_field_params(
        v_max=min(p.v_max, v_cap),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, (abs(bias) + 0.60) if is_coarse else 0.68),
        k_lane=min(p.k_lane, 0.90),
        horizon_scale=max(p.horizon_scale, 1.72),
        commit_s=max(p.commit_s, 1.85),
        exploration_temp=max(p.exploration_temp, 0.16),
        mode_tag="LONG_HORIZON_GAP_FORESIGHT",
        reason="Curb-safe 6-14m LiDAR gap foresight steering around block ahead",
    )
    return True
