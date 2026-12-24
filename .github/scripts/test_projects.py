import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from projects import ROOT, load_projects, readme_block, stats_for, write_cards


def response(payload):
    return io.BytesIO(json.dumps(payload).encode())


class ProjectTests(unittest.TestCase):
    def test_readme_matches_project_order_links_and_themes(self):
        projects = load_projects(ROOT / "projects.json")
        block = readme_block(projects)
        self.assertIn(block, (ROOT / "README.md").read_text(encoding="utf-8"),
                      "Run python3 -B .github/scripts/projects.py --update-readme")
        self.assertIn('href="https://github.com/owner/repo/tree/main/packages/tool"',
                      readme_block([dict(projects[0], repo="owner/repo", path="packages/tool")]))

    def test_duplicate_and_unsafe_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects.json"
            for ids in [["duplicate", "duplicate"], ["../bad"]]:
                path.write_text(json.dumps([{"id": slug, "repo": "user/name"} for slug in ids]))
                with self.assertRaises(ValueError):
                    load_projects(path)

    @patch.dict("os.environ", GH_TOKEN="test-token")
    @patch("projects.urlopen")
    def test_package_metrics_and_github_token_isolation(self, open_url):
        open_url.side_effect = [response({"version": "1.2.3"}), response({"downloads": 0})]
        stats = stats_for({"repo": "org/tools", "npm": "@org/tool", "path": "packages/tool"})
        self.assertEqual(stats, ["npm v1.2.3", "0 downloads/mo"])
        requests = [call.args[0] for call in open_url.call_args_list]
        self.assertEqual([r.host for r in requests], ["registry.npmjs.org", "api.npmjs.org"])
        self.assertTrue(all(not r.has_header("Authorization") for r in requests))

    @patch("projects.urlopen")
    def test_package_fallback_only_counts_changes_in_its_directory(self, open_url):
        commit = {"commit": {"committer": {"date": "2026-01-15T12:00:00Z"}}}
        open_url.side_effect = [TimeoutError(), response("Not Found"), response([commit])]
        with patch("sys.stderr", new=io.StringIO()):
            stats = stats_for({"repo": "org/tools", "path": "packages/one", "npm": "one"})
        self.assertEqual(stats, ["Updated Jan 15, 2026"])
        self.assertIn("commits?path=packages%2Fone&per_page=1", open_url.call_args.args[0].full_url)

    @patch("projects.urlopen")
    def test_repository_uses_date_when_counts_and_release_are_absent(self, open_url):
        repo = {"stargazers_count": 0, "forks_count": 0, "pushed_at": "2026-12-14T00:00:00Z"}
        open_url.side_effect = [response({}), response(repo), response({"tag_name": "v1.0"}),
                                response(dict(repo, stargazers_count=1, forks_count=3))]
        with patch("sys.stderr", new=io.StringIO()):
            self.assertEqual(stats_for({"repo": "org/app"}), ["Updated Dec 14, 2026"])
            self.assertEqual(stats_for({"repo": "org/app"}), ["v1.0", "1 star", "3 forks"])

    @patch("projects.urlopen", side_effect=TimeoutError())
    def test_both_themes_remain_readable_offline(self, open_url):
        project = {"id": "demo", "name": "A & B", "description": "Find <files>.",
                   "stack": ["One", "Two"], "repo": "org/app"}
        with tempfile.TemporaryDirectory() as directory, patch("sys.stderr", new=io.StringIO()):
            output = Path(directory)
            write_cards([project], output)
            for theme in ("light", "dark"):
                root = ElementTree.parse(output / f"project-demo-{theme}.svg")
                text = [t.text for t in root.findall(".//{*}text")]
                self.assertEqual(text, ["A & B", "Find <files>.", "One · Two"])
