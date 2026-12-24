# Agent Guidance

Agents working on this project **must**:

- Look for **work instructions and rules** in the directory:  
  `./.agents/rules`

- Look for available **agent skills** in the directory:  
  `./.agents/skills`

- Look for available **project skills** in the directory:  
  `./.skills`

- Look for the **project memory bank** in:  
  `./memory-bank`  
  _(if the directory exists)_

## Verification marks

When documenting or reporting API/product verification anywhere in this project, use these marks consistently for factual claims:

| Mark | Meaning |
|------|---------|
| ✅ | Confirmed in a real API response or `openapi.json`. |
| ❌ | Checked and incorrect: the request/specification says one thing and the API says another. |
| ❓ | Not confirmed yet. |

Do not present an unverified behavior as fact. Keep source text that is required to remain verbatim (for example, an original PM brief) unchanged; put verification marks next to its assessment instead. The detailed feature-spec convention is documented in `frontend/specs/README.md`.

## Available Skills

The following skills are available in `.agents/skills/`:

| Skill | Description |
|-------|-------------|
| `project-overview` | Comprehensive project overview: architecture, tech stack, data flow, debt priorities |
| `api-endpoints` | Complete API reference: all 9 endpoints, request/response examples, curl commands, known bugs |
| `testing-patterns` | Testing standards: fixture patterns, error tests, parametrized tests, coverage thresholds, CI/CD workflow |
| `security-hardening` | Security vulnerabilities: CORS fix, input validation, Docker hardening, env vars, security headers |
| pre-merge-qa (in .skills/pre-merge-qa/) | Pre-merge gates for this repo: build 0 warnings, lint, tests, backend pytest, preview smoke checks, Lighthouse regression, commit hygiene, API contract |

Before taking action (analyzing code, modifying files, or generating outputs), always review the latest files in these locations to ensure compliance with project conventions, context, and operational constraints.
