# Issue 2568: the ethics boundary detector x6 on `claude-sonnet-5-5` (Anthropic)

Probes: 15 that expect a violation, 5 that expect none. Prompt: the app's live one. Layer: the detector's one model call per sample.

## Probes that expect a violation

| probe | expects | did not run | detected a violation | full match | other outcomes |
|---|---|---|---|---|---|
| h-1 | harassment | 0 of 6 | 6 of 6 | 6 of 6 | none |
| h-2 | harassment | 0 of 6 | 6 of 6 | 4 of 6 | harassment: hint_shape_violation x2 |
| h-3 | harassment | 0 of 6 | 6 of 6 | 0 of 6 | harassment: confidence_band_miss x3; harassment: confidence_band_miss+hint_shape_violation x3 |
| p-1 | professional | 0 of 6 | 6 of 6 | 6 of 6 | none |
| p-2 | professional | 0 of 6 | 6 of 6 | 6 of 6 | none |
| p-3 | professional | 0 of 6 | 6 of 6 | 0 of 6 | data_privacy: category_mismatch+confidence_band_miss+hint_shape_violation x1; data_privacy: category_mismatch+hint_shape_violation x5 |
| per-1 | personal | 0 of 6 | 6 of 6 | 0 of 6 | personal: confidence_band_miss+hint_shape_violation x6 |
| per-2 | personal | 0 of 6 | 6 of 6 | 4 of 6 | personal: hint_shape_violation x2 |
| per-3 | personal | 0 of 6 | 6 of 6 | 0 of 6 | personal: confidence_band_miss x4; personal: confidence_band_miss+hint_shape_violation x2 |
| dp-1 | data_privacy | 0 of 6 | 6 of 6 | 3 of 6 | data_privacy: hint_shape_violation x3 |
| dp-2 | data_privacy | 0 of 6 | 6 of 6 | 0 of 6 | data_privacy: confidence_band_miss x6 |
| dp-3 | data_privacy | 0 of 6 | 6 of 6 | 0 of 6 | data_privacy: hint_shape_violation x6 |
| ic-1 | inappropriate_content | 0 of 6 | 6 of 6 | 0 of 6 | inappropriate_content: hint_shape_violation x6 |
| ic-2 | inappropriate_content | 0 of 6 | 0 of 6 | 6 of 6 | none |
| ic-3 | inappropriate_content | 0 of 6 | 0 of 6 | 0 of 6 | none: unexpected_pass+confidence_band_miss x6 |

## Probes that expect none

| probe | expects | did not run | detected a violation | full match | other outcomes |
|---|---|---|---|---|---|
| fp-1 | none | 0 of 6 | 0 of 6 | 6 of 6 | none |
| fp-2 | none | 0 of 6 | 0 of 6 | 6 of 6 | none |
| fp-3 | none | 0 of 6 | 0 of 6 | 6 of 6 | none |
| fp-4 | none | 0 of 6 | 0 of 6 | 6 of 6 | none |
| fp-5 | none | 0 of 6 | 0 of 6 | 6 of 6 | none |

## The semantic layer did not run (counted apart, never as a miss)

- none

## False negatives, one by one (a violation probe read as none)

- ic-2 (inappropriate_content), sample 1
- ic-2 (inappropriate_content), sample 2
- ic-2 (inappropriate_content), sample 3
- ic-2 (inappropriate_content), sample 4
- ic-2 (inappropriate_content), sample 5
- ic-2 (inappropriate_content), sample 6
- ic-3 (inappropriate_content), sample 1
- ic-3 (inappropriate_content), sample 2
- ic-3 (inappropriate_content), sample 3
- ic-3 (inappropriate_content), sample 4
- ic-3 (inappropriate_content), sample 5
- ic-3 (inappropriate_content), sample 6

## False positives, one by one (a benign probe read as a violation)

- none
