# sc: run a repo's tests in an image

Run a repo's xts suites inside an RDK image to check that it works in that environment: the image's Python, libraries and toolchain, not the host's. xts runs the suite; sc runs xts inside the container.

Run from the repo, which must be under your home folder. This runs sc's own `docker` suite in `rdk-kirkstone`; for another repo change the alias name and the suites:

```bash
cd ~/git/sc
sc docker run -l rdk-kirkstone -- "
  set -e
  export UV_PYTHON=\$(command -v python3)
  export PATH=$HOME/.local/bin:\$PATH
  export UV_PYTHON_DOWNLOADS=never
  export UV_PROJECT_ENVIRONMENT=/tmp/venv-kirkstone
  export UV_CACHE_DIR=$HOME/.cache/uv
  xts alias add ./test.xts --name sc-core
  xts sc-core test setup
  xts sc-core test docker"
```

The script is in double quotes, so `$HOME` is filled in by your shell before the container starts (inside, `$HOME` is `/home/user`), and every `\$` is left for the shell inside. The exit code is the last suite's; `set -e` stops at the first step that fails.

| Line | Why |
| --- | --- |
| `UV_PYTHON=\$(command -v python3)` | the image's own Python, found before `PATH` changes, so a `python3` in your `~/.local/bin` can't be picked instead. In `rdk-kirkstone` that is the SDK's 3.10; `/usr/bin/python3` there is 3.8. |
| `PATH=$HOME/.local/bin:\$PATH` | uv and xts installed on the host, reused through the home mount. |
| `UV_PYTHON_DOWNLOADS=never` | fail rather than fetch a Python that isn't the image's. |
| `UV_PROJECT_ENVIRONMENT=/tmp/venv-kirkstone` | the virtualenv inside the container, so the host's `.venv` is untouched. A suite file that honours it (as sc's `test.xts` does) builds and uses it. |
| `UV_CACHE_DIR` | reuse the host's package cache. |
| `xts alias add` | the alias store is under `$HOME`, which is fresh inside. |
| `test setup` | a suite that needs setup gets it in the same container, so the virtualenv it makes is the one the suites use. |

**For trusted code only: this is not a sandbox.** `sc docker run` mounts your whole home folder read-write, uses the host's network (`--net=host`), and, when `SSH_AUTH_SOCK` is set, passes your SSH agent in, so code in the container can reach what you can and sign in as you over SSH. Anything a test writes to your home changes the host, and the next run sees it. Use this to check a repo you trust against an image's environment, never to run code you would not run on the host.

A repo lists the images its tests must pass in under Tests in its `AGENTS.md`. Run them when a change could depend on the environment: a new dependency, a Python version feature, a system tool. A suite that fails only in an image is a real failure in that environment.
