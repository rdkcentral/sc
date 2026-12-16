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
"""Submanifests are read only: branching only acts on the outer manifest's projects."""
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

from git import Repo
from sc_manifest_parser import ScManifest

from .repo_client_creator import RepoTestClientCreator, Submanifest

class TestSubmanifestsBase(unittest.TestCase):
    def setUp(self):
        self.repo_client = RepoTestClientCreator()

    def tearDown(self):
        self.repo_client.cleanup()

    def assert_at_pin(self, top_dir: Path, sub: Submanifest, branch: str):
        """The submanifest is checked out at the revision pinned on branch."""
        sub_manifest_repo = Repo(top_dir / ".repo" / "submanifests" / sub.path / "manifests")
        self.assertEqual(sub_manifest_repo.head.commit.hexsha, sub.pins[branch])
        for proj in sub.projects:
            proj_dir = top_dir / sub.path / proj.name
            self.assertTrue(Repo(proj_dir).head.is_detached)
            self.assertEqual((proj_dir / "README.md").read_text(), branch)

    def assert_not_branched(self, sub: Submanifest, branch: str):
        for remote in [sub.remote, *(p.remote for p in sub.projects)]:
            self.assertNotIn(branch, [head.name for head in remote.heads])

    def submanifest_revisions(self, top_dir: Path) -> list[str]:
        manifest = ScManifest.from_repo_root(top_dir / ".repo")
        return [sub.revision for sub in manifest.submanifests]

class TestSubmanifests(TestSubmanifestsBase):
    def test_feature_start_does_not_branch_submanifest(self):
        self.repo_client.add_branches(["master", "develop"])
        proj = self.repo_client.add_project()
        sub = self.repo_client.add_submanifest()
        top_dir = self.repo_client.create("develop")

        subprocess.run(["sc", "feature", "start", "donut"], cwd=top_dir, check=True)

        self.assertEqual(Repo(top_dir / proj.name).active_branch.name, "feature/donut")
        self.assert_at_pin(top_dir, sub, "develop")
        self.assert_not_branched(sub, "feature/donut")
        self.assertEqual(self.submanifest_revisions(top_dir), [sub.pins["develop"]])

    def test_checkout_moves_submanifest_to_pinned_revision(self):
        self.repo_client.add_branches(["master", "develop", "feature/donut"])
        proj = self.repo_client.add_project()
        sub = self.repo_client.add_submanifest(project_count=2)
        top_dir = self.repo_client.create("develop")

        subprocess.run(["sc", "feature", "checkout", "donut"], cwd=top_dir, check=True)

        self.assertEqual(Repo(top_dir / proj.name).active_branch.name, "feature/donut")
        self.assert_at_pin(top_dir, sub, "feature/donut")

        subprocess.run(["sc", "develop", "checkout"], cwd=top_dir, check=True)

        self.assertEqual(Repo(top_dir / proj.name).active_branch.name, "develop")
        self.assert_at_pin(top_dir, sub, "develop")

    def test_checkout_in_client_cloned_from_cache(self):
        self.repo_client.add_branches(["master", "develop", "feature/donut"])
        proj = self.repo_client.add_project()
        sub = self.repo_client.add_submanifest()
        top_dir = self.repo_client.create("develop", cache=True)

        for branch in [["feature", "checkout", "donut"], ["develop", "checkout"]]:
            subprocess.run(["sc", *branch], cwd=top_dir, check=True)

        self.assertEqual(Repo(top_dir / proj.name).active_branch.name, "develop")
        self.assert_at_pin(top_dir, sub, "develop")

    def test_checkout_error_with_change_in_submanifest_project(self):
        self.repo_client.add_branches(["master", "develop", "feature/donut"])
        self.repo_client.add_project()
        sub = self.repo_client.add_submanifest()
        top_dir = self.repo_client.create("develop")
        (top_dir / sub.path / sub.projects[0].name / "README.md").unlink()

        with self.assertRaises(subprocess.CalledProcessError) as cm:
            subprocess.run(
                ["sc", "feature", "checkout", "donut"],
                cwd=top_dir, capture_output=True, check=True, text=True)

        self.assertIn("clean working tree", cm.exception.stdout)
        sub_manifest_repo = Repo(top_dir / ".repo" / "submanifests" / sub.path / "manifests")
        self.assertEqual(sub_manifest_repo.head.commit.hexsha, sub.pins["develop"])

    def test_checkout_error_with_change_in_submanifest_manifest(self):
        self.repo_client.add_branches(["master", "develop", "feature/donut"])
        self.repo_client.add_project()
        sub = self.repo_client.add_submanifest()
        top_dir = self.repo_client.create("develop")
        sub_manifest = top_dir / ".repo" / "submanifests" / sub.path / "manifests" / "default.xml"
        sub_manifest.write_text(sub_manifest.read_text() + "<!-- edit -->")

        result = subprocess.run(
            ["sc", "feature", "checkout", "donut"], cwd=top_dir, capture_output=True, text=True)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("clean working tree", result.stdout)
        self.assertIn("edit", sub_manifest.read_text())

        result = subprocess.run(
            ["sc", "feature", "pull", "donut"], cwd=top_dir, capture_output=True, text=True)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("read only", result.stdout)
        self.assertIn("edit", sub_manifest.read_text())

        subprocess.run(["sc", "feature", "checkout", "donut", "-f"], cwd=top_dir, check=True)

        self.assert_at_pin(top_dir, sub, "feature/donut")

    def test_pull_moves_submanifest_to_pinned_revision(self):
        self.repo_client.add_branches(["master", "develop", "feature/donut"])
        self.repo_client.add_project()
        sub = self.repo_client.add_submanifest()
        top_dir = self.repo_client.create("develop")

        subprocess.run(["sc", "feature", "pull", "donut"], cwd=top_dir, check=True)

        self.assert_at_pin(top_dir, sub, "feature/donut")

    def test_push_keeps_submanifest_pin(self):
        self.repo_client.add_branches(["master", "develop", "feature/donut"])
        proj = self.repo_client.add_project()
        sub = self.repo_client.add_submanifest()
        top_dir = self.repo_client.create("feature/donut")
        proj_repo = Repo(top_dir / proj.name)
        (top_dir / proj.name / "donut").touch()
        proj_repo.git.add(A=True)
        proj_repo.git.commit(m="donut")

        with tempfile.NamedTemporaryFile("w", delete=False) as editor:
            editor.write("#!/usr/bin/env sh\necho test > \"$1\"\n")
        os.chmod(editor.name, os.stat(editor.name).st_mode | stat.S_IEXEC)
        try:
            subprocess.run(
                ["sc", "feature", "push"], cwd=top_dir, check=True,
                env={**os.environ, "GIT_EDITOR": editor.name})
        finally:
            os.unlink(editor.name)

        manifest = ScManifest.from_repo_root(top_dir / ".repo")
        self.assertEqual(
            manifest.get_project_by_name(proj.name).revision, proj_repo.head.commit.hexsha)
        self.assertEqual(self.submanifest_revisions(top_dir), [sub.pins["feature/donut"]])
        self.assert_not_branched(sub, "feature/donut")

