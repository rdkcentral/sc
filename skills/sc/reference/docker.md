# sc: docker images

## Log in and find images

`sc docker login` prompts for the registry as `<host>/<namespace>` (for example `ghcr.io/organisation`), its type (`github` or `artifactory`) and where the credentials are (`.netrc` or typed in). It is a person's sign-in: ask them to run it. Getting a token is in [login.md](https://github.com/rdkcentral/sc/blob/develop/docs/docker/login.md). `sc docker logout URL` removes a registry.

`sc docker list` lists the images in your registries and those already pulled, marked `(Local)`.

## Run

```bash
sc docker run [-l] [-t TAG] [-v SRC:DST]… [--x11] IMAGE [COMMAND…]
```

- `-l` runs a local image without contacting a registry; `-t` picks a tag (default `latest`).
- With no command it opens a shell. Give the command as one quoted string, which runs as a shell script (`sc docker run IMG "make && make test"`); put `--` before it. sc exits with the command's code.
- The container runs as you, with `--net=host`, and is removed on exit.
- Your home folder is mounted at the same path, and the command starts in the current folder. Run from somewhere under your home; any other path is not there unless mounted with `-v`.
- Inside, `$HOME` is `/home/user`, not your home folder: refer to files in your home by their full path.
- `-v SRC:DST` mounts more; destinations must be absolute, and system paths such as `/etc`, `/usr` and `/tmp` are refused.
- `--x11` forwards your display.
- An administrator can limit the CPUs every container uses (`cpu_limit` in `/etc/sc/tools/docker.yaml`) and restrict which registries can be used.

RDK images print their build date and toolchain before the command runs.
