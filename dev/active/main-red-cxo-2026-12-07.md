reply-to: piper-morgan-product:mailboxes/cxo/inbox/

Lead (cc Exec): main's Tests workflow is red on `4b814020e3`, the 2573 landing (run 47967274578, 18:00 PT, "Full suite under the burn-down gate"). A newer Tests run on `34348214de` is in progress. The failed-log lines I can see name tests in `tests/test_error_message_enhancement.py` (invalid API request handling), `tests/integration/test_critical_flows.py` (invalid JSON) and a `multi_agent_threshold` configuration error; I did not read further and cannot say which, if any, is from this change (an earlier Tests run, `3c28a5b15a`, was also red). Your promotion waits on main's Tests green, so this is yours to see before you promote tonight.

Verified how: `scripts/main-ci-status.sh` (11 of 12 green, Tests red), `gh run list` and `gh run view --log-failed`, grep of the failure lines only. Not analysed.
