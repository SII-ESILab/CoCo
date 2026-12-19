def apply_skill(api):
    agents = api.get_dynamic_agents(radius_m=4.6)
    ego = api.get_ego_state()
    road = api.get_road_geometry()
    p = api.current_params()
    fx = sin(ego.yaw)
    fz = -cos(ego.yaw)
    slow_ahead = []
    for a in agents:
        if a.agent_type != "PED":
            continue
        if a.rel_forward < 0.65 or a.rel_forward > 4.0 or abs(a.rel_left) > 0.95:
            continue
        v_fwd = a.vx * fx + a.vz * fz
        if -0.10 <= v_fwd <= 0.78:
            slow_ahead.append(a)
    if not slow_ahead:
        return False
    a = slow_ahead[0]
    go_left = (a.rel_left <= 0.15)
    if go_left and (road.left_clear_m < 1.10 or road.veh_lane_side == 1):
        go_left = False
    elif (not go_left) and (road.right_clear_m < 1.10 or road.veh_lane_side == -1):
        go_left = True
    step = 0.54 if road.mission_corridor_width_m <= 2.4 else 0.85
    base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
    bias = clip(base_d + (step if go_left else -step), -2.35, 2.35) if road.mission_corridor_width_m > 2.4 else (step if go_left else -step)
    api.set_field_params(
        v_max=min(p.v_max, 0.74),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, 0.50 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.50),
        social_radius=max(p.social_radius, 1.55),
        mode_tag="OVERTAKE_SLOW_WALKER",
        reason="Polite wide overtake of slower pedestrian ahead",
    )
    return True
