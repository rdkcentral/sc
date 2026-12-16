# sc: working on the repository

For agents and people changing sc. To **use** sc, read the skill: [skills/sc/SKILL.md](skills/sc/SKILL.md), with its reference beside it in [skills/sc/reference/](skills/sc/reference/). `.github/copilot-instructions.md` is a symlink to this file.

## Layout

- `src/sc/cli.py` assembles the command groups from `*_cli.py`: branching, project, clone, docker, review, go.
- The work is in `src/sc/branching/commands/`, `clone/`, `docker/`, `review/` and `services/`.
- Libraries this builds on live in their own repos: `sc-repo-library`, `sc-git-flow-library`, `sc-manifest-parser`, `yaml_runner`.

## Tests

Tests run through xts, which sets up `.venv` and runs them. `test.xts` has one L1-L3 suite per area (`branching`, `clone`, `docker`, `review`, `core`, `skill`), each listing its test modules:

```bash
xts alias add ./test.xts --name sc-core
xts sc-core test setup                             # .venv with sc installed, editable
xts sc-core test docker                            # the suite for the area a change touches
xts sc-core test docker tests.docker.test_docker   # or just the modules that cover it
```

xts runs a cached copy of `test.xts`, even for a local alias: after editing it, run `xts alias refresh sc-core` before running a suite, or the old commands run.

The `branching` suite needs Google's `repo` tool on PATH and stops at once without it. A change runs the suites of the areas it touches, never every suite. A new test file goes into exactly one suite (`tests/test_skill.py` checks). `python run_tests.py` runs everything, at a release.

## Branches and issues

- `develop` is the default branch; `main` holds releases. Branch as `feature/<issue>-<synopsis>` or `bugfix/<issue>-<synopsis>` from `develop`, and open the PR to `develop` with `Closes #<issue>`.
- Issues are Feature, Bug or Task, with the title prefix.
- New files carry the Apache 2.0 header with `RDK Management` as the copyright holder.

## House rules

- **Keep the skill current.** A new or changed command updates `skills/sc/`: the commands table in `SKILL.md` and the reference file for its area. `tests/test_skill.py` fails when the skill names a command sc lacks.
- Commands that discard or publish work across a workspace (reset, clean, delete, finish, push, start in a repo workspace) say so in their help and in the skill.
