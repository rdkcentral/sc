#!/usr/bin/env python3
#
# Copyright 2025 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from importlib import metadata
import os

import click

from . import branching_cli, clone_cli, docker_cli, review_cli, project_cli, go_cli, sc_logging
from .help import GroupedHelp

if os.environ.get("SC_DEBUG") == "1":
    DEBUG_MODE = True
else:
    DEBUG_MODE = False

# Use entry_point instead of pointing directly at cli due to needing to load
# plugins before the click group is ran.
def entry_point():
    # Logging
    sc_logging.setup_logging(DEBUG_MODE)
    sc_logging.enable_library_logging("repo_library")
    sc_logging.enable_library_logging("git_flow_library")

    register_commands()
    cli()

def register_commands():
    """Add every command group under cli. entry_point() runs this before
    the CLI; tests call it to inspect the command tree users get."""
    add_commands_under_cli(branching_cli.cli, "Branching", 0)
    add_commands_under_cli(project_cli.cli, "Project", 1)
    add_commands_under_cli(clone_cli.cli, "Clone", 2)
    add_commands_under_cli(docker_cli.cli, "Docker", 3)
    add_commands_under_cli(review_cli.cli, "Review", 4)
    add_commands_under_cli(go_cli.cli, "Navigation", 5)

@click.group(cls=GroupedHelp)
def cli():
    pass

@cli.command()
def version():
    """Display SC Version."""
    click.echo(metadata.version("sc"))

def add_commands_under_cli(other_cli: click.Group, section: str, order: int):
    for cmd in other_cli.commands.values():
        if section:
            setattr(cmd, "section", section)
            setattr(cmd, "section_order", order)
        cli.add_command(cmd)
