def apply_skill(api):
    road = api.get_road_geometry()
    p = api.current_params()
    if not road.occlusion_edge_ahead or road.occlusion_dist_m > 3.2:
        return False
    keep_tag = p.mode_tag if p.mode_tag in ("LONG_HORIZON_GAP_FORESIGHT", "SIDEWALK_CLUTTER_SLALOM") else "OCCLUSION_CREEP"
    api.set_field_params(
        v_max=min(p.v_max, 0.76),
        social_radius=max(p.social_radius, 1.40),
        mode_tag=keep_tag,
        reason="Blind occlusion edge cautious approach",
    )
    return True
