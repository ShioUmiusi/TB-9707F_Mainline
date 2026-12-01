status: idea
type: feature
impact: the driver's thermal loop can only lower FCC/FV; on a single-phase buck the input side keeps drawing the programmed current, so the standard thermal zone has no way to protect it
evidence: records/power/239 §2 (smb_thermal_set_fcc/fv only) ; records/power/244 (freq_qos/icc/genpd are the mainline AND aggregators) ; vendor TSENS/thermal votes usb_icl via THERMAL_DAEMON_VOTER and SW_THERM_REGULATION_VOTER (alioth smb5-lib.c:3411, :1672)
blocked: needs 0001 first (the cooling device must cap a writable input-current limit), and a DT cooling-levels table
next: post as a 2-patch series: thermal cooling device + DT cooling-levels for the board

## Why

Mainline models a device that must back off on temperature as a
`thermal_cooling_device`: the thermal zone owns the policy and calls
`set_cur_state()`, the driver maps state -> limit. Many chargers do this.
This driver instead runs a private temperature table that writes FAST_CHARGE_
CURRENT_CFG and FLOAT_VOLTAGE_CFG, which cannot bound the input side and is
not visible to the thermal framework.

## Shape

- `devm_thermal_of_cooling_device_register(dev, np, "smb-icl", chip, &ops)`
- `set_cur_state(state)` -> limit from `cooling-levels` in DT
- applied through the same single writer as 0001
- the existing FCC/FV loop either stays as-is or moves to a second cooling device
