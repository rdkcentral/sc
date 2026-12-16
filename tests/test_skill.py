#
# Copyright 2026 RDK Management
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

"""The sc agent skill and test.xts (#93).

How sc is used lives in skills/sc/, which agents install from its URL.
These tests keep the commands it names real, its links whole, and every
test file in exactly one suite of test.xts.
"""

import re
import unittest
from pathlib import Path

import click
import yaml

from sc import cli as sc_cli

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "sc"
FILES = [SKILL / "SKILL.md", *sorted((SKILL / "reference").glob("*.md"))]


def _full_cli():
    """The cli group with every command, registered as entry_point() does."""
    sc_cli.register_commands()
    return sc_cli.cli


def _command_paths(group, prefix=("sc",)):
    paths = {prefix}
    ctx = click.Context(group)
    for name in group.list_commands(ctx):
        sub = group.get_command(ctx, name)
        paths.add(prefix + (name,))
        if isinstance(sub, click.Group):
            paths |= _command_paths(sub, prefix + (name,))
    return paths


def _prose(path):
    """The file without fenced code, where text is example, not reference."""
    return re.sub(r"^```.*?^```\s*$", "", path.read_text(),
                  flags=re.MULTILINE | re.DOTALL)


def _sc_commands(text):
    """Every sc command the text names: inline (`sc x`) and on the
    command lines of fenced examples."""
    inline = re.findall(r"`(sc [^`]+)`", text)
    fenced = [line.strip() for block in re.findall(r"^```.*?$(.*?)^```", text, re.M | re.S)
              for line in block.splitlines() if re.match(r"\s*sc\s", line)]
    return inline + fenced


# Links to this repo's own docs are written as hosted URLs, since the skill
# is installed on its own; they are checked against this checkout.
HOSTED = "https://github.com/rdkcentral/sc/blob/develop/"


def _slug(heading):
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


class TestSkill(unittest.TestCase):
    def test_frontmatter(self):
        text = (SKILL / "SKILL.md").read_text()
        m = re.match(r"^---\nname: (\S+)\ndescription: (.+)\n---\n", text)
        self.assertIsNotNone(m, "SKILL.md must open with name and description")
        self.assertEqual(m.group(1), "sc")

    def test_every_command_named_exists(self):
        known = _command_paths(_full_cli())
        missing = []
        for path in FILES:
            for code in _sc_commands(path.read_text()):
                words = []
                for word in code.split():
                    if not re.fullmatch(r"[a-z][a-z_-]*", word):
                        break
                    words.append(word)
                # The longest prefix that is a command must be at least `sc X`.
                while len(words) > 1 and tuple(words) not in known:
                    words.pop()
                if len(words) < 2:
                    missing.append(f"{path.name}: {code}")
        self.assertEqual(missing, [], "commands the skill names but sc lacks")

    def test_every_link_resolves(self):
        broken = []
        for path in FILES:
            for target in re.findall(r"\]\(([^)\s]+)\)", _prose(path)):
                file_part, _, anchor = target.partition("#")
                if file_part.startswith(HOSTED):
                    dest = ROOT / file_part[len(HOSTED):]
                elif re.match(r"[a-z]+:", target):
                    continue
                elif file_part.startswith("../"):
                    # leaves the skill folder: broken once installed by URL
                    broken.append(f"{path.name}: {target} (outside the skill)")
                    continue
                else:
                    dest = (path.parent / file_part).resolve() if file_part else path
                if not dest.exists():
                    broken.append(f"{path.name}: {target}")
                elif anchor and anchor not in {
                        _slug(h) for h in re.findall(r"^#+ (.+)$", dest.read_text(), re.M)}:
                    broken.append(f"{path.name}: {target}")
        self.assertEqual(broken, [])

    def test_agents_md_points_to_the_skill(self):
        text = (ROOT / "AGENTS.md").read_text()
        self.assertIn("skills/sc/SKILL.md", text)
        self.assertLessEqual(len(text.splitlines()), 80)


class TestXts(unittest.TestCase):
    def test_every_test_file_is_in_exactly_one_suite(self):
        test = yaml.safe_load((ROOT / "test.xts").read_text())["test"]
        listed = [m for s in test.values() if isinstance(s, dict) and "level" in s
                  for m in re.findall(r"tests(?:\.\w+)+", s["command"])]
        on_disk = sorted(str(p.relative_to(ROOT).with_suffix("")).replace("/", ".")
                         for p in (ROOT / "tests").rglob("test_*.py"))
        self.assertEqual(sorted(set(listed)), on_disk)
        self.assertEqual(len(listed), len(set(listed)), "a module is in two suites")


if __name__ == "__main__":
    unittest.main()
