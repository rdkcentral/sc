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
"""Run git lfs in repo projects."""
import os
from pathlib import Path

from git import Repo

def git_lfs(repo: Repo, *args: str) -> str:
    """Run `git lfs <args>` in a repo.

    When a manifest has submanifests, repo shares project objects through relative
    paths in objects/info/alternates. git-lfs cannot resolve those and fails with
    "missing object", so pass them to it as absolute paths.
    """
    objects_dir = (Path(repo.git_dir) / "objects").resolve()
    alternates = [str(path) for path in _find_alternates(objects_dir)]
    if not alternates:
        return repo.git.lfs(*args)

    existing = os.environ.get("GIT_ALTERNATE_OBJECT_DIRECTORIES")
    if existing:
        alternates.append(existing)
    return repo.git.lfs(*args, env={"GIT_ALTERNATE_OBJECT_DIRECTORIES": os.pathsep.join(alternates)})

def _find_alternates(objects_dir: Path) -> list[Path]:
    """All object directories one borrows from.

    Includes those borrowed from indirectly, which git-lfs doesn't look for itself. With
    a clone cache a project borrows from repo's shared objects, which borrow from the cache.
    """
    found = []
    to_check = [objects_dir]
    while to_check:
        current = to_check.pop()
        alternates_file = current / "info" / "alternates"
        if not alternates_file.is_file():
            continue
        for line in alternates_file.read_text().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            alternate = (current / line.strip()).resolve()
            if alternate != objects_dir and alternate not in found:
                found.append(alternate)
                to_check.append(alternate)
    return found
