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

from dataclasses import dataclass
import logging
import sys

from git import Repo
from repo_library import RepoLibrary
from sc_manifest_parser import ScManifest

from .. import submanifests
from ..branch import Branch, BranchType
from .command import Command
from . import common
from git_flow_library import GitFlowLibrary
from .init import Init
from .pull import Pull

logger = logging.getLogger(__name__)

@dataclass
class Start(Command):
    branch: Branch
    base: str | None

    def run_git_command(self):
        Init(self.top_dir).run_git_command()
        GitFlowLibrary.start(self.top_dir, self.branch.type, self.branch.suffix, self.base)

    def run_repo_command(self):
        self._error_on_sc_uninitialised()
        self._error_if_branch_exists_on_manifest()
        if self.branch.type == BranchType.HOTFIX and not self.base.startswith("support/"):
            logger.error("You can only start hotfix branches from support branches!")
            sys.exit(1)

        if self.branch.type == BranchType.SUPPORT:
            self._checkout_base_tag()
        else:
            self._checkout_base_branch()

        manifest = ScManifest.from_repo_root(self.top_dir / '.repo')

        for project in manifest.projects:
            if project.lock_status is not None:
                continue

            project_repo = Repo(self.top_dir / project.path)
            project_repo.git.checkout(
                '-b', common.resolve_project_branch_name(self.branch, project))

        for sub in manifest.submanifests:
            logger.info(f"Submanifest {sub.name} is read only, its projects are not branched.")

        manifest_repo = Repo(self.top_dir / ".repo" / "manifests")
        manifest_repo.git.checkout('-b', self.branch.name)
        manifest_repo.git.commit("--allow-empty", m=f"Starting {self.branch.name}")
        manifest_repo.git.push("-u", "origin", self.branch.name)

    def _checkout_base_branch(self):
        if '/' in self.base:
            base_branch_type, base_name = self.base.split('/', 1)
        else:
            base_branch_type, base_name = self.base, None

        Pull(self.top_dir, Branch(base_branch_type, base_name)).run_repo_command()

    def _checkout_base_tag(self):
        manifest_repo = Repo(self.top_dir / ".repo" / "manifests")
        manifest_repo.git.fetch("--tags")

        if not any(tag.name == self.base for tag in manifest_repo.tags):
            logger.error(f"Tag {self.base} not found in manifest repo!")
            sys.exit(1)

        manifest_repo.git.checkout(f"refs/tags/{self.base}")
        submanifests.update_submanifests(self.top_dir)
        RepoLibrary.sync(
            self.top_dir,
            detach=True,
            no_prune=True,
            no_manifest_update=True
        )

    def _error_if_branch_exists_on_manifest(self):
        manifest_repo = Repo(self.top_dir / ".repo" / "manifests")
        manifest_repo.git.fetch()
        remote_branches = [ref.name for ref in manifest_repo.remotes['origin'].refs]
        local_branches = [head.name for head in manifest_repo.heads]
        if f"origin/{self.branch.name}" in remote_branches:
            logger.error(
                f"Branch {self.branch.name} exists on the remote manifest repo "
                "so cannot be started."
            )
            sys.exit(1)
        elif self.branch.name in local_branches:
            logger.error(
                f"Branch {self.branch.name} already exists locally in the manifest "
                "repo so cannot be started.")
            sys.exit(1)