class TestNewSubmanifests(TestSubmanifestsBase):
    """Submanifests that only exist on the branch being moved to."""
    def setUp(self):
        super().setUp()
        self.repo_client.add_branches(["master", "develop", "feature/donut"])
        self.proj = self.repo_client.add_project()
        self.existing = self.repo_client.add_submanifest()

    def add_new_submanifest(self, **kwargs) -> Submanifest:
        return self.repo_client.add_submanifest(branches=["feature/donut"], **kwargs)

    def test_checkout_sets_up_new_submanifest(self):
        new = self.add_new_submanifest()
        top_dir = self.repo_client.create("develop")

        for _ in range(2):
            subprocess.run(["sc", "feature", "checkout", "donut"], cwd=top_dir, check=True)

            self.assertEqual(Repo(top_dir / self.proj.name).active_branch.name, "feature/donut")
            self.assertEqual(
                Repo(top_dir / ".repo" / "manifests").active_branch.name, "feature/donut")
            self.assert_at_pin(top_dir, self.existing, "feature/donut")
            self.assert_at_pin(top_dir, new, "feature/donut")

            subprocess.run(["sc", "develop", "checkout"], cwd=top_dir, check=True)
            self.assert_at_pin(top_dir, self.existing, "develop")

    def test_checkout_sets_up_new_nested_submanifest(self):
        nested = self.add_new_submanifest(parent=self.existing)
        top_dir = self.repo_client.create("develop")

        subprocess.run(["sc", "feature", "checkout", "donut"], cwd=top_dir, check=True)

        self.assert_at_pin(top_dir, self.existing, "feature/donut")
        self.assert_at_pin(top_dir, nested, "feature/donut")

    def test_checkout_moves_nested_submanifest(self):
        nested = self.repo_client.add_submanifest(parent=self.existing)
        top_dir = self.repo_client.create("develop")
        self.assert_at_pin(top_dir, nested, "develop")

        subprocess.run(["sc", "feature", "checkout", "donut"], cwd=top_dir, check=True)

        self.assert_at_pin(top_dir, nested, "feature/donut")

    def test_pull_sets_up_new_submanifest(self):
        new = self.add_new_submanifest()
        top_dir = self.repo_client.create("develop")

        subprocess.run(["sc", "feature", "pull", "donut"], cwd=top_dir, check=True)

        self.assert_at_pin(top_dir, self.existing, "feature/donut")
        self.assert_at_pin(top_dir, new, "feature/donut")

    def test_start_from_tag_sets_up_new_submanifest(self):
        new = self.add_new_submanifest()
        top_dir = self.repo_client.create("develop")
        self.repo_client.man_repo.git.tag("test-tag", "feature/donut")
        self.repo_client.man_repo.git.push("--tags")

        subprocess.run(
            ["sc", "support", "start", "donut", "test-tag"], cwd=top_dir, check=True)

        self.assertEqual(
            Repo(top_dir / ".repo" / "manifests").active_branch.name, "support/donut")
        self.assert_at_pin(top_dir, self.existing, "feature/donut")
        self.assert_at_pin(top_dir, new, "feature/donut")

    def test_set_up_keeps_client_state(self):
        """repo init resets the groups and platform, and moves the manifest repo."""
        self.add_new_submanifest()
        top_dir = self.repo_client.create("develop", groups="default,donut")
        man_repo = Repo(top_dir / ".repo" / "manifests")
        man_repo.git.checkout("feature/donut")
        man_repo.git.commit("--allow-empty", m="local feature")
        man_repo.git.checkout("develop")

        def state():
            return [
                man_repo.git.config("manifest.groups"),
                man_repo.git.config("manifest.platform"),
                man_repo.git.rev_parse("feature/donut"),
            ]
        before = state()
        self.assertIn("donut", before[0])

        subprocess.run(["sc", "feature", "checkout", "donut"], cwd=top_dir, check=True)

        self.assertEqual(state(), before)

    def test_checkout_uses_unpushed_manifest(self):
        new = self.add_new_submanifest()
        top_dir = self.repo_client.create("develop")
        man_repo = Repo(top_dir / ".repo" / "manifests")
        man_repo.git.checkout("-b", "feature/local", "origin/feature/donut", "--no-track")
        man_repo.git.commit("--allow-empty", m="local only")
        local_commit = man_repo.head.commit.hexsha
        man_repo.git.checkout("develop")

        subprocess.run(["sc", "feature", "checkout", "local"], cwd=top_dir, check=True)

        self.assertEqual(man_repo.active_branch.name, "feature/local")
        self.assertEqual(man_repo.head.commit.hexsha, local_commit)
        self.assert_at_pin(top_dir, self.existing, "feature/donut")
        self.assert_at_pin(top_dir, new, "feature/donut")

    def test_failed_set_up_keeps_client(self):
        self.add_new_submanifest()
        top_dir = self.repo_client.create("develop")
        man_repo = Repo(top_dir / ".repo" / "manifests")
        man_repo.git.checkout("-b", "feature/broken")
        manifest = ScManifest.from_repo_root(top_dir / ".repo")
        manifest.submanifests[0].revision = "missing"
        manifest.write()
        man_repo.git.commit("-a", m="broken")
        broken_commit = man_repo.head.commit.hexsha
        man_repo.git.checkout("develop")

        result = subprocess.run(
            ["sc", "feature", "checkout", "broken"], cwd=top_dir, capture_output=True, text=True)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Failed to update submanifests", result.stdout)
        self.assertEqual(man_repo.active_branch.name, "feature/broken")
        self.assertEqual(man_repo.head.commit.hexsha, broken_commit)

        subprocess.run(["sc", "develop", "checkout"], cwd=top_dir, check=True)
        self.assert_at_pin(top_dir, self.existing, "develop")

    def test_checkout_follows_submanifest_to_another_repo(self):
        """Same path, but a different manifest repo."""
        other = self.add_new_submanifest()
        top_dir = self.repo_client.create("develop")
        man_repo = Repo(top_dir / ".repo" / "manifests")
        man_repo.git.checkout("-b", "feature/moved")
        manifest = ScManifest.from_repo_root(top_dir / ".repo")
        manifest.submanifests[0].project = other.name
        manifest.submanifests[0].revision = other.pins["feature/donut"]
        manifest.write()
        man_repo.git.commit("-a", m="moved")
        man_repo.git.checkout("develop")

        subprocess.run(["sc", "feature", "checkout", "moved"], cwd=top_dir, check=True)

        self.assertTrue((top_dir / self.existing.path / other.projects[0].name).is_dir())
