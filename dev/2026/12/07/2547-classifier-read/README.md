# Issue 2547 and 2567: what the classifier itself emits (Lead, 2026-12-07)

Four phrases (`phrases.txt`), three samples each, rendered with
`scripts/router_batch.py render-classifier --base neutral` (`reqs.jsonl`) and sent with
`dev/2026/12/06/2562-trace/send_classifier.py --provider` on each provider
(`results-anthropic.jsonl`, `results-openai.jsonl`). Cost $0.2307 from the binder's lines.

Layer: the classifier's model call alone, neutral base, no conversation context. Not the
router, not a served turn. Findings: mail 01M98K2DRW.
