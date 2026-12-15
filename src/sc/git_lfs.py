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
    paths in objects/info/alternates. Older git-lfs (seen with 3.0.2) cannot resolve
    those and fails with "missing object", so pass them to it as absolute paths.
    """
    alternates = _absolute_alternates(repo)
    if not alternates:
        return repo.git.lfs(*args)

    existing = os.environ.get("GIT_ALTERNATE_OBJECT_DIRECTORIES")
    if existing:
        alternates.append(existing)
    return repo.git.lfs(*args, env={"GIT_ALTERNATE_OBJECT_DIRECTORIES": os.pathsep.join(alternates)})

def _absolute_alternates(repo: Repo) -> list[str]:
    """Alternates of a repo as absolute paths, or empty if none are relative."""
    objects_dir = (Path(repo.git_dir) / "objects").resolve()
    alternates_file = objects_dir / "info" / "alternates"
    if not alternates_file.is_file():
        return []

    entries = [
        line.strip() for line in alternates_file.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    if all(Path(entry).is_absolute() for entry in entries):
        return []
    return [str((objects_dir / entry).resolve()) for entry in entries]
