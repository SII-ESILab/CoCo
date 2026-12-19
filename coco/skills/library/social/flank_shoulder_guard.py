def apply_skill(api):
    agents = api.get_dynamic_agents(radius_m=2.2)
    road = api.get_road_geometry()
    p = api.current_params()
    flankers = [
        a for a in agents
        if a.agent_type in ("PED", "BIKE")
        and -0.25 <= a.rel_forward <= 0.95
        and abs(a.rel_left) < 1.18
        and a.surface_dist_m < 0.95
    ]
    if not flankers:
        return False
    f = flankers[0]
    go_left = f.rel_left <= 0.0
    safe_clear = road.left_clear_m if go_left else road.right_clear_m
    ego = api.get_ego_state()
    lateral = -f.vx * cos(ego.yaw) - f.vz * sin(ego.yaw)
    # A faster walker coming from behind can draw level while the controller
    # decelerates. Use one control interval plus the yield ramp in the lattice.
    along = f.vx * sin(ego.yaw) - f.vz * cos(ego.yaw)
    horizon = 0.10 + max(ego.speed, 0.0) / 2.35
    reaches_front = f.rel_forward + max(0.0, along - ego.speed) * horizon >= 0.0
    # Keep a stopped robot out of the crossing for longer. While moving,
    # continue steering away unless a collision is imminent.
    risk_window = 1.5 if ego.speed < 0.05 else 0.5
    approaching = (reaches_front and f.ttc_s < risk_window
                   and f.rel_forward <= ego.robot_radius + f.radius
                   and f.rel_left * lateral < -0.12 and f.surface_dist_m < 0.68 and f.speed > 0.25)
    if safe_clear < 0.85 or approaching:
        must_pause = f.surface_dist_m < (0.68 if f.speed > 0.18 else 0.58)
        api.set_field_params(
            v_max=0.0 if must_pause else min(p.v_max, 0.24),
            yield_wait=p.yield_wait or must_pause,
            exploration_temp=0.0,
            mode_tag="FLANK_SHOULDER_GUARD",
            reason="Pause in narrow pinch beside flanking pedestrian",
        )
        return True
    step = 0.52 if road.mission_corridor_width_m <= 2.4 else 0.75
    base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
    bias = clip(base_d + (step if go_left else -step), -1.65, 1.65) if road.mission_corridor_width_m > 2.4 else (step if go_left else -step)
    api.set_field_params(
        v_max=min(p.v_max, 0.34 if f.surface_dist_m < 0.68 else 0.48),
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, 0.58 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.55),
        k_repulse=max(p.k_repulse, 2.05),
        social_radius=max(p.social_radius, 1.65),
        exploration_temp=0.0,
        mode_tag="FLANK_SHOULDER_GUARD",
        reason="Nudge smoothly away from shoulder-grazing flanking pedestrian",
    )
    return True
