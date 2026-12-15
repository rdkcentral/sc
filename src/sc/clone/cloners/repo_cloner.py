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

import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from filelock import SoftFileLock, Timeout
from git import Repo
from git.exc import GitCommandError, InvalidGitRepositoryError, NoSuchPathError
from pydantic import BaseModel

from .cloner import Cloner, RefType
from repo_library import RepoLibrary
from sc.branching import SCBranching
from sc.git_lfs import git_lfs
from sc_manifest_parser import ScManifest

logger = logging.getLogger(__name__)

REPO_CACHE_DIR = Path.home() / ".caches"
CACHE_LOCK_PATH = REPO_CACHE_DIR / ".sc_lock"
CACHE_MAX_WAIT = 300

class RepoClonerConfig(BaseModel):
    """
    Attributes:
        uri (str): The repository URL to clone.
        branch (str | None): The branch to clone. If None, the default branch is used.
        manifest (str | None): The name of the manifest file used for cloning.
            Defaults to "default.xml".
        no_tags (bool, optional): If True, disables fetching tags during cloning.
            Defaults to False.
        repo_url (str | None): The repo url to be initialised and used for cloning.
        no_repo_verify (bool): Stops repo checking the validity of the version of repo
            used. Should be set to true if using a custom repo_url.
        repo_rev (str | None): The rev from the repo_url to be used. Defaults to None
            which uses the default revision.
        verify (bool): If True stops repo asking the user to run hooks. Defaults to False.
    """
    uri: str
    branch: str | None = None
    manifest: str | None = None
    no_tags: bool = False
    cache: bool = True
    repo_url: str | None = None
    repo_rev: str | None = None
    no_repo_verify: bool = False
    verify: bool = False

class RepoCloner(Cloner):
    """For cloning Git repositories using a manifest file and initializing GitFlow."""
    def __init__(
            self,
            config: RepoClonerConfig,
        ):
        self.config = config

    def clone(self, directory: Path):
        """
        Clones the Git repository using the provided manifest, synchronizes it, and initializes GitFlow.
        This method:
        - Creates a cache if requested.
        - Resolves the target directory for cloning.
        - Initializes and syncs the repository using `git_repo_utils`.
        - Parses the manifest to retrieve projects.
        - Initializes GitFlow for all unlocked projects.
        """
        if self.config.cache:
            self._clone_with_cache(directory)
        else:
            self._clone(directory)

    def _clone_with_cache(self, directory: Path):
        REPO_CACHE_DIR.mkdir(exist_ok=True)

        lock = SoftFileLock(CACHE_LOCK_PATH)
        self._acquire_cache_lock(lock)

        try:
            reference = self._cache()
            self._clone(directory, reference)
        finally:
            lock.release()

    def _clone(self, directory: Path, reference: Path | None = None):
        self._init_repo(directory=directory, reference=reference)
        RepoLibrary.sync(
            directory,
            verify=self.config.verify
        )

        SCBranching.init(directory)

        manifest = ScManifest.from_repo_root(directory / '.repo')
        for proj in manifest.projects:
            project_dir = directory / proj.path
            try:
                git_lfs(Repo(project_dir), "pull")
            except (InvalidGitRepositoryError, NoSuchPathError):
                logger.warning(
                    "Skipping Git LFS for %s, repository missing or invalid",
                    project_dir
                )
            except GitCommandError as e:
                logger.warning(
                    "Git LFS pull failed for %s; LFS files may be unavailable: %s",
                    project_dir, e
                )
        manifests_dir = Path(directory, '.repo', 'manifests')
        for hook in manifest.post_sync_scripts:
            self._run_post_sync_script(manifests_dir / hook.path)

    def _cache(self) -> Path:
        """Creates a cache of a project.

        Returns:
            Path: The directory of the mirrored cache.
        """
        manifest_hostname = self._get_manifest_hostname(self.config.uri)
        host_cache_dir = Path(REPO_CACHE_DIR / manifest_hostname)
        host_cache_dir.mkdir(exist_ok=True)

        # .repo file must be removed to run repo init --mirror
        if Path(host_cache_dir / '.repo').exists():
            shutil.rmtree(host_cache_dir / '.repo')

        self._init_repo(host_cache_dir, mirror=True)
        RepoLibrary.sync(
            directory=host_cache_dir,
            verify=self.config.verify
        )
        return host_cache_dir

    def _init_repo(self, directory: Path, mirror: bool = False, reference: Path | None = None):
        # If mirror is true we're creating a cache
        groups = "default,-notcached" if mirror else None

        ref_type = self._is_branch_tag_or_sha(self.config.uri, self.config.branch)

        if ref_type == RefType.TAG:
            ref = f"refs/tags/{self.config.branch}"
        else:
            ref = self.config.branch

        try:
            RepoLibrary.init(
                self.config.uri,
                branch = ref,
                directory = directory,
                manifest = self.config.manifest,
                mirror = mirror,
                reference = reference,
                groups = groups,
                repo_url = self.config.repo_url,
                no_repo_verify = self.config.no_repo_verify,
                repo_rev = self.config.repo_rev,
            )
        except subprocess.CalledProcessError as e:
            logger.error(f"repo init error: {e}")
            sys.exit(1)

    def _acquire_cache_lock(self, lock: SoftFileLock):
        """Try to acquire cache lock. After a certain time bypass it."""
        started = time.monotonic()
        first_warning = False

        logger.info("Acquiring cache lock.")
        while True:
            try:
                lock.acquire(timeout=20)
                logger.info("Cache lock acquired.")
                return

            except Timeout:
                waited = int(time.monotonic() - started)
                if waited < CACHE_MAX_WAIT:
                    logger.info(
                        f"Cache is in use by another process, waited {waited} seconds..."
                    )

                    if first_warning == False:
                        logger.info(f"SC will wait for {CACHE_MAX_WAIT} seconds before bypassing.")
                        logger.info(
                            "The cache is user specific, if you believe there is no way your cache "
                            f"should be in use you could try deleting the lock: {CACHE_LOCK_PATH}")
                        first_warning = True
                else:
                    logger.warning(
                        f"Cache remained locked past the set wait time of {CACHE_MAX_WAIT} seconds. "
                        "Force proceeding without acquiring cache lock..."
                    )
                    lock.break_lock()
                    lock.acquire()
                    return

    def _get_manifest_hostname(self, url: str) -> str:
        """Extracts the hostname from a given URL.

        Example:
            _get_manifest_hostname("ssh://user@github.com:repo/path") -> "github.com"
        """
        url = url.split("://", 1)[-1]
        url = url.split("@", 1)[-1]
        url = url.split(":", 1)[0]
        url = url.split("/", 1)[0]
        return url

    def _run_post_sync_script(self, path: Path):
        if not path:
            logger.warning(
                "post-sync element has no path attribute and is being skipped!")
            return

        if not os.access(path, os.X_OK):
            logger.warning(
                f"post-sync path {path} is not executable and is being skipped!")
            return

        subprocess.run(str(path), shell=True)
