def apply_skill(api):
    agents = api.get_dynamic_agents(radius_m=9.5)
    ego = api.get_ego_state()
    road = api.get_road_geometry()
    p = api.current_params()
    if p.full_stop_hold or p.yield_wait:
        return False
    bikes = [
        a for a in agents
        if (a.agent_type == "BIKE" or (a.agent_type == "PED" and a.speed > 1.80))
        and a.rel_forward > -0.5
        and a.rel_forward < 9.2
        and abs(a.rel_left) < 2.6
    ]
    if not bikes:
        return False
    b = bikes[0]
    if b.ttc_s > 3.6 and b.dist_m > 5.0:
        return False
    fx = sin(ego.yaw)
    fz = -cos(ego.yaw)
    lnx = -cos(ego.yaw)
    lnz = -sin(ego.yaw)
    v_fwd = b.vx * fx + b.vz * fz
    v_left = b.vx * lnx + b.vz * lnz
    # Crossing perpendicularly across our path -> hold cleanly so cyclist zips past in front!
    is_crossing = (abs(v_left) > abs(v_fwd) * 0.95) and (b.rel_left * v_left < -0.25)
    if is_crossing:
        must_wait = (b.ttc_s < 2.4 and b.dist_m < 6.5) or (b.surface_dist_m < 1.8 and abs(b.rel_left) < 1.8)
        api.set_field_params(
            v_max=0.0 if must_wait else min(p.v_max, 0.36),
            yield_wait=must_wait,
            social_radius=max(p.social_radius, 1.85),
            mode_tag="FAST_CYCLIST_EVADE",
            reason="Yield to perpendicularly crossing fast cyclist",
        )
        return True
    # Head-on / same-corridor fast cyclist -> NEVER freeze in their lane! Actively sidestep out of their line!
    want_left = b.rel_left <= 0.0
    if want_left and road.left_clear_m < 0.90 and road.right_clear_m >= 1.05:
        want_left = False
    elif (not want_left) and road.right_clear_m < 0.90 and road.left_clear_m >= 1.05:
        want_left = True
    step = 0.78 if road.mission_corridor_width_m <= 2.4 else 1.05
    base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
    bias = clip(base_d + (step if want_left else -step), -1.65, 1.65) if road.mission_corridor_width_m > 2.4 else (step if want_left else -step)
    api.set_field_params(
        v_max=min(p.v_max, 0.76),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, 0.85 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.65),
        k_repulse=max(p.k_repulse, 2.30),
        social_radius=max(p.social_radius, 1.90),
        mode_tag="FAST_CYCLIST_EVADE",
        reason="Active lateral sidestep out of oncoming fast cyclist lane",
    )
    return True
