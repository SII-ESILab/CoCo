def apply_skill(api):
    road = api.get_road_geometry()
    goal = api.get_nav_goal()
    p = api.current_params()
    if road.front_clear_m >= 2.65:
        return False
    if goal.checkpoints_remaining == 0 and goal.dist_m < 2.2:
        return False
    agents = api.get_dynamic_agents(radius_m=3.0)
    dyn_front = [a for a in agents if a.rel_forward > 0.05 and a.rel_forward < 2.55 and abs(a.rel_left) < 0.95]
    if dyn_front:
        return False
    fl = road.front_left_clear_m
    fr = road.front_right_clear_m
    lc = road.left_clear_m
    rc = road.right_clear_m
    road_on_right = (road.veh_lane_side < -0.5) or (road.left_wall_dist_m < 4.5 and road.right_wall_dist_m > 6.8)
    road_on_left = (road.veh_lane_side > 0.5) or (road.right_wall_dist_m < 4.5 and road.left_wall_dist_m > 6.8)
    score_l = fl + 0.45 * min(lc, 3.2) + 0.30 * min(road.long_clear_left_m, 7.0) - (2.8 if road_on_left else 0.0)
    score_r = fr + 0.45 * min(rc, 3.2) + 0.30 * min(road.long_clear_right_m, 7.0) - (2.8 if road_on_right else 0.0)
    if road.best_gap_depth_m > 2.5:
        if road.best_gap_left_rad > 0.15 and not road_on_left:
            score_l += 0.75
        elif road.best_gap_left_rad < -0.15 and not road_on_right:
            score_r += 0.75
    go_left = score_l >= score_r
    if go_left and lc < 0.85 and rc >= 1.10:
        go_left = False
    elif (not go_left) and rc < 0.85 and lc >= 1.10:
        go_left = True
    step = 0.80 if road.mission_corridor_width_m > 2.4 else 0.56
    base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
    bias = clip(base_d + (step if go_left else -step), -1.85, 1.85) if road.mission_corridor_width_m > 2.4 else (step if go_left else -step)
    v_slalom = clip(0.42 + 0.14 * road.front_clear_m, 0.38, 0.68)
    api.set_field_params(
        v_max=min(p.v_max, v_slalom),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, 0.68 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.58),
        k_lane=min(p.k_lane, 0.95),
        lookahead_scale=0.84,
        horizon_scale=max(p.horizon_scale, 1.55),
        commit_s=max(p.commit_s, 1.75),
        mode_tag="SIDEWALK_CLUTTER_SLALOM",
        reason="Curb-safe long-horizon slalom around static sidewalk encroachment",
    )
    return True
