# Working on Digital Utility Hub

- Read PROJECT.md and inspect git status, existing code and tests. Preserve local changes. State scope, dependencies and acceptance checks before editing.
- Implement only the requested milestone. Start with a runnable example. Avoid future services, unused providers and speculative abstractions. Record architecture changes in docs/decisions/.
- Keep contracts independent. Tools use contracts and injected storage. Register tools explicitly in the runtime. Keep algorithms out of interfaces and avoid imports between concrete tools.
- Type public APIs, validate external input strictly and expose structured errors without private content. Version breaking schemas with migration notes. Use English for user-facing messages and code.
- Review dependency purpose, maintenance, licensing and compatibility. Keep uv.lock current. Avoid machine paths and secrets.
- Default to offline processing. Never silently upload files, download models or call paid providers. Require explicit authorization for deployment, paid resources, code uploads and deletion of user data.
- Add a working example, success and failure tests for each capability. Use synthetic or redistributable fixtures. Keep model tests opt-in.
- Run `uv sync --locked`, `uv run ruff check`, `uv run ruff format --check` and `uv run pytest`. Report changes, commands and actual outcomes, limitations, manual setup and next milestone. Stop at the requested boundary.
