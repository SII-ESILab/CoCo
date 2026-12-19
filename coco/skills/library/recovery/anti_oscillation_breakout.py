def apply_skill(api):
    ego = api.get_ego_state()
    road = api.get_road_geometry()
    p = api.current_params()
    if p.full_stop_hold or p.stop_line_active or p.yield_wait:
        return False
    goal = api.get_nav_goal()
    if goal.checkpoints_remaining == 0 and goal.dist_m < 2.2:
        return False
    oscillating = (
        (ego.oscillation_score >= 0.42 and ego.net_progress_4s_m < 0.75)
        or ego.reversal_count_recent >= 3
        or (ego.revisit_heat >= 0.55 and ego.net_progress_4s_m < 0.65)
        or (ego.stuck_duration_s >= 1.75 and ego.net_progress_4s_m < 0.65)
    )
    if not oscillating:
        return False
    # NEVER lunge laterally when ANY pedestrian/bike/vehicle is close ahead!
    agents = api.get_dynamic_agents(radius_m=2.6)
    close_human = [
        a for a in agents
        if a.rel_forward > -0.15 and a.dist_m < 1.95 and (a.agent_type in ("PED", "BIKE", "VEH"))
    ]
    if close_human:
        return False
    # Penalize BOTH observed motor-vehicle lanes AND facade-inferred open roadways!
    road_on_right = (road.veh_lane_side < -0.5) or (road.left_wall_dist_m < 4.5 and road.right_wall_dist_m > 6.8)
    road_on_left = (road.veh_lane_side > 0.5) or (road.right_wall_dist_m < 4.5 and road.left_wall_dist_m > 6.8)
    l_sc = 0.85 * road.long_clear_left_m + 0.65 * road.front_left_clear_m + 0.35 * road.left_clear_m - (3.5 if road_on_left else 0.0)
    r_sc = 0.85 * road.long_clear_right_m + 0.65 * road.front_right_clear_m + 0.35 * road.right_clear_m - (3.5 if road_on_right else 0.0)
    if road.best_gap_depth_m > 2.2:
        if road.best_gap_left_rad > 0.14 and not road_on_left:
            l_sc += 1.4
        elif road.best_gap_left_rad < -0.14 and not road_on_right:
            r_sc += 1.4
    go_left = l_sc >= r_sc
    side_clr = road.left_clear_m if go_left else road.right_clear_m
    is_coarse = road.mission_corridor_width_m > 2.4
    raw_step = 1.15 if is_coarse else 0.72
    step = min(raw_step, max(0.35, side_clr - 0.55))
    base_d = road.center_offset_m if is_coarse else 0.0
    bias = clip(base_d + (step if go_left else -step), -2.35, 2.35) if is_coarse else (step if go_left else -step)
    sev = clip(ego.oscillation_score + 0.35 * ego.revisit_heat, 0.35, 1.0)
    api.set_field_params(
        v_max=min(max(p.v_max, 0.48), 0.68),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, (abs(bias) + 0.90) if is_coarse else 1.00),
        k_lane=0.65,
        exploration_temp=clip(0.42 + 0.38 * sev, 0.42, 0.78),
        horizon_scale=1.90,
        commit_s=2.40,
        taboo_weight=3.00,
        mode_tag="ANTI_OSCILLATION_BREAKOUT",
        reason="Break repetitive oscillation via taboo memory & legal-set stochastic gap commit",
    )
    return True
