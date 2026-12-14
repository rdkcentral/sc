import shlex
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from sc.docker.docker import BANNED_MOUNT_DIRS, SCDocker
from sc.docker.exceptions import ScDockerException


class TestSCDockerMountValidation(unittest.TestCase):
    def test_rejects_relative_or_empty_destinations(self):
        sc_docker = SCDocker.__new__(SCDocker)
        for destination in ("", ".", "..", "project", "./project", "../project", "~/project"):
            with self.subTest(destination=destination):
                with self.assertRaisesRegex(
                    ScDockerException, "Mount destinations must be absolute paths"
                ):
                    sc_docker._validate_docker_mount_dest(destination)

    def test_rejects_banned_destinations_after_normalization(self):
        sc_docker = SCDocker.__new__(SCDocker)
        for root in BANNED_MOUNT_DIRS:
            for destination in (
                root,
                f"{root}/child",
                f"/.{root}",
                f"/./.{root}/child",
                f"/{root}",
                f"//{root}/child",
                f"/home/..{root}",
                root.replace("/", "/./"),
            ):
                with self.subTest(destination=destination):
                    with self.assertRaises(ScDockerException):
                        sc_docker._validate_docker_mount_dest(destination)

    def test_allows_destinations_sharing_a_banned_directory_prefix(self):
        sc_docker = SCDocker.__new__(SCDocker)
        for root in BANNED_MOUNT_DIRS:
            for destination in (
                f"{root}-different",
                f"{root}-different/child",
                f"/.{root}-different",
            ):
                with self.subTest(destination=destination):
                    sc_docker._validate_docker_mount_dest(destination)

    def test_allows_destinations_outside_banned_directories(self):
        sc_docker = SCDocker.__new__(SCDocker)
        for destination in (
            "/home/test-user", "/opt/project", "/./home/test-user",
            "//home/test-user", "/opt/build/../project",
        ):
            with self.subTest(destination=destination):
                sc_docker._validate_docker_mount_dest(destination)


