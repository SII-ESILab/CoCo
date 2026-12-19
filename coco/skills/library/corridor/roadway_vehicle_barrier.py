def apply_skill(api):
    road = api.get_road_geometry()
    tl = api.get_traffic_light()
    p = api.current_params()
    if tl.crosswalk_detected:
        return False
    if road.veh_lane_ahead_m > 5.2:
        return False
    v_cap = clip(0.38 + 0.08 * road.veh_lane_ahead_m, 0.38, 0.68)
    api.set_field_params(
        v_max=min(p.v_max, v_cap),
        social_radius=max(p.social_radius, 1.55),
        mode_tag="ROADWAY_VEHICLE_BARRIER",
        reason="Cautious speed near observed motor-vehicle roadway ahead",
    )
    return True
