# sc: workspaces, groups, tags, build and review

## Clone

`sc clone` with no arguments lists the projects in your project lists. `sc clone PROJECT [DIR]` clones one, set up for the branching commands.

| Flag | Effect |
| --- | --- |
| `-r, --rev REF` | a branch, tag or full SHA |
| `-m, --manifest NAME` | a manifest other than the project's default |
| `-n, --no-tags` | skip tags |
| `-f, --force` | overwrite the directory |
| `-v, --verify` | RDK projects: run the post-sync hooks without prompting |

Project lists are YAML files hosted online and added with `sc add-project-list`, which prompts for a name, the raw URL and, for a private file, a token. The format is in [custom_project_collections.md](https://github.com/rdkcentral/sc/blob/develop/docs/clone/custom_project_collections.md).

## Keep it current

| Command | Does |
| --- | --- |
| `sc status` | working-tree status of every project |
| `sc sync` | pull the current branch everywhere (`-f` force, `-n` no checkout) |
| `sc go PATTERN` | print a project's path; `root` and `manifest` are special names; `-l` lists projects |
| `sc reset` | `repo` workspaces only: in every project, `git clean -fdx` (deletes untracked and ignored files, build output included) then `git reset --hard` to the revision in the local manifest, not a freshly fetched one. Uncommitted work is lost. In a single git repository it does nothing: use `git reset`. Ask first |
| `sc clean` | `git clean -fdx` in every project: ask first |

For `go PROJECT` to change directory, the shell needs `eval "$(sc go-init bash)"` (or `zsh`).

## Groups

Groups come from the manifest. `sc group show [GROUP]` lists them. `checkout GROUP BRANCH`, `fetch`, `pull`, `push`, `tag GROUP TAG [-m MSG] [-p]` and `cmd GROUP COMMAND…` act on every project in a group.

## Tags and history

- `sc tag list`, `sc tag show TAG`, `sc tag check TAG`.
- `sc tag create TAG`, `sc tag push TAG`, `sc tag rm TAG [-r]` act on every project that is not READ_ONLY. Run `check` first; ask before `push` or `rm -r`.
- `sc show log`, `sc show tags`, `sc show tag TAG`, `sc show branch`.
- `sc show merged_release -p PREV [-c CURRENT] [-w]`: the tickets merged between two releases; `-w` prints wiki markup.

## Build

`sc build [ARGUMENTS]` runs the commands in a yaml_runner config, the same command format as an `.xts` file. It reads `config.yaml` at the top of a git repository, or in `.repo/manifests` in a `repo` workspace; `-c PATH` names another file. It stops at the first failure and exits with its code.

## Review

`sc review` adds the commits and pull requests of the current branch to its ticket. `-s` covers only the current git repo; `-u` prints the review URLs only. It needs a git instance (`sc add-git-instance`) and a ticketing instance (`sc add-ticketing-instance`); both prompt for tokens, so the person runs them.
