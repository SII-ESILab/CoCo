def apply_skill(api):
    tl = api.get_traffic_light()
    road = api.get_road_geometry()
    p = api.current_params()

    if tl.state in ("RED", "YELLOW", "GUARD_CLOSED") and tl.confidence >= 0.48 and 0.0 <= tl.dist_to_stop_line_m < 10.5:
        hold = p.full_stop_hold or (tl.dist_to_stop_line_m < 3.0) or (tl.crosswalk_detected and tl.dist_to_stop_line_m < 3.4)
        api.set_field_params(
            v_max=min(p.v_max, 0.0 if hold else 0.50),
            stop_line_active=True,
            stop_line_dist_m=tl.dist_to_stop_line_m,
            full_stop_hold=hold,
            mode_tag="CROSSWALK_RED_STOP",
            reason="Hold before signalized crosswalk or crossing guard",
        )
        return True

    if tl.state == "STOP_SIGN" and not tl.stop_sign_cleared and 0.0 <= tl.dist_to_stop_line_m < 8.5:
        hold = p.full_stop_hold or tl.dist_to_stop_line_m < 1.28
        api.set_field_params(
            v_max=min(p.v_max, 0.0 if hold else 0.42),
            stop_line_active=True,
            stop_line_dist_m=tl.dist_to_stop_line_m,
            full_stop_hold=hold,
            mode_tag="STOP_SIGN_HOLD",
            reason="Mandatory curb full stop at stop sign / unsignalized crosswalk",
        )
        return True

    if tl.state == "YIELD_TRAFFIC" and tl.dist_to_stop_line_m < 7.5:
        wait = tl.cross_traffic_gap_s < 2.6 and tl.dist_to_stop_line_m < 3.6
        api.set_field_params(
            v_max=min(p.v_max, 0.0 if wait else 0.58),
            stop_line_active=True,
            stop_line_dist_m=tl.dist_to_stop_line_m,
            yield_wait=p.yield_wait or wait,
            mode_tag="UNSIGNALIZED_TRAFFIC_YIELD",
            reason="Yield to incoming cross-traffic vehicles",
        )
        return True

    if tl.crosswalk_detected:
        # Anti-linger: once cleared/green, cross briskly at 1.04 m/s (under crossing speed cap!) whenever path is open
        agents = api.get_dynamic_agents(radius_m=2.2)
        ped_close = any(a.rel_forward > 0.0 and abs(a.rel_left) < 1.15 for a in agents)
        if road.front_clear_m > 2.0 and not ped_close:
            v_cw = min(max(p.v_max, 1.02), 1.06)
            tag = "CROSSWALK_BRISK_CLEAR"
            why = "Cross clear crosswalk briskly to prevent crosswalk-linger"
        else:
            v_cw = min(p.v_max, 0.90)
            tag = "CROSSWALK_CAUTIOUS_PASS"
            why = "Stay aligned and under crosswalk speed cap"
        api.set_field_params(
            v_max=v_cw,
            mode_tag=tag,
            reason=why,
        )
        return True
    return False
