status: idea
type: feature
impact: the tree's charger driver is upstream qcom_smb2 (Linaro, pmi8998/pm660/pm8150b) plus a local SMB5 addition; submitting SMB5 support as a patch series to that driver turns this whole workstream from a device hack into reviewable upstream work
evidence: drivers/power/supply/qcom_smbx.c header (Copyright Linaro, GPL-2.0-only) ; compatible strings qcom,pmi8998-charger / qcom,pm660-charger / qcom,pm8150b-charger ; Kconfig:1176 'Qualcomm SMB2 and SMB5 charger driver' ; record 232 (SMB5 params: icl_step 50 mA, icl_max 5 A, SMB5_AICL_ICL_STATUS)
blocked: SMB5 support currently exists only as a local delta; no binding document, and the private thermal loop must be rewritten as a cooling device before submission
next: split the local delta into a reviewable series: (a) SMB5 init sequence + params, (b) DT binding doc, (c) the three patches in 0001-0003

## Why this framing matters

The driver is not homegrown: it is the upstream SMB2 driver from Linaro with SMB5
support added locally. So the review question is not 'should this driver exist'
but 'is this SMB5 delta correct' -- a much smaller and answerable question.

## What a maintainer will look at first

1. every register in the SMB5 init sequence explained (no vendor tables copied
   without justification),
2. a binding document for the pm8150b/SMB5 node,
3. whether the AICL / ICL override concept introduced for SMB5 belongs in this
   driver or in a shared helper,
4. no module parameter carrying policy (`icl_ua=`, `write_enable=`), no private
   debugfs forcing knobs.

## Relationship to the other candidates

0001-0003 are patches *on top of* this series; each is independently reviewable,
and 0002 depends on 0001. None of them depends on a CP driver existing.