class TestSCDockerRunCommand(unittest.TestCase):
    def test_generate_docker_run_command_applies_configured_cpu_limit(self):
        sc_docker = SCDocker.__new__(SCDocker)
        sc_docker.config_manager = MagicMock()
        sc_docker.config_manager.cpu_limit = 6
        sc_docker._stdout_connected_to_terminal = MagicMock(return_value=False)
        sc_docker._get_docker_group_id = MagicMock(return_value=None)

        with (
            patch("sc.docker.docker.STANDARD_MOUNT_DIRS", []),
            patch("sc.docker.docker.os.cpu_count", return_value=21),
            patch.dict(
                "os.environ",
                {"HOME": "/home/test-user", "USER": "test-user"},
                clear=True,
            ),
        ):
            command = sc_docker._generate_docker_run_command(
                image="ghcr.io/example/image",
                tag="latest",
                container_name="example",
                image_name="image",
                x11=False,
                volumes=(),
                command=(),
            )

        self.assertIn("--cpuset-cpus=0-5", command)
        self.assertFalse(any(arg.startswith("--cpus=") for arg in command))

    def test_generate_docker_run_command_resolves_cpu_limits(self):
        sc_docker = SCDocker.__new__(SCDocker)
        sc_docker.config_manager = MagicMock()
        sc_docker._stdout_connected_to_terminal = MagicMock(return_value=False)
        sc_docker._get_docker_group_id = MagicMock(return_value=None)

        cases = (
            (24, 0, []),
            (24, -4, ["--cpuset-cpus=0-19"]),
            (24, -24, ["--cpuset-cpus=0-0"]),
            (24, -30, ["--cpuset-cpus=0-0"]),
            (24, 30, ["--cpuset-cpus=0-23"]),
            (24, 1, ["--cpuset-cpus=0-0"]),
            (20, -4, ["--cpuset-cpus=0-15"]),
            (19, -4, ["--cpuset-cpus=0-14"]),
            (4, -4, ["--cpuset-cpus=0-0"]),
            (4, 6, ["--cpuset-cpus=0-3"]),
            (4, 0, []),
            (None, -4, ["--cpuset-cpus=0-0"]),
        )
        for cpu_count, configured, expected in cases:
            with (
                self.subTest(cpu_count=cpu_count, cpu_limit=configured),
                patch("sc.docker.docker.STANDARD_MOUNT_DIRS", []),
                patch("sc.docker.docker.os.cpu_count", return_value=cpu_count),
            ):
                sc_docker.config_manager.cpu_limit = configured
                command = sc_docker._generate_docker_run_command(
                    image="ghcr.io/example/image",
                    tag="latest",
                    container_name="example",
                    image_name="image",
                    x11=False,
                    volumes=(),
                    command=(),
                )
                self.assertEqual(
                    [arg for arg in command if arg.startswith("--cpuset-cpus=")], expected
                )
                self.assertFalse(any(arg.startswith("--cpus=") for arg in command))

    def test_generate_docker_run_command_limits_nineteen_cpu_host(self):
        sc_docker = SCDocker.__new__(SCDocker)
        sc_docker.config_manager = MagicMock()
        sc_docker.config_manager.cpu_limit = 6
        sc_docker._stdout_connected_to_terminal = MagicMock(return_value=False)
        sc_docker._get_docker_group_id = MagicMock(return_value=None)

        with (
            patch("sc.docker.docker.STANDARD_MOUNT_DIRS", []),
            patch("sc.docker.docker.os.cpu_count", return_value=19),
            patch.dict(
                "os.environ",
                {"HOME": "/home/test-user", "USER": "test-user"},
                clear=True,
            ),
        ):
            command = sc_docker._generate_docker_run_command(
                image="ghcr.io/example/image",
                tag="latest",
                container_name="example",
                image_name="image",
                x11=False,
                volumes=(),
                command=(),
            )

        self.assertFalse(any(arg.startswith("--cpus=") for arg in command))
        self.assertIn("--cpuset-cpus=0-5", command)


    def _user_command(self, argv):
        sc_docker = SCDocker.__new__(SCDocker)
        sc_docker.config_manager = MagicMock()
        sc_docker.config_manager.cpu_limit = 0
        sc_docker._stdout_connected_to_terminal = MagicMock(return_value=False)
        sc_docker._get_docker_group_id = MagicMock(return_value=None)
        with (
            patch("sc.docker.docker.STANDARD_MOUNT_DIRS", []),
            patch.dict(
                "os.environ",
                {"HOME": "/home/test-user", "USER": "test-user"},
                clear=True,
            ),
        ):
            command = sc_docker._generate_docker_run_command(
                image="ghcr.io/example/image",
                tag="latest",
                container_name="example",
                image_name="image",
                x11=False,
                volumes=(),
                command=argv,
            )
        self.assertEqual(command[-1][:len("bash -c ")], "bash -c ")
        script = shlex.split(command[-1])[2]
        # The user's command follows the `cd` into the start folder, however
        # many setup commands (such as the Coverity PATH export) come first.
        cd = f"cd {Path.cwd()} && "
        self.assertIn(cd, script)
        return script.split(cd, 1)[1]

    def test_generate_docker_run_command_keeps_each_arguments_quoting(self):
        """Several arguments reach the container as given (#94)."""
        argv = ("printf", "[%s]\\n", "a  b", "c;d", "$HOME", "it's")
        self.assertEqual(tuple(shlex.split(self._user_command(argv))), argv)

    def test_generate_docker_run_command_runs_one_argument_as_a_script(self):
        """One argument is a shell script, as the docs show: "echo a && echo b"."""
        self.assertEqual(self._user_command(("echo a && echo $HOME",)),
                         "echo a && echo $HOME")

if __name__ == "__main__":
    unittest.main()
