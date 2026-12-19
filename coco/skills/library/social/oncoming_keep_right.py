def apply_skill(api):
    agents = api.get_dynamic_agents(radius_m=6.4)
    ego = api.get_ego_state()
    road = api.get_road_geometry()
    p = api.current_params()
    fx = sin(ego.yaw)
    fz = -cos(ego.yaw)
    oncoming = []
    for a in agents:
        if a.agent_type != "PED":
            continue
        if a.rel_forward < 1.1 or a.rel_forward > 6.2 or abs(a.rel_left) > 1.35:
            continue
        v_fwd = a.vx * fx + a.vz * fz
        if v_fwd < -0.30:
            oncoming.append(a)
    if not oncoming:
        return False
    a = oncoming[0]
    # Standard right-hand passing etiquette unless blocked by wall or vehicle roadway
    prefer_right = (a.rel_left >= -0.20)
    if prefer_right and (road.right_clear_m < 1.05 or road.veh_lane_side == -1):
        prefer_right = False
    elif (not prefer_right) and (road.left_clear_m < 1.05 or road.veh_lane_side == 1):
        prefer_right = True
    step = 0.44 if road.mission_corridor_width_m <= 2.4 else 0.72
    base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
    bias = clip(base_d + (-step if prefer_right else step), -2.35, 2.35) if road.mission_corridor_width_m > 2.4 else (-step if prefer_right else step)
    api.set_field_params(
        v_max=min(p.v_max, 0.70),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, 0.42 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.45),
        social_radius=max(p.social_radius, 1.55),
        mode_tag="ONCOMING_KEEP_RIGHT",
        reason="Early keep-right negotiation with oncoming pedestrian",
    )
    return True
