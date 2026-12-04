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
"""Click subclasses for help formatting and usage errors."""

from collections import defaultdict

import click

class HelpOnErrorUsageError(click.UsageError):
    """Render full help once, followed by the original usage error.

    Without this prints "Usage: ..." twice in the error message.
    """
    def __init__(self, error, ctx):
        super().__init__(error.format_message(), ctx=ctx)
        self.exit_code = error.exit_code

    def show(self, file=None):
        click.echo(self.ctx.get_help(), file=file, err=True, color=self.ctx.color)
        click.echo(f"\nError: {self.format_message()}", file=file, err=True,
                   color=self.ctx.color)


class HelpOnErrorCommand(click.Command):
    """Prints help message for users upon incorrect command usage."""
    def parse_args(self, ctx, args):
        try:
            return super().parse_args(ctx, args)
        except click.UsageError as error:
            raise HelpOnErrorUsageError(error, ctx) from error


class HelpOnErrorGroup(click.Group, HelpOnErrorCommand):
    """Bad commands print help rather than prompting to use <command> --help"""
    command_class = HelpOnErrorCommand
    group_class = type

    def resolve_command(self, ctx, args):
        try:
            return super().resolve_command(ctx, args)
        except HelpOnErrorUsageError:
            raise
        except click.UsageError as error:
            raise HelpOnErrorUsageError(error, ctx) from error


class GroupedHelp(click.Group):
    """
    This class allows to set 'section' and 'section_order' attributes on click commands.

    Then in the help message commands will be organised by section, in the section order
    provided.

    It also is modified to provide non-truncated help messages on --help.
    """

    def format_commands(self, ctx, formatter):
        sections = defaultdict(list)
        section_order = {}

        for name in self.list_commands(ctx):
            cmd = self.get_command(ctx, name)
            if cmd is None:
                continue
            if cmd.hidden:
                continue

            sec = getattr(cmd, "section", None)
            order = getattr(cmd, "section_order", 50)

            # Using cmd.help here differs from usual behaviour of cmd.get_short_help_str()
            # meaning --help provides entire help strings.
            sections[sec].append((name, cmd.help or ""))
            section_order[sec] = order

        for sec in sorted(sections, key=lambda s: section_order.get(s, 50)):
            rows = sections[sec]
            title = f"{sec} Commands" if sec else "Other Commands"

            with formatter.section(title):
                formatter.write_dl(rows)
