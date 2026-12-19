def apply_skill(api):
    p = api.current_params()
    if (p.stop_line_active or p.yield_wait or p.full_stop_hold or p.reverse_escape
            or p.mode_tag in ("FAST_CYCLIST_EVADE", "SOCIAL_REORIENT", "FLANK_SEPARATE")):
        return False
    scan = api.get_passage_scan()
    if scan is None:
        return False
    center = scan.straight
    if center.clearance_m > 0.35 and center.social_m > 0.78 and center.ground_cost < 0.35:
        return False
    # Prefer staying the course if the extra space does not justify a lane change.
    best = None
    best_cost = 1000.0
    for c in scan.options:
        if not c.feasible:
            continue
        cost = (0.85 * c.shift_m ** 2 + 0.82 * c.offset_m ** 2 + 5.0 * c.ground_cost
                + 8.0 * max(0.0, 0.60 - c.clearance_m) ** 2
                + 9.0 * max(0.0, 1.00 - c.social_m) ** 2)
        if not c.ground_seen:
            cost += 2.0 * c.shift_m ** 2
        if scan.previous_m is not None:
            cost += 0.80 * (c.offset_m - scan.previous_m) ** 2
        if cost < best_cost:
            best = c
            best_cost = cost
    if best is not None and not best.ground_seen and best.social_m < 0.5:
        return False
    if best is None or (abs(best.shift_m) < 0.05 and center.social_m > 0.78):
        return False
    api.set_field_params(
        v_max=min(p.v_max, 0.52 if best.social_m < 1.0 else 0.72),
        lateral_bias=best.offset_m, exploration_temp=0.0,
        corridor_slack_m=max(p.corridor_slack_m, abs(best.offset_m) + 0.25),
        mode_tag="PREDICTIVE_PASS", reason="Preserve clearance on a feasible route-relative passage",
    )
    return True
