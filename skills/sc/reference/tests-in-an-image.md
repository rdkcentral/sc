# sc: run a repo's tests in an image

Run a repo's xts suites inside an RDK image to check that it works in that environment: the image's Python, libraries and toolchain, not the host's. xts runs the suite; sc runs xts inside the container.

```bash
cd ~/path/to/repo        # must be under your home folder
sc docker run -l rdk-kirkstone -- '
  export PATH=/home/<you>/.local/bin:$PATH
  export UV_PYTHON=$(command -v python3) UV_PYTHON_DOWNLOADS=never
  export UV_PROJECT_ENVIRONMENT=/tmp/venv-kirkstone
  export UV_CACHE_DIR=/home/<you>/.cache/uv
  xts alias add ./test.xts --name <repo>-<module>
  xts <repo>-<module> test <suite>'
```

The exit code is the suite's.

| Line | Why |
| --- | --- |
| `PATH=/home/<you>/.local/bin` | uv and xts installed on the host are reused through the home mount. `$HOME` inside is `/home/user`, so give the full path. |
| `UV_PYTHON=$(command -v python3)` | the image's own Python. In `rdk-kirkstone` that is the SDK's 3.10; `/usr/bin/python3` there is 3.8. |
| `UV_PYTHON_DOWNLOADS=never` | fail rather than fetch a Python that isn't the image's. |
| `UV_PROJECT_ENVIRONMENT=/tmp/venv-…` | a virtualenv inside the container, so the host's `.venv` is untouched. |
| `UV_CACHE_DIR` | reuse the host's package cache. |
| `xts alias add` | the alias store is under `$HOME`, which is fresh inside. |

**Home is shared, not sandboxed.** `sc docker run` mounts your whole home folder read-write, so anything a test writes there (caches, config, files outside the repo) changes the host, and the next run sees it. A container is fresh each run, but your home is not. Use this to check a repo against an image's environment, not to isolate a test that writes outside its own folder.

A repo lists the images its tests must pass in under Tests in its `AGENTS.md`. Run them when a change could depend on the environment: a new dependency, a Python version feature, a system tool. A suite that fails only in an image is a real failure in that environment.

Worked example: corp-sync's `repo` suite in `rdk-kirkstone` passed (46 tests) under the image's Python 3.10.4, and stopped at once with "Python 3.8.10 is incompatible" when pointed at `/usr/bin/python3`.
