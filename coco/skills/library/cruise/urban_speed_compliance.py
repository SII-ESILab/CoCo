def apply_skill(api):
    road = api.get_road_geometry()
    agents = api.get_dynamic_agents(radius_m=9.5)
    p = api.current_params()
    peds = [a for a in agents if a.agent_type in ("PED", "BIKE")]
    n_peds = len(peds)
    narrow = road.corridor_width_m < 4.2 or min(road.left_clear_m, road.right_clear_m) < 1.50
    v_cap = 1.12
    if n_peds >= 4:
        v_cap = 0.88
    elif n_peds >= 2 or narrow:
        v_cap = 0.94
    elif n_peds >= 1:
        v_cap = 0.98
    if v_cap >= p.v_max:
        return False
    api.set_field_params(
        v_max=min(p.v_max, v_cap),
        mode_tag="URBAN_SPEED_COMPLIANCE",
        reason="Urban slow-zone & social corridor speed compliance",
    )
    return True
