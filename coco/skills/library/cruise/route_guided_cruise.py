def apply_skill(api):
    road = api.get_road_geometry()
    goal = api.get_nav_goal()
    v_max = 1.22
    if goal.checkpoints_remaining == 0 and goal.dist_m < 3.4:
        v_max = min(v_max, max(0.36, goal.dist_m * 0.44))
    if road.front_clear_m < 4.2:
        v_max = min(v_max, clip(0.38 + road.front_clear_m * 0.22, 0.38, 1.22))
    api.set_field_params(
        v_max=v_max,
        k_tangent=1.40,
        k_lane=1.55,
        k_boundary=2.10,
        k_repulse=1.25,
        w_vortex=1.00,
        social_radius=1.30,
        lateral_bias=0.0,
        lookahead_scale=1.0,
        corridor_slack_m=0.0,
        exploration_temp=0.06,
        horizon_scale=1.28,
        commit_s=1.45,
        taboo_weight=1.30,
        mode_tag="ROUTE_GUIDED_CRUISE",
        reason="Smooth route-guided urban cruise",
    )
    return True
