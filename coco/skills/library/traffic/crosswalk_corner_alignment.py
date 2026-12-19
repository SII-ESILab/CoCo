def apply_skill(api):
    road = api.get_road_geometry()
    p = api.current_params()
    if road.scene_is_indoor or (not road.online_astar_active):
        return False
    if p.full_stop_hold or p.stop_line_active or p.yield_wait:
        return False
    bend = road.online_corner_bend_rad
    if bend < 0.42:
        return False
    if not (road.online_intersection_mode or road.online_crosswalk_active or road.surface_hazard_ahead >= 0.5):
        return False
    v_cap = 0.58 if bend >= 0.78 else 0.70
    api.set_field_params(
        v_max=min(p.v_max, v_cap),
        k_lane=max(p.k_lane, 2.30),
        corridor_slack_m=min(p.corridor_slack_m, 0.24) if p.corridor_slack_m > 0.0 else 0.24,
        lookahead_scale=min(p.lookahead_scale, 0.58),
        exploration_temp=0.0,
        mode_tag="CROSSWALK_CORNER_ALIGNMENT",
        reason="Tighten corner alignment speed and lookahead to prevent intersection corner clipping",
    )
    return True
