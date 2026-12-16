---
name: sc
description: Use the sc command (rdkcentral/sc) to clone and sync git and repo workspaces, run git flow branching across every project in a manifest, tag, build, update tickets with sc review, and run commands or a repo's tests inside RDK docker images. Use before cloning an RDK workspace, starting or finishing a feature, release or hotfix, or running anything in an sc docker image.
---

# sc

`sc` drives a workspace: a single git repository, or a Google `repo` workspace of many projects from a manifest. Branching, tagging and syncing act on every project in the workspace at once. Run commands from inside the workspace.

## Rules

- **Ask before anything that discards or publishes work:** in a `repo` workspace any `start` (it pushes a new manifest branch), `sc reset` (`git reset --hard` in every project), `sc clean` (`git clean -fdx` in every project), `sc branch rm_merged` without `-d`, `sc tag rm -r`, `sc feature delete -r` (and the same for release and hotfix), any `finish`, any `push`, and `sc tag push`.
- **Sign-ins are a person's.** `sc docker login`, `sc add-project-list`, `sc add-git-instance` and `sc add-ticketing-instance` prompt for tokens: ask the person to run them; never type a token for them.
- **Dry-run first where sc offers it:** `sc branch rm_merged -d`, `sc tag check <tag>` before `sc tag create`.
- **Read before acting:** `sc status`, `sc show branch` and `sc feature list` tell you which branch each project is on.
- A missing feature or a wrong result is an issue on [rdkcentral/sc](https://github.com/rdkcentral/sc/issues), not a script around sc.

## Install and upgrade

```bash
uv tool install git+https://github.com/rdkcentral/sc.git@main
uv tool upgrade sc
sc version
```

Needs Python 3.10+, git, git-lfs, Google's `repo` tool, and access to the docker engine (on Linux, membership of the `docker` group).

## Commands by area

| Area | Commands | Reference |
| --- | --- | --- |
| Get a workspace | `sc clone [PROJECT] [DIR]`, `sc add-project-list`, `sc init` | [workspace](reference/workspace.md) |
| Keep it current | `sc status`, `sc sync`, `sc reset`, `sc clean`, `sc go PROJECT` | [workspace](reference/workspace.md) |
| Branch with git flow | `sc feature start NAME`, `sc feature finish`, `sc develop pull`, `sc release start VERSION`, `sc hotfix start VERSION BASE`, `sc support start VERSION BASE` | [branching](reference/branching.md) |
| Groups, tags, history | `sc group cmd GROUP …`, `sc tag create TAG`, `sc show log`, `sc show merged_release -p PREV` | [workspace](reference/workspace.md) |
| Build | `sc build [-c config.yaml] [ARGUMENTS]` | [workspace](reference/workspace.md) |
| Tickets | `sc review`, `sc review -u` | [workspace](reference/workspace.md) |
| Docker images | `sc docker list`, `sc docker run [-l] [-t TAG] [-v SRC:DST] IMAGE COMMAND…`, `sc docker login`, `sc docker logout URL` | [docker](reference/docker.md) |
| A repo's tests in an image | `sc docker run IMAGE -- 'xts <alias> test <suite>'` with the image's own Python | [tests-in-an-image](reference/tests-in-an-image.md) |

`--help` on any command gives every flag.

## Configuration

Your settings are in `~/.sc_config/config.yaml`, which links to one file per tool (clone project lists, docker registries, review instances). An administrator's `/etc/sc/config.yaml` takes precedence for the sections it sets, such as the docker registry whitelist and CPU limit.

## Reference

| File | Covers |
| --- | --- |
| [workspace.md](reference/workspace.md) | clone, project lists, sync, status, reset, clean, go, groups, tags, show, build, review |
| [branching.md](reference/branching.md) | git flow across a workspace: init, feature, develop, release, hotfix, support, master, branch |
| [docker.md](reference/docker.md) | registries and login, list, run, mounts, X11, admin settings |
| [tests-in-an-image.md](reference/tests-in-an-image.md) | run a repo's xts suites inside an RDK image to check it in that environment |
