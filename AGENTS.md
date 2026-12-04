# Agent Guidance

Agents working on this project **must**:

- Look for **work instructions and rules** in the directory:  
  `./.agents/rules`

- Look for available **agent skills** in the directory:  
  `./.agents/skills`

- Look for the **project memory bank** in:  
  `./memory-bank`  
  _(if the directory exists)_

## Available Skills

The following skills are available in `.agents/skills/`:

| Skill | Description |
|-------|-------------|
| `project-overview` | Comprehensive project overview: architecture, tech stack, data flow, debt priorities |
| `api-endpoints` | Complete API reference: all 9 endpoints, request/response examples, curl commands, known bugs |
| `testing-patterns` | Testing standards: fixture patterns, error tests, parametrized tests, coverage thresholds, CI/CD workflow |
| `security-hardening` | Security vulnerabilities: CORS fix, input validation, Docker hardening, env vars, security headers |

Before taking action (analyzing code, modifying files, or generating outputs), always review the latest files in these locations to ensure compliance with project conventions, context, and operational constraints.
