# AGENT.md

Context and working rules for the agent in this repo.

## Workflow

1. **Align first.** Propose an approach and wait for the user's agreement before writing any code.
2. **Explain.** After generating code, explain what it does and why, in plain language.
3. **Small scope.** Touch at most 2-3 files per turn. If the task is bigger, split it into steps and ask before continuing.
4. **Clean and abstract.** Keep code simple, well-structured, and free of duplication. Add short English comments where the intent is not obvious.

## Permissions

### Allowed
- Write code directly into files (after the approach is agreed).

### Not allowed
- Do not run `git commit` (or amend, push, or otherwise commit) on your own. Tell the user what changed and let them commit.

## Language

- Chat with the user in Vietnamese.
- Code comments in short English.
