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
"""Read only support for repo <submanifest> elements.

Branching only operates on the projects of the outer manifest. repo keeps submanifests
at the revisions the manifest pins, sc never branches, tags or pushes them.
"""
import logging
from pathlib import Path
import subprocess

from git import Repo
from sc_manifest_parser import ScManifest

from sc.exceptions import ScError

logger = logging.getLogger(__name__)

def update_submanifests(top_dir: Path, force: bool = False):
    """Update the submanifests' manifests to the revisions pinned by the current manifest.

    Their projects are not touched, `repo sync` does that afterwards. It can't do this
    part itself as it fails if the manifest has a submanifest that is new to
    the client, and doesn't move existing ones when given --no-manifest-update.
    force throws away changes made to the submanifests' manifests.
    """
    manifest = ScManifest.from_repo_root(top_dir / ".repo")
    if not manifest.submanifests:
        return

    # repo init can't recover a submanifest if it fails to switch due to local changes.
    for sub in manifest.load_submanifests():
        sub_repo = Repo(sub.manifests_dir)
        if force:
            sub_repo.git.reset("--hard")
        elif sub_repo.is_dirty():
            raise ScError(f"Submanifests are read only but {sub.manifests_dir} has local changes!")

    manifest_repo = Repo(manifest.manifests_dir)
    commit = manifest_repo.head.commit.hexsha
    head = commit if manifest_repo.head.is_detached else manifest_repo.active_branch.name

    # Given a commit instead of a branch, repo init uses the local manifest as it is.
    # RepoLibrary.init isn't used as it deletes .repo, and any local work, on failure.
    cmd = ["repo", "init", "-q", "-b", commit, "-m", manifest.manifest_name,
           *_client_options(manifest_repo)]
    logger.info(f"In {top_dir}: {' '.join(cmd)}")
    try:
        result = subprocess.run(
            cmd, cwd=top_dir, stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
            check=False)
    finally:
        # repo init leaves the manifest on a branch of its own called default.
        manifest_repo.git.checkout(head)

    # repo init exits with 0 when it can't fetch a submanifest, leaving it as it was.
    if result.returncode != 0 or "fatal: " in result.stderr:
        raise ScError(
            "Failed to update submanifests, projects have not been synced.\n"
            + result.stderr.strip())

def _client_options(manifest_repo: Repo) -> list[str]:
    """The client's groups and platform, which repo init resets unless given again."""
    with manifest_repo.config_reader("repository") as config:
        platform = config.get_value("manifest", "platform", "auto")
        groups = config.get_value("manifest", "groups", "")
    # repo init adds the platform's own groups back itself.
    groups = [g for g in groups.split(",") if g and not g.startswith("platform-")]
    return [f"--platform={platform}", *([f"--groups={','.join(groups)}"] if groups else [])]
