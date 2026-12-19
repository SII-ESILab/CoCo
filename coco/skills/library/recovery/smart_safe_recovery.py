def apply_skill(api):
    ego = api.get_ego_state()
    road = api.get_road_geometry()
    p = api.current_params()
    tl = api.get_traffic_light()
    distant_sign = tl.state == "STOP_SIGN" and tl.dist_to_stop_line_m > 5.0
    if p.full_stop_hold or (p.stop_line_active and not distant_sign):
        return False
    # A stationary pedestrian can be waiting for us to turn away. Request
    # a turn only under braking, with the opposite side visibly unoccupied.
    if ego.stuck_duration_s >= 6.0 and ego.net_progress_4s_m < 0.08 and abs(ego.speed) < 0.04:
        near = [a for a in api.get_dynamic_agents(radius_m=2.2) if a.agent_type in ("PED", "BIKE", "VEH")]
        if (len(near) == 1 and not p.stop_line_active and (tl.state in ("NONE", "GREEN") or distant_sign)
                and not tl.crosswalk_detected
                and not tl.incoming_cross_traffic):
            a = near[0]
            side = -1.0 if a.rel_left > 0 else 1.0
            gap = road.long_clear_left_m if side > 0 else road.long_clear_right_m
            ped = a.agent_type == "PED" and a.surface_dist_m < 0.40 and a.speed < 0.12
            if (ped and a.visual_confirmed and -0.65 < a.rel_forward < -0.12
                    and abs(a.rel_left) > 0.40 and road.long_clear_center_m > 2.0
                    and road.veh_lane_side * side <= 0 and not p.yield_wait):
                api.set_field_params(
                    v_max=min(p.v_max, 0.25), lateral_bias=side, reverse_escape=False,
                    exploration_temp=0.0, mode_tag="FLANK_SEPARATE",
                    reason="Recheck the open direction after turning away from a stationary pedestrian",
                )
                return True
            bike = (a.agent_type == "BIKE" and a.speed < 0.08 and a.ttc_s > 4.0
                    and abs(a.rel_left) > 0.95 and 0.40 < a.surface_dist_m < 0.88
                    and ego.obstacle_brake_s >= 1.0 and ego.stuck_duration_s >= 8.0)
            if ((ped or bike) and a.visual_confirmed
                    and -0.12 <= a.rel_forward < (1.25 if bike else 0.8) and abs(a.rel_left) > 0.4
                    and gap > 2.5 and road.veh_lane_side * side <= 0):
                api.set_field_params(
                    v_max=0.0, yield_wait=True, lateral_bias=side, reverse_escape=False,
                    exploration_temp=0.0, mode_tag="FLANK_YIELD_TURN",
                    reason="Keep braking and turn away from a stationary shoulder",
                )
                return True
    if p.yield_wait:
        return False
    goal = api.get_nav_goal()
    if goal.checkpoints_remaining == 0 and goal.dist_m < 2.0:
        return False
    if ego.stuck_duration_s < 2.2:
        return False
    agents = api.get_dynamic_agents(radius_m=2.8)
    moving_front = [
        a for a in agents
        if a.rel_forward > 0.0 and abs(a.rel_left) < 1.05 and (a.speed > 0.18 or a.agent_type in ("BIKE", "VEH"))
    ]
    if moving_front:
        return False
    # A forward recovery may have been vetoed on most recent control steps.
    # Reorient away from a stationary shoulder only if that side is open.
    if (ego.obstacle_brake_s >= 0.8 - 1e-6 and ego.net_progress_4s_m < 0.14
            and abs(ego.speed) < 0.08 and tl.state in ("NONE", "GREEN")
            and not tl.crosswalk_detected and not tl.incoming_cross_traffic):
        blockers = [a for a in agents if a.agent_type == "PED" and a.speed <= 0.16
                    and a.rel_forward > 0.0 and abs(a.rel_left) > 0.38
                    and 0.10 < a.surface_dist_m < 0.70 and a.ttc_s > 2.5]
        if blockers:
            side = -1.0 if blockers[0].rel_left > 0.0 else 1.0
            gap = road.front_left_clear_m if side > 0 else road.front_right_clear_m
            depth = road.long_clear_left_m if side > 0 else road.long_clear_right_m
            occupied = any(a.rel_left * side >= 0 and a.dist_m < 1.85 for a in agents)
            shoulder = road.left_clear_m if side > 0 else road.right_clear_m
            if (not occupied and road.veh_lane_side * side < 0.5 and shoulder > 1.2
                    and (gap > 1.2 or depth > 2.5)):
                api.set_field_params(
                    v_max=min(p.v_max, 0.30), lateral_bias=side * 0.75,
                    reverse_escape=False, exploration_temp=0.0, mode_tag="SOCIAL_REORIENT",
                    reason="Stationary flank repeatedly blocks forward recovery",
                )
                return True
    # When even the recovery arc has made no progress, use the nearer
    # part of an observed opening. Never interrupt a pivot or a yield.
    gap = road.best_gap_left_rad
    if (ego.stuck_duration_s >= 8.0 and abs(ego.speed) < 0.06 and abs(ego.yaw_rate) < 0.12
            and ego.net_progress_4s_m < 0.10 and ego.reversal_count_recent == 0
            and (tl.state in ("NONE", "GREEN") or distant_sign)
            and not tl.crosswalk_detected and not tl.incoming_cross_traffic
            and road.front_clear_m < 1.6
            and (abs(road.heading_err_rad) < 1.75
                 or abs(road.heading_err_rad + gap) < abs(road.heading_err_rad) - 0.20)
            and road.best_gap_depth_m > 2.8 and road.best_gap_width_m > 2.0 * ego.robot_radius + 0.55
            and road.veh_lane_side * gap <= 0.0 and abs(gap) < 1.4
            and not any(a.agent_type in ("PED", "BIKE", "VEH") for a in api.get_dynamic_agents(radius_m=3.6))):
        api.set_field_params(
            v_max=min(p.v_max, 0.32), lateral_bias=0.0, reverse_escape=False,
            exploration_temp=0.0, horizon_scale=0.8, mode_tag="GAP_REJOIN",
            reason="Replan through a broad observed gap at low speed",
        )
        return True
    if p.stop_line_active:
        return False
    any_close_human = any(a.agent_type in ("PED", "BIKE") and a.dist_m < 1.85 for a in agents)
    near_static_ped = [a for a in agents if a.rel_forward > 0.0 and abs(a.rel_left) < 1.05]
    if near_static_ped:
        blk = near_static_ped[0]
        go_left = blk.rel_left <= 0.0
    else:
        score_l = 0.8 * road.long_clear_left_m + road.front_left_clear_m + 0.5 * road.left_clear_m - (2.4 if road.veh_lane_side > 0.5 else 0.0)
        score_r = 0.8 * road.long_clear_right_m + road.front_right_clear_m + 0.5 * road.right_clear_m - (2.4 if road.veh_lane_side < -0.5 else 0.0)
        go_left = score_l >= score_r
    if go_left and road.left_clear_m < 0.95 and road.right_clear_m >= 1.15:
        go_left = False
    elif (not go_left) and road.right_clear_m < 0.95 and road.left_clear_m >= 1.15:
        go_left = True
    step = 0.78 if road.mission_corridor_width_m <= 2.4 else 1.15
    base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
    bias = clip(base_d + (step if go_left else -step), -2.05, 2.05) if road.mission_corridor_width_m > 2.4 else (step if go_left else -step)
    need_rev = (ego.stuck_duration_s >= 2.6) and (not any_close_human) and (road.front_clear_m < 1.15)
    v_rec = 0.36 if near_static_ped else 0.60
    api.set_field_params(
        v_max=min(max(p.v_max, v_rec), 0.64 if not near_static_ped else 0.38),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, 0.95 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.80),
        k_lane=0.72,
        exploration_temp=max(p.exploration_temp, 0.62),
        horizon_scale=max(p.horizon_scale, 1.85),
        commit_s=max(p.commit_s, 2.40),
        taboo_weight=max(p.taboo_weight, 3.20),
        reverse_escape=need_rev,
        mode_tag="ANTI_FREEZE_RECOVERY",
        reason="Pedestrian-safe long-horizon bypass recovery from stall",
    )
    return True
