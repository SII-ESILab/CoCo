def apply_skill(api):
    road = api.get_road_geometry()
    p = api.current_params()
    if road.scene_is_indoor or (not road.online_intersection_mode):
        return False
    if p.full_stop_hold or p.stop_line_active or p.yield_wait:
        return False
    sharp = abs(road.online_subgoal_left_rad) >= 0.36
    api.set_field_params(
        v_max=min(p.v_max, 0.94 if not sharp else 0.76),
        k_lane=max(p.k_lane, 1.95),
        corridor_slack_m=0.38,
        lookahead_scale=0.76,
        exploration_temp=0.0,
        mode_tag="CROSSWALK_INTERSECTION_TOPOLOGY",
        reason="Track outer/sidewalk-biased zebra crosswalk & orthogonal intersection topology",
    )
    return True
