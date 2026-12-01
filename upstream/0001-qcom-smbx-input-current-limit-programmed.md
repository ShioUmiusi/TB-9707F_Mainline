status: idea
type: feature
impact: the SMB5 input-current limit currently reports only AICL's settled value, so 'wrote X' and 'read back Y' cannot be told apart; exposing the programmed register is a prerequisite for any in-kernel or userspace policy on this limit
evidence: records/power/236 §4 (live: icl_ua=3 A programmed, current_max=1.05 A) ; records/power/238 §1 ; drivers/power/supply/qcom_smbx.c smb_get_usb_in_curr_max() reads icl_status only
blocked: none -- register read is a plain regmap_read of USBIN_CURRENT_LIMIT_CFG (0x370)
next: post as a 1-patch series: add POWER_SUPPLY_PROP_INPUT_CURRENT_LIMIT (get/set) and mark writable

## Why

`POWER_SUPPLY_PROP_CURRENT_MAX` on this driver is `AICL_STATUS x icl_step_ua`:
the value the input-current regulation loop settled on. When the adapter is
weaker than the request the two differ (live measurement: 3 A programmed,
1.05 A reported), and every consumer of the property then believes the limit
is 1.05 A while the register still allows 3 A. tcpm and the charger class
already use `INPUT_CURRENT_LIMIT` for 'what was asked for' and `CURRENT_MAX`
for 'what the source can give', so the split is the conventional one.

## Shape

- get/set via the existing `smb_set_usb_in_curr_max()` path
- get reads `USBIN_CURRENT_LIMIT_CFG` and multiplies by `icl_step_ua`
- `smb_property_is_writable()` returns 1 for it
- no new framework, no module parameter
