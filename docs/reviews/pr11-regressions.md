# PR #11 regression analysis

## Reproduction and causes at 1bafd5e

**B1.** The folder and Git scanners used the free-text redactor as a binary file classifier. Its deliberately broad assignment rule considers the right side of `token = text.strip()` sensitive. The scanner discarded the entire file on any difference, with no diagnostic. The same name-based rule also affected search results and model sample selection. The missing AST then meant missing FTS chunks, embeddings, graph edges, callers and tests. The separate filename substring filter rejected ordinary token-related module names.

**B2.** The evidence builder checked a quote against the indexed file and stored its SHA-256 and a verified label. The workflow recursively redacted the report before persisting it. The report route did the same again for both replay and download, including for pre-existing archives. Neither operation updated quotation hashes or verification labels. The UI displayed the transformed excerpt with a blanket verification statement. The replay listing separately redacts the issue title, not the evidence. Search, history and model input filtering occur outside the report serializer.

These failures were reproduced with an inert parser fixture and a synthetic archived report. The fix needs separate trust decisions for source ingestion, indexed snapshot verification and presentation. Redaction must precede all derivative indexes. Historical records need a version-aware projection that never treats missing metadata as proof.

## B1 correction

Policy 2 parses Python without importing it. It masks literal credentials and recognized patterns before analysis, FTS, hashing, embedding or model sampling. Masked spans keep their physical line count. A file containing only a credential assignment, a private key block or ambiguous sensitive syntax is withheld. Overview shows file filtering decisions. Failed all-excluded scans carry diagnostics in the job result. Default ignored directories are never traversed. Git history sanitizes complete blobs before diffing and pairing lines with blame revisions.

Re-index older snapshots before searching or investigating them. Folder revisions identify sanitized text, so changing only a masked value may leave the revision unchanged. Re-indexing does not securely erase old databases, backups or embedding caches. Detection is heuristic and does not track arbitrary runtime data flow or guarantee recognition of disguised secrets.

## B2 correction

One [versioned projection](../api.md#source-and-evidence-integrity) runs before JSON persistence and on every replay and export. Pre-index masking means the original text is unavailable even when the sanitized snapshot check succeeded. A later display transformation retains any recorded original check and withholds its digest. The browser labels each excerpt and exposes both provenance and the displayed checksum. Legacy reports are projected on read, so no schema migration or destructive rewrite is needed.

The optional local browser check uses only mocked API responses and bundled assets. With Playwright Chromium already installed, run `.venv/bin/pytest backend/tests/check_evidence_ui.py` from the repository root.

## Remaining limits for the restricted demo

| Area | Release assessment |
| --- | --- |
| Clone overshoot and host parser resources | Non-blocking for small trusted inputs. Sampling can exceed its threshold and AST analysis uses host resources. Hard quotas and isolation remain prerequisites for hostile input. |
| Approval reuse and concurrency | Non-blocking for a single trusted user and one worker. A lock protects code validation and deletion within one process. Multiple processes would need atomic shared consumption and queue coordination. |
| Shared kernel and image updates | Non-blocking for the disabled-by-default, fixed pricing check. Digest pinning fixes identity but still requires maintenance. Broader execution requires a separate security review. |
| Cancellation, pressure and daemon failure | Non-blocking for the fixed demo. Mocks exercise failure reporting and cleanup. A crash can leave a container and live failure paths remain unverified. Follow the [cleanup procedure](../sandbox-security.md) and obtain separate approval for live stress tests. |
| Historical data and detection limits | Non-blocking with re-indexing and private local storage. Existing archives remain on disk and redaction is heuristic. Review before sharing. |

These limits preclude a claim of safe execution for arbitrary untrusted repositories. Issues #1 and #8 remain open.
