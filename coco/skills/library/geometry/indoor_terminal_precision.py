def apply_skill(api):
    road = api.get_road_geometry()
    goal = api.get_nav_goal()
    p = api.current_params()
    if not road.scene_is_indoor:
        return False
    in_terminal = (goal.checkpoints_remaining == 0 and goal.dist_m <= 1.35)
    tight_relaxed = (road.online_astar_active and 0.10 <= road.online_used_r_hard <= 0.13 and road.online_corridor_clear_m < 0.28)
    if not (in_terminal or tight_relaxed):
        return False
    # Never throttle speed globally: keep crisp 0.72-0.78 m/s so terminal approach & multi-room doorways finish well under 100 steps!
    v_cap = 0.72 if in_terminal else 0.76
    api.set_field_params(
        v_max=min(max(p.v_max, 0.62), v_cap),
        k_lane=max(p.k_lane, 2.45),
        corridor_slack_m=0.20,
        lookahead_scale=0.55,
        exploration_temp=0.0,
        mode_tag="INDOOR_TERMINAL_PRECISION" if in_terminal else "INDOOR_RELAXED_DOORWAY",
        reason="Precision zero-clip indoor terminal & narrow-doorway tracking without cruise throttling",
    )
    return True
