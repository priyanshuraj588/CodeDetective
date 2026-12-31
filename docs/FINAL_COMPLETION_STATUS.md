# Completion checkpoint

Candidate v1.0.0-rc.1 on branch feat/v1.0.0-project-completion. Published baseline e0d8aa1. The previous checkpoint 171add8 passed 93 tests at 91.06% on rerun.

- e62c15b added approved pricing interventions and bounded Git bisection. Live Docker comparison, fractional input, four bisection probes, timeout and journal recovery passed.
- 27c27fb added verified MiniLM and FAISS, public defect evaluation, snapshot integrity checks, policy 3, retrieval controls and progress recovery.
- 2ea3159 exercises indexed prompt injection and rejection of unsupported execution claims. The optional installer passed with cached artifacts in a fresh environment.
- 122 backend tests passed at 95.31% coverage. Two Chrome and two live semantic checks passed. Ruff, Bandit medium/high, pip consistency and Python advisory checks passed. Live Qwen completed in 14.18 seconds.
- Preview on http://127.0.0.1:8010 uses data/completion-demo. Port 8000 was left running. Start with `./scripts/preview.sh`. The reviewed session used CD_SANDBOX_ENABLED=true with separate codes. No imported code ran.
- For local evaluation only. Next verify cold-cache setup and hard resource controls, seek separate approval for disruptive tests and expand the two ambiguous benchmark misses. See [review](reviews/completion.md), [benchmark](benchmarks.md) and [notes](releases/completion.md). Merge, tagging and formal release require separate approval.
