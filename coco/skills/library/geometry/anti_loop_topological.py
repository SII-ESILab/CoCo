def apply_skill(api):
    road = api.get_road_geometry()
    p = api.current_params()
    if road.scene_is_indoor or (not road.online_astar_active):
        return False
    if (not road.online_loop_detected) and road.online_detour_ratio <= 2.2:
        return False
    api.set_field_params(
        v_max=min(p.v_max, 0.88),
        taboo_weight=max(p.taboo_weight, 2.60),
        commit_s=max(p.commit_s, 2.20),
        exploration_temp=0.0,
        mode_tag="ANTI_LOOP_TOPOLOGICAL",
        reason="Break spatial revisit detour cycle using topological trail repulsion",
    )
    return True
