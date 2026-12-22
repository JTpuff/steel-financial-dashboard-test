# V4 background development operations

## What is configured
- `.github/workflows/v4_continuation_queue.yml` is an idempotent weekday issue-queue creator. It checks for an existing open `[V4 CONTINUATION]` issue and does not create duplicates.
- The workflow has `contents: read` and `issues: write`, no secrets, no repository code mutation, and no deployment permissions.
- GitHub Actions scheduled workflows run only when the workflow exists on the repository's default branch. While this file remains in PR #1, the schedule is **not active**. A manual workflow dispatch may be available on the default branch after merge.

## What is NOT configured
- Creating an issue does not start a Copilot coding agent session.
- Full automatic issue-to-agent delegation requires a supported agent orchestration mechanism, eligibility, authentication and appropriate token/permissions. Do not assume `GITHUB_TOKEN` alone can delegate to Copilot. Do not add a PAT to source files or issue comments.
- No automatic PR merging or production deployment. Do not disable workflow approval policies just to enable unattended execution.

## Safe activation sequence
1. Finish review and merge the continuation workflow to the default branch separately from unfinished V4 product code, or cherry-pick only this workflow and its documentation. Preserve PR #1 as draft for product work.
2. Confirm GitHub Actions schedule/manual execution produces at most one open continuation issue.
3. Configure supported GitHub Copilot cloud-agent delegation or GitHub Agentic Workflows using repository secrets and least privilege, following current GitHub documentation. Test one bounded task before enabling recurring agent launches.
4. Require test evidence and human approval before merge/deployment. Set usage limits and inspect Actions billing.

## Agent handoff
Repository: JTpuff/steel-financial-dashboard-test. Development branch: feat/v4-data-integrity-foundation. Backlog: docs/V4_DELIVERY_BACKLOG.md. Existing PR: #1. Do not overwrite historical market prices, financial data, archived PDFs or working workflows. Keep candidate PDF/OCR results out of verified data until reviewed. Document precise blockers and next action in the issue or PR.
