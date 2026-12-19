def apply_skill(api):
    groups = api.get_social_groups(radius_m=7.0)
    agents = api.get_dynamic_agents(radius_m=5.8)
    ego = api.get_ego_state()
    road = api.get_road_geometry()
    p = api.current_params()
    lnx = -cos(ego.yaw)
    lnz = -sin(ego.yaw)
    target_left = None
    tl = api.get_traffic_light()
    if (not road.scene_is_indoor and road.next_turn_dist_m > 4.0 and abs(road.heading_err_rad) < 0.80
            and not (tl.crosswalk_detected or tl.incoming_cross_traffic or road.online_crosswalk_active)
            and not (p.stop_line_active or p.full_stop_hold or p.yield_wait or p.reverse_escape)):
        # A yaw correction can put both pedestrians on the other side of the image.
        # Keep the passing side in the street frame while there is a clear outer gap.
        people = [d for d in api.get_visual_detections("PED", 5.6)
                  if d.score >= 0.40 and 0.75 < d.rel_forward < 5.3 and abs(d.rel_left) < 2.7]
        if len(people) >= 2 and min(d.rel_forward for d in people) < 4.5:
            lateral = [(d.wx - ego.x) * road.left_nx + (d.wz - ego.z) * road.left_nz for d in people]
            side = 1.0 if max(lateral) < -0.05 else (-1.0 if min(lateral) > 0.05 else 0.0)
            clear = road.left_clear_m if side > 0.0 else road.right_clear_m
            front = road.front_left_clear_m if side > 0.0 else road.front_right_clear_m
            if (side and max(lateral) - min(lateral) > 0.35 and min(abs(v) for v in lateral) < 1.3
                    and clear > 1.15 and front > 1.45 and road.veh_lane_side * side <= 0.0):
                limit = 0.62 if road.mission_corridor_width_m <= 2.4 else 1.80
                bias = clip(road.center_offset_m + side * 0.38, -limit, limit)
                api.set_field_params(
                    lateral_bias=bias, v_max=min(p.v_max, 0.48), k_lane=max(p.k_lane, 2.6),
                    social_radius=max(p.social_radius, 1.75), exploration_temp=0.0,
                    corridor_slack_m=max(p.corridor_slack_m, abs(bias) + 0.35),
                    mode_tag="GROUP_OUTER_EDGE", reason="Keep the unobstructed side of a pedestrian pair",
                )
                return True
    if groups:
        g = groups[0]
        target_left = (g.cx - ego.x) * lnx + (g.cz - ego.z) * lnz
    else:
        cluster = [a for a in agents if a.agent_type == "PED" and a.rel_forward > 0.2 and a.rel_forward < 5.2 and abs(a.rel_left) < 1.85 and a.speed < 0.45]
        if len(cluster) >= 2:
            target_left = sum(a.rel_left for a in cluster) / float(len(cluster))
    if target_left is None:
        return False
    go_left = target_left <= 0.0
    if go_left and (road.left_clear_m < 1.10 or road.veh_lane_side == 1):
        go_left = False
    elif (not go_left) and (road.right_clear_m < 1.10 or road.veh_lane_side == -1):
        go_left = True
    step = 0.62 if road.mission_corridor_width_m <= 2.4 else 1.05
    base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
    bias = clip(base_d + (step if go_left else -step), -2.35, 2.35) if road.mission_corridor_width_m > 2.4 else (step if go_left else -step)
    api.set_field_params(
        v_max=min(p.v_max, 0.54),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, 0.72 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.65),
        k_repulse=max(p.k_repulse, 1.95),
        social_radius=max(p.social_radius, 1.75),
        mode_tag="FRONT_CLUSTER_DETOUR",
        reason="Wide outer-edge O-space detour around pedestrian group or queue",
    )
    return True
