# Project rules

## Commands
- Whenever you add or change an important command (running the app, loading data, migrations, tests, linting, builds, setup steps), update both:
  - the `justfile` in the relevant directory (e.g. `src/backend/justfile`), as a recipe with a one-line doc comment, and
  - `README.md`, in the commands section for that part of the project.
- Keep the two in sync: README examples should use the `just` recipe, not the raw underlying command.
- If a recipe is renamed or removed, remove or update it in the README too.
