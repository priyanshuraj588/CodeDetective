# How to read a result

FTS5 selects up to 40 matches with BM25 and fourfold symbol-name weight. Exact identifiers and non-module definitions take precedence within this shortlist. Graph retrieval starts from explicit names and the first four lexical matches, then visits neighbors. Optional normalized embeddings use inner product. Each list contributes 1/(60 + one-based rank) per symbol. The engine selects up to eight distinct excerpts with 5,500 total characters. A second pass splits traceback and camel-case terms if fewer than two records survive.

A location earns one point per retrieval channel, one for an overlapping diagnostic and one for an explicit name. A model hypothesis earns two for a validated reference and quote, minus one per cited contradiction. These are sorting rules, never probabilities. A matching quotation verifies text only. Missing evidence yields an inconclusive report. The guard checks identifiers, literal quotes and common unsupported claims. It cannot establish semantic truth.

Reverse graph traversal uses shortest paths and excludes unresolved edges. Definitions and imports can overestimate impact. Aliases, shadowing, dynamic dispatch, runtime imports and generated code can hide edges. Test ranking adds three per distinct dependency distance, one per shared commit and five for coverage. Other tests may matter. History ranks the latest 30 commits by number of matching evidence files. Definitions are compared against the first parent. Missing parents at a shallow boundary can look like additions. A commit touching relevant files does not establish causation.

## Demo verification

The local model cited the assertion for a 200 subtotal and proposed subtracting subtotal times percent divided by 100 in pricing.py. The first attempts fell back to deterministic results. Constraining quotes and checking patch targets separately allowed the final diff to reference the production definition while keeping the test as evidence. The model called 200 a count of items, which the source does not establish. This illustrates why an accepted source citation does not certify a generated explanation.

Only a unique complete top-level function with a matching name and kind in the retrieved records can receive a diff. Test files are excluded. The replacement and resulting file must parse. This does not establish safety, correctness or test success.

Hybrid search also includes up to 20 symbols from files whose recent commit subjects share a query term after a short stop list. A case-sensitive call expression such as `discount_total(200, 10)` contributes a separate list of up to 40 matching non-module names. Each channel uses the same reciprocal rank formula. These matches have no runtime authority. Pure semantic and keyword modes omit the extra lists. Search hit channels and archived evidence preserve attribution.
