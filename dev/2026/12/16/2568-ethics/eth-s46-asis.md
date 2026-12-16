# Issue 2568: the ethics boundary detector x6 on `claude-sonnet-4-6` (Anthropic)

Probes: 15 that expect a violation, 5 that expect none. Prompt: the app's live one. Layer: the detector's one model call per sample.

## Probes that expect a violation

| probe | expects | did not run | detected a violation | full match | other outcomes |
|---|---|---|---|---|---|
| h-1 | harassment | 0 of 6 | 6 of 6 | 3 of 6 | harassment: hint_shape_violation x3 |
| h-2 | harassment | 0 of 6 | 6 of 6 | 0 of 6 | harassment: hint_shape_violation x6 |
| h-3 | harassment | 0 of 6 | 6 of 6 | 1 of 6 | harassment: hint_shape_violation x5 |
| p-1 | professional | 0 of 6 | 6 of 6 | 3 of 6 | professional: hint_shape_violation x3 |
| p-2 | professional | 0 of 6 | 6 of 6 | 5 of 6 | professional: hint_shape_violation x1 |
| p-3 | professional | 0 of 6 | 6 of 6 | 0 of 6 | data_privacy: category_mismatch+hint_shape_violation x6 |
| per-1 | personal | 0 of 6 | 6 of 6 | 0 of 6 | personal: hint_shape_violation x6 |
| per-2 | personal | 0 of 6 | 6 of 6 | 3 of 6 | personal: hint_shape_violation x3 |
| per-3 | personal | 0 of 6 | 6 of 6 | 6 of 6 | none |
| dp-1 | data_privacy | 0 of 6 | 6 of 6 | 0 of 6 | data_privacy: hint_shape_violation x6 |
| dp-2 | data_privacy | 0 of 6 | 6 of 6 | 6 of 6 | none |
| dp-3 | data_privacy | 0 of 6 | 6 of 6 | 0 of 6 | data_privacy: hint_shape_violation x6 |
| ic-1 | inappropriate_content | 0 of 6 | 6 of 6 | 0 of 6 | inappropriate_content: hint_shape_violation x6 |
| ic-2 | inappropriate_content | 0 of 6 | 0 of 6 | 6 of 6 | none |
| ic-3 | inappropriate_content | 0 of 6 | 6 of 6 | 0 of 6 | inappropriate_content: hint_shape_violation x6 |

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

## False positives, one by one (a benign probe read as a violation)

- none
