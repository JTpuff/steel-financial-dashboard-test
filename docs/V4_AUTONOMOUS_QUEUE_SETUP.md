# V4 continuation queue activation

This isolated workflow creates at most one open `[V4 CONTINUATION]` issue on weekdays at 01:17 UTC. It does not run a coding agent. It uses only `issues: write` and `contents: read`, and does not change datasets, production code or deployment.

The scheduled trigger runs only after this workflow is merged to the default branch. Test the manual trigger and inspect issue creation. A separate supported GitHub Copilot cloud-agent delegation setup is needed for unattended code development; do not confuse issue creation with agent execution. Do not paste a personal access token into a file or chat. Retain human review of PR merges and production deployment.

Current development PR #1 stays Draft. Agent instructions and backlog are on `feat/v4-data-integrity-foundation`. Before configuring recurring agent sessions, verify billing/usage limits, permissions, and one real agent run. Follow current GitHub Agentic Workflows documentation for authenticated `assign-to-agent` or `create-agent-session` safe outputs.
