# Security and privacy

Use a trusted single-user host. Anyone with local access can read the unauthenticated API. Do not expose the port to a network. Use exact, trusted project roots and trusted Git metadata. Avoid folders concurrently modified by other users. Git imports read committed blobs, skip symlink modes and never check out public repositories. Plain folders exclude symlinks, hard links, common sensitive names, virtual environments and binary content. These filters cannot reliably detect all secrets.

Indexing caps eligible files, individual bytes and total source bytes. These caps do not bound the full Git clone, decompression or AST complexity. Inspect repository size and provenance before import. Git history can contain deleted secrets. Public imports and issue links contact GitHub. Local AI receives selected snippets and report text. Treat model text, diffs and repository contents as untrusted.

The ignored data directory contains plaintext source, reports, caches and managed clones. Deletion is logical, not secure erasure. Embedding caches can outlive an index. Remove secrets before exporting. The service never requests shell commands from the model. No test runner is exposed.

Report vulnerabilities privately to the maintainer with a minimal synthetic example. Do not post private repositories or sensitive logs.

## Reporting and scope

The 0.1.x pre-release is the current review target. Use GitHub's private vulnerability reporting option if the repository offers it. Otherwise request a private contact channel without revealing the vulnerability in a public issue. Include the affected revision, expected behavior, observed impact and a minimal redacted example.

Use the default ignored data directory. If you override CD_DATA, place it outside the checkout or explicitly ignore the new path. Git history, generated exports and logs deserve the same protection as source files. Review any suggested patch manually. An accepted citation or syntactically valid diff is insufficient evidence of a fix.
