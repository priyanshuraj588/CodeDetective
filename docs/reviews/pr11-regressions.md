# PR #11 regression analysis

## Reproduction and causes at 1bafd5e

**B1.** The folder and Git scanners used the free-text redactor as a binary file classifier. Its deliberately broad assignment rule considers the right side of `token = text.strip()` sensitive. The scanner discarded the entire file on any difference, with no diagnostic. The same name-based rule also affected search results and model sample selection. The missing AST then meant missing FTS chunks, embeddings, graph edges, callers and tests. The separate filename substring filter rejected ordinary token-related module names.

**B2.** The evidence builder checked a quote against the indexed file and stored its SHA-256 and a verified label. The workflow recursively redacted the report before persisting it. The report route did the same again for both replay and download, including for pre-existing archives. Neither operation updated quotation hashes or verification labels. The UI displayed the transformed excerpt with a blanket verification statement. The replay listing separately redacts the issue title, not the evidence. Search, history and model input filtering occur outside the report serializer.

These failures were reproduced with an inert parser fixture and a synthetic archived report. The fix needs separate trust decisions for source ingestion, indexed snapshot verification and presentation. Redaction must precede all derivative indexes. Historical records need a version-aware projection that never treats missing metadata as proof.

## B1 correction

Policy 2 parses Python without importing it. It masks literal credentials and recognized patterns before analysis, FTS, hashing, embedding or model sampling. Masked spans keep their physical line count. A file containing only a credential assignment, a private key block or ambiguous sensitive syntax is withheld. Overview shows file filtering decisions. Failed all-excluded scans carry diagnostics in the job result. Default ignored directories are never traversed. Git history sanitizes complete blobs before diffing and pairing lines with blame revisions.

Re-index older snapshots before searching or investigating them. Folder revisions identify sanitized text, so changing only a masked value may leave the revision unchanged. Re-indexing does not securely erase old databases, backups or embedding caches. Detection is heuristic and does not track arbitrary runtime data flow or guarantee recognition of disguised secrets.
