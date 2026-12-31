# CodeDetective · development pre-release notes

Target version 1.0.0 remains under review. This branch builds on v0.2.0. It has no published release or tag.

- Follow a symptom from the source explorer to callers, test candidates and matching Git revisions.
- Inspect predicted alternatives and an authored pricing correction, compare saved investigations and export Markdown or JSON.
- Run offline with SQLite and NetworkX. Local Qwen assistance is optional. Vector search requires additional local assets.
- Filter untrusted source in bounded workers and recover tracked demo containers under a Linux file lock.

[Back up and migrate](../setup.md#upgrade-and-troubleshooting), then launch with `./scripts/run.sh`. Follow the [demo](../../README.md#investigate-the-included-example). Keep the optional sandbox off unless reviewing a specifically approved demo run.

The comparison runner has mock verification only. Arbitrary patch execution and automated bisection are unavailable. Live vector evaluation and production isolation remain open. See the [review and tests](../reviews/completion.md) and [benchmarks](../benchmarks.md).
