status: idea
type: bugfix
impact: an input-current-limit request that is not a multiple of icl_step_ua is silently truncated, which presents as a hardware that ignored the request
evidence: records/power/232 §3 ; records/power/238 §1 (vendor smblib_set_charge_param rejects out of range instead of clamping)
blocked: none
next: post as a 1-patch series; trivial review

## Why

`smb_set_usb_in_curr_max()` computes `val_raw = val / icl_step_ua` and writes
it. A request of 500,001 uA becomes 500,000 uA with no diagnostic. With 0001
the read-back now shows the difference, so the truncation must be reported
(or rejected) rather than left to look like a hardware fault.

## Shape

- reject with `-EINVAL` when `val % icl_step_ua`, or
- round down and `dev_warn()` the programmed value
