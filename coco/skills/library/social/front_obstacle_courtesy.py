def apply_skill(api):
    agents = api.get_dynamic_agents(radius_m=5.5)
    road = api.get_road_geometry()
    ego = api.get_ego_state()
    p = api.current_params()
    front = [a for a in agents if a.agent_type == "PED" and a.rel_forward > 0.05 and a.rel_forward < 4.6 and abs(a.rel_left) < 1.55]
    if not front:
        return False
    nearest = front[0]
    v_soc = clip(0.26 + 0.13 * nearest.surface_dist_m, 0.24, 0.70)
    if nearest.ttc_s < 2.2:
        v_soc = min(v_soc, 0.36)
    bias = p.lateral_bias
    if abs(nearest.rel_left) < 1.05 and nearest.dist_m < 4.0:
        want_left = nearest.rel_left <= 0.0
        step = 0.44 if road.mission_corridor_width_m <= 2.4 else 0.72
        base_d = road.center_offset_m if road.mission_corridor_width_m > 2.4 else 0.0
        if want_left and road.left_clear_m >= 1.05:
            bias = clip(base_d + step, -1.65, 1.65) if road.mission_corridor_width_m > 2.4 else step
        elif (not want_left) and road.right_clear_m >= 1.05:
            bias = clip(base_d - step, -1.65, 1.65) if road.mission_corridor_width_m > 2.4 else -step
    is_moving = nearest.speed > 0.20 or nearest.ttc_s < 1.75
    must_wait = (
        is_moving
        and ego.stuck_duration_s < 3.0
        and (
            (nearest.surface_dist_m < 1.32 and abs(nearest.rel_left) < 0.92 and nearest.rel_forward > 0.05)
            or (nearest.ttc_s < 1.85 and nearest.surface_dist_m < 2.00 and abs(nearest.rel_left) < 0.98)
        )
    )
    # Predict where an approaching pedestrian will be when we reach them.
    # Yield before occupying their path, even when the present bearing is wide.
    if (nearest.age_frames >= 3 and 0.25 < nearest.speed <= 1.8
            and 1.0 < nearest.rel_forward < 3.8 and ego.stuck_duration_s < 2.2):
        along = nearest.vx * sin(ego.yaw) - nearest.vz * cos(ego.yaw)
        lateral = -nearest.vx * cos(ego.yaw) - nearest.vz * sin(ego.yaw)
        closing = max(0.0, ego.speed) - along
        eta = nearest.rel_forward / max(0.1, closing)
        predicted = nearest.rel_left + lateral * min(eta, 1.4)
        if (closing > 0.5 and eta < 2.4 and abs(predicted) < 0.95
                and abs(lateral) > max(0.25, abs(along) * 0.6) and lateral * nearest.rel_left < 0):
            must_wait = True
    if (not is_moving or ego.stuck_duration_s >= 3.0) and nearest.surface_dist_m < 1.45:
        v_soc = min(v_soc, 0.38)
    api.set_field_params(
        v_max=min(p.v_max, 0.0 if must_wait else v_soc),
        yield_wait=p.yield_wait or must_wait,
        lateral_bias=bias,
        corridor_slack_m=max(p.corridor_slack_m, 0.46 if road.mission_corridor_width_m <= 2.4 else abs(bias) + 0.50),
        k_repulse=max(p.k_repulse, 1.75),
        social_radius=max(p.social_radius, 1.55),
        exploration_temp=min(p.exploration_temp, 0.03),
        mode_tag="FRONT_SOCIAL_COURTESY",
        reason="Close-range social courtesy yield and personal-space guard",
    )
    return True
