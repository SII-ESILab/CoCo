def apply_skill(api):
    p = api.current_params()
    if p.stop_line_active or p.full_stop_hold or p.yield_wait or p.reverse_escape:
        return False
    scan = api.get_passage_scan()
    if scan is None or not scan.closing or any(c.feasible and c.social_m > 0.50 for c in scan.options):
        return False
    if api.get_ego_state().stuck_duration_s >= 2.5:
        return False
    api.set_field_params(
        v_max=0.0, yield_wait=True, exploration_temp=0.0,
        mode_tag="BOTTLENECK_YIELD", reason="Allow moving traffic to vacate a narrow passage",
    )
    return True
