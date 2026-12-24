---
name: pre-merge-qa
description: Pre-merge QA for this dashboard repo: build/lint/tests, backend pytest, preview smoke checks, Lighthouse regression, commit trace. Use before a PR or merge. Not for writing code or tests.
---

# Pre-merge QA

## Objective
Assess a change against repository-specific pre-merge gates and report reproducible evidence.
Separate confirmed results from blocked or user-run checks; do not merge or commit for the user.

## Inputs
- Current branch name and intended base branch.
- Summary of what changed and the changed-file scope.
- Which project/community skills were applied (or none).
- Previous Lighthouse scores and settings: latest entry in `memory-bank/progress.md` (mode: navigation; device: Emulated Desktop; incognito; target: vite preview on 4173).

## Steps

1. **Scope:** Compare the change with its stated purpose and identify relevant checks. Do not stage or commit as part of QA.

2. **Frontend gates** (from `frontend/`):
   - If `node_modules/` is missing, run `npm ci` first.
   - Run `npm run build`; require success and **0 warnings** (baseline recorded in memory-bank/progress.md; 0 since commit `89386bc`).
   - Run `npm run lint`; require 0 errors/warnings.
   - Run `npm run test`; require all tests to pass.

3. **Backend tests:** From the repository root, run `docker compose run --rm backend python -m pytest` (`.agents/rules/testing-standards.md` §9). Record exit status and test counts.

4. **Production preview and user-performed smoke checks:** Do not use the dev server as production-preview evidence. From repository root, set up backend and host mapping:
   ```bash
   docker compose up -d backend
   grep -q " backend" /etc/hosts || echo "127.0.0.1 backend" | sudo tee -a /etc/hosts
   ```
   If `curl -s -o /dev/null -w '%{http_code}' http://localhost:4173` returns 200, reuse that preview: `vite preview` serves the current `dist/`, so `npm run build` is enough. Do not start a second preview and never stop the user's.
   Otherwise, from `frontend/`, run `npm run preview -- --host --port 4173 --strictPort` in its own terminal. Do not kill an existing preview.
   The user performs these checks; list both and mark ❓ until the user reports results:
   - Keyboard: Tab reaches both charts with a visible focus ring; Shift+Tab leaves them.
   - Error/recovery: `docker compose stop backend`, reload → role="alert" message visible and header badge reads "Error" (not "Loading..."); then `docker compose start backend`, reload → data returns.

5. **Lighthouse (user-run):** The user runs Lighthouse against the production preview in navigation mode, incognito, Emulated Desktop, targeting vite preview on 4173. Record scores together with these settings in `memory-bank/progress.md`; compare only runs with the same settings. Mark ❓ until scores are provided; **NO-GO if any category is below its previous score**. Disclose the Codespaces `x-robots-tag: noindex, nofollow` limit and intentional `robots.txt` `Disallow: /`; do not claim indexing is verified.

6. **Commit hygiene:** Run `git log --oneline origin/main..HEAD`. Check every commit uses Conventional Commits and each skill-application commit includes `(skill: <name>)` in its subject. Report violations; do not amend commits.

7. **API contract (conditional):** If changes touch backend routes/models or `frontend/src/lib/financial-types.ts`, compare types with `frontend/specs/` and live `http://localhost:8000/openapi.json`. Mark every field ✅ / ❌ / ❓ using `AGENTS.md`. Otherwise write exactly: `API contract: not touched`.

8. **Evidence/report:** Never claim unverified behavior. Return one table (`check | result | evidence | mark`) and a GO/NO-GO line. Distinguish failures from blocked or user-pending checks.

## Expected output
One evidence table with `check | result | evidence | mark`, covering frontend gates, backend pytest, preview and both user smoke checks, Lighthouse regression, commit hygiene, and API contract; then one GO/NO-GO line.

## Acceptance criteria
- [ ] Branch, base branch, change summary, and applied skills are recorded.
- [ ] Build passes with zero warnings; lint has zero issues; all frontend tests pass.
- [ ] Backend passes `docker compose run --rm backend python -m pytest`.
- [ ] Production preview is used; keyboard and error/recovery smoke checks are reported and remain ❓ until user evidence arrives.
- [ ] User-run Lighthouse results are reported; any category below the previous recorded scores means NO-GO; missing scores remain ❓.
- [ ] Commit range is checked for Conventional Commits and `(skill: <name>)` on skill commits; violations are reported.
- [ ] API contract is either reported not touched or compared field-by-field with specs and live OpenAPI using AGENTS.md marks.
- [ ] Output includes the required evidence table and one GO/NO-GO line; nothing is staged or committed.
