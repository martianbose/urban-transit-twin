# W0 Conventions & Tolerances

- **Node IDs:** `^(hub|stn|stop|junc|wp)_[a-z0-9_]+$`
- **Edge IDs:** `^e_(metro|rail|bus|hwy|walk|xfer)_[a-z0-9_]+$`
- **Units:** meters, seconds, `pax_per_hour` (or `veh_per_hour` on `hwy`), `pax_per_m2`.
- **Accessibility rule:** Accessible iff `step_free and elevator_operational and max_grade_pct <= 8.0`.
- **Conservation tolerance:** `<= 1e-6` per bucket and run-level.
