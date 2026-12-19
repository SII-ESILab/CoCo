def apply_skill(api):
    agents = api.get_dynamic_agents(radius_m=5.8)
    ego = api.get_ego_state()
    p = api.current_params()
    lnx = -cos(ego.yaw)
    lnz = -sin(ego.yaw)
    crossers = []
    for a in agents:
        if a.agent_type not in ("PED", "BIKE"):
            continue
        if a.rel_forward < 0.15 or a.rel_forward > 4.8 or abs(a.rel_left) > 2.6:
            continue
        v_left = a.vx * lnx + a.vz * lnz
        moving_toward_path = (a.rel_left * v_left < -0.18) and (abs(v_left) > 0.35)
        if moving_toward_path:
            crossers.append(a)
    if not crossers:
        return False
    c = crossers[0]
    must_wait = (
        ego.stuck_duration_s < 2.2
        and (
            (c.ttc_s < 2.1 and c.dist_m < 3.4 and abs(c.rel_left) < 1.6)
            or (c.surface_dist_m < 1.35 and abs(c.rel_left) < 1.15)
        )
    )
    v_y = 0.0 if must_wait else min(p.v_max, clip(0.24 + 0.14 * c.surface_dist_m, 0.24, 0.58))
    api.set_field_params(
        v_max=v_y,
        yield_wait=must_wait,
        k_repulse=max(p.k_repulse, 1.75),
        social_radius=max(p.social_radius, 1.60),
        mode_tag="CROSSING_FLOW_YIELD",
        reason="Yield smoothly to perpendicularly crossing pedestrian",
    )
    return True
