def apply_skill(api):
    road = api.get_road_geometry()
    goal = api.get_nav_goal()
    p = api.current_params()
    if road.mission_corridor_width_m <= 2.4:
        return False
    if goal.checkpoints_remaining == 0 and goal.dist_m < 4.0:
        return False
    if road.front_clear_m < 3.2 or min(road.left_clear_m, road.right_clear_m) < 1.45:
        return False
    # Stay calmer when walking along an asymmetric sidewalk adjacent to a wide open roadway
    road_adj = (road.left_wall_dist_m < 4.5 and road.right_wall_dist_m > 6.8) or (road.right_wall_dist_m < 4.5 and road.left_wall_dist_m > 6.8)
    temp = 0.08 if road_adj else 0.14
    api.set_field_params(
        exploration_temp=max(p.exploration_temp, temp),
        horizon_scale=max(p.horizon_scale, 1.40),
        commit_s=max(p.commit_s, 1.90),
        mode_tag="NATURAL_LEGAL_CRUISE",
        reason="Natural everyday variability strictly inside wide legal sidewalk corridor",
    )
    return True
