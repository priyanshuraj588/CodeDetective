# Working in CodeDetective

- Keep API handlers thin. Put business logic in the service or analysis layer and preserve offline operation.
- Run `scripts/test.sh` from the root. Scope pytest discovery to `backend/tests`. Treat example source as inert fixture data.
- Never execute imported repositories, write to user checkouts, expose private data or invoke model-generated commands. Require approval before system changes.
- Keep credentials, indexes, reports and model assets out of Git. Inspect the staged diff before committing.
- Follow [CONTRIBUTING.md](CONTRIBUTING.md) for conventional commits and feature branches. Commit tested milestones when authorized.
- Never force-push or rewrite published history without explicit approval. Obtain approval before publishing changes, tags, releases or issues.
