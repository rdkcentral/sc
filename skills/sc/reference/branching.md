# sc: git flow branching

sc runs git flow across the whole workspace. In a single git repository it acts on that repository. In a `repo` workspace it acts on every unlocked project in the manifest and on the manifest repository in `.repo/manifests`; see [Locked projects](#locked-projects).

## Set up

`sc init` turns on git flow in each project (and the manifest) once per workspace. A command that needs git flow fails until it has run. `sc show repo_flow_config` shows the result.

## Branch types

| Type | Start | Base | Finish merges into |
| --- | --- | --- | --- |
| feature | `sc feature start NAME` | develop | develop |
| release | `sc release start VERSION` | develop | master and develop, tagged |
| hotfix | `sc hotfix start VERSION BASE` | a support branch | its base |
| support | `sc support start VERSION BASE` | a tag | (long-lived) |

Each type has `checkout NAME`, `pull`, `push`, `list` and (except support) `delete` and `finish`. `develop` and `master` have `checkout`, `pull` and `push`.

## What publishes

- **`start` pushes in a `repo` workspace:** it creates the branch in every project and commits and pushes a new branch of the manifest to origin. Ask before starting a branch there.
- `push` pushes every project's branch, then, in a `repo` workspace, writes each project's new revision into the manifest and pushes the manifest.
- `finish` runs `git flow finish` in every project, then in the manifest. A conflict stops it with the project named.
- `delete -r` also deletes the remote branches.
- **`push` publishes your local tags too**, in a single git repository as well as in every project of a workspace (`git push --tags`). Check `git tag` for tags you don't mean to publish before agreeing to a push.

## Locked projects

A project in the manifest can carry a lock:

| Lock | `start` | `push` | `finish` |
| --- | --- | --- | --- |
| none | branches it | pushes its branch and tags | merges it |
| `TAG_ONLY` | leaves it alone | pushes its tags only | tags it for a release or hotfix; no merge |
| `READ_ONLY` | leaves it alone | leaves it alone | leaves it alone |

So "every project" above means every unlocked project; a locked one stays on the revision the manifest pins.

## Day to day

```bash
sc develop pull                   # every project onto an up-to-date develop
sc feature start 123-short-name   # branch everything from develop
sc status                         # what changed, per project
sc feature push                   # publish the branch (ask first)
sc feature finish                 # merge into develop (ask first)
```

`sc develop pull` checks out `develop` in every project and the manifest, so run it before `feature start`, never on a feature branch: `finish` must start from the feature branch. When to bring `develop` in, how branches are named, and how commits and PRs are written are the git flow rules, in the `git-flow` core skill ([ut-core #284](https://github.com/rdkcentral/ut-core/issues/284)); this page is only how sc carries them out.

`pull`, `sync`, `develop pull` and the other pulls take `-f/--force-sync` and `-n/--no-checkout` (leave projects detached). `checkout` takes `-f/--force` and `-v/--verify` (run the post-sync hooks without prompting).

## Branches

- `sc branch show`: which branch each project is on.
- `sc branch rename OLD NEW`: rename locally and on the remote; `-l` local only, `-g` the current git repo only.
- `sc branch rm_merged`: delete merged feature branches. Run with `-d` first for a dry run; `-n` lists unmerged branches instead, `-a` all branches, `-g` one repo, `-y` no prompt.
