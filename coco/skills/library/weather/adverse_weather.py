def apply_skill(api):
    ego = api.get_ego_state()
    p = api.current_params()
    low_grip = ego.traction_est < 0.80
    heavy_dropout = ego.lidar_dropout_ratio > 0.68 or ego.gps_dropout_s > 1.8
    if not low_grip and not heavy_dropout:
        return False
    api.set_field_params(
        v_max=min(p.v_max, 0.80 if low_grip else 0.90),
        social_radius=max(p.social_radius, 1.45),
        lookahead_scale=0.85,
        mode_tag="WEATHER_CAUTIOUS_CRUISE",
        reason="Low traction or severe weather sensor dropout",
    )
    return True
