def apply_skill(api):
    road = api.get_road_geometry()
    goal = api.get_nav_goal()
    tl = api.get_traffic_light()
    p = api.current_params()
    if road.mission_corridor_width_m <= 2.4:
        return False
    if goal.checkpoints_remaining == 0 and goal.dist_m < 4.5:
        api.set_field_params(
            corridor_slack_m=max(p.corridor_slack_m, 1.30),
            mode_tag="COARSE_GOAL_APPROACH",
            reason="Relax coarse corridor near destination",
        )
        return True
    if tl.crosswalk_detected or (road.next_turn_dist_m < 3.5 and abs(road.next_turn_angle_rad) > 0.50):
        api.set_field_params(
            corridor_slack_m=max(p.corridor_slack_m, 1.30),
            mode_tag="COARSE_JUNCTION_FLEX",
            reason="Flexible coarse corridor through junction or crosswalk",
        )
        return True
    lw = road.left_wall_dist_m
    rw = road.right_wall_dist_m
    cur_d = road.center_offset_m
    # Pull gently back toward sidewalk center (~2.15m from continuous facade) whenever drifting out toward a wide open roadway (>6.5m opposite)!
    left_drifted = (2.45 < lw < 5.5) and (rw > 6.5) and (road.left_clear_m > 1.25)
    right_drifted = (2.45 < rw < 5.5) and (lw > 6.5) and (road.right_clear_m > 1.25)
    if left_drifted:
        err = min(1.25, lw - 2.15)
        desired = clip(cur_d + err * 0.72, -0.25, 1.55)
        api.set_field_params(
            v_max=min(p.v_max, 0.90),
            lateral_bias=desired,
            corridor_slack_m=max(p.corridor_slack_m, abs(desired) + 0.55),
            k_lane=0.85,
            mode_tag="COARSE_SIDEWALK_HUG",
            reason="Hold left sidewalk safely away from wide open roadway",
        )
        return True
    if right_drifted:
        err = min(1.25, rw - 2.15)
        desired = clip(cur_d - err * 0.72, -1.55, 0.25)
        api.set_field_params(
            v_max=min(p.v_max, 0.90),
            lateral_bias=desired,
            corridor_slack_m=max(p.corridor_slack_m, abs(desired) + 0.55),
            k_lane=0.85,
            mode_tag="COARSE_SIDEWALK_HUG",
            reason="Hold right sidewalk safely away from wide open roadway",
        )
        return True
    api.set_field_params(
        corridor_slack_m=max(p.corridor_slack_m, 1.15),
        k_lane=1.05,
        mode_tag="COARSE_CORRIDOR_FLEX",
        reason="Coarse BEV corridor adaptive sidewalk tracking",
    )
    return True
