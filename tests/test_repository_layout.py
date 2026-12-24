from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = REPO_ROOT / "skills"
PROJECT_SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"
MCP_CONFIG = REPO_ROOT / ".mcp.json"
CLAUDE_PLUGIN_MANIFEST = REPO_ROOT / ".claude-plugin" / "plugin.json"
CLAUDE_MARKETPLACE = REPO_ROOT / ".claude-plugin" / "marketplace.json"
CODEX_PLUGIN_MANIFEST = REPO_ROOT / ".codex-plugin" / "plugin.json"


class RepositoryLayoutTestCase(unittest.TestCase):
    def test_skill_directory_matches_frontmatter_name(self):
        roots = (SKILLS_ROOT, REPO_ROOT / "standalone-skills")
        for skill_file in sorted(path for root in roots for path in root.glob("*/SKILL.md")):
            skill_directory = skill_file.parent

            match = re.search(
                r"^name:\s*([^\s]+)\s*$",
                skill_file.read_text(encoding="utf-8"),
                re.MULTILINE,
            )
            with self.subTest(skill=skill_directory.name):
                self.assertIsNotNone(match, f"{skill_file} has no frontmatter name")
                self.assertEqual(skill_directory.name, match.group(1))

    def test_project_skill_links_resolve_to_matching_skill_directories(self):
        for link in sorted(PROJECT_SKILLS_ROOT.iterdir()):
            expected_target = SKILLS_ROOT / link.name
            with self.subTest(link=link.name):
                self.assertTrue(link.is_symlink(), f"expected a skill link: {link}")
                self.assertTrue(link.exists(), f"broken skill link: {link}")
                self.assertEqual(expected_target.resolve(), link.resolve())
                self.assertTrue((link / "SKILL.md").is_file())

    def test_migration_skill_is_project_discoverable(self):
        link = PROJECT_SKILLS_ROOT / "migrate-to-parallel"

        self.assertTrue(link.is_symlink())
        self.assertTrue(link.exists())

    def test_memory_skill_is_project_discoverable(self):
        link = PROJECT_SKILLS_ROOT / "parallel-memory"

        self.assertTrue(link.is_symlink())
        self.assertTrue(link.exists())

    def test_parallel_search_setup_is_project_discoverable(self):
        link = PROJECT_SKILLS_ROOT / "parallel-search-setup"

        self.assertTrue(link.is_symlink())
        self.assertTrue(link.exists())

    def test_codex_uses_unified_mcp_defaults_without_credentials(self):
        mcp_config = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(["parallel-search"], list(mcp_config["mcpServers"]))
        server = mcp_config["mcpServers"]["parallel-search"]

        self.assertEqual("http", server["type"])
        self.assertEqual("https://mcp.parallel.ai/mcp", server["url"])
        self.assertEqual({"type", "url"}, set(server))

    def test_codex_exposes_parallel_tools_directly(self):
        # Codex defers MCP tools behind tool search by default; omitting the deferred surface
        # lists Parallel's tools and server instructions next to Codex's built-in web tool.
        manifest = json.loads(CODEX_PLUGIN_MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual("./.codex-plugin/mcp.json", manifest["mcpServers"])
        codex = json.loads((REPO_ROOT / manifest["mcpServers"]).read_text(encoding="utf-8"))
        canonical = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))["mcpServers"]

        self.assertEqual(["parallel-search"], list(codex["mcpServers"]))
        server = dict(codex["mcpServers"]["parallel-search"])
        self.assertEqual(["deferred"], server.pop("omit_tools_from"))
        self.assertEqual(canonical["parallel-search"], server)

    def test_claude_override_replaces_anonymous_server_without_duplicates(self):
        # Claude loads root .mcp.json first, then merges manifest servers by name.
        servers = json.loads(MCP_CONFIG.read_text())["mcpServers"]
        manifest = json.loads(CLAUDE_PLUGIN_MANIFEST.read_text())
        servers.update(manifest["mcpServers"])

        self.assertEqual("parallel", manifest["name"])
        self.assertEqual(["parallel-search"], list(servers))
        self.assertEqual({
            "type": "http",
            "url": "https://mcp.parallel.ai/mcp/claude",
        }, servers["parallel-search"])

    def test_bifrost_is_available_outside_the_claude_plugin(self):
        def skill_names(roots):
            if isinstance(roots, str):
                roots = [roots]
            return {
                path.parent.name
                for root in roots
                for path in (REPO_ROOT / root).rglob("SKILL.md")
            }

        claude = json.loads(CLAUDE_PLUGIN_MANIFEST.read_text())
        marketplace = json.loads(CLAUDE_MARKETPLACE.read_text())["plugins"][0]
        # Claude always discovers skills/ in addition to custom manifest paths.
        bundled = skill_names("skills") | skill_names(claude.get("skills", []))
        bundled |= skill_names(marketplace.get("skills", []))
        self.assertNotIn("parallel-mcp-setup", bundled)
        self.assertIn("parallel-search-evaluation", bundled)

        codex = json.loads(CODEX_PLUGIN_MANIFEST.read_text())
        self.assertIn("parallel-mcp-setup", skill_names(codex["skills"]))
        extra_paths = json.loads((REPO_ROOT / "skills.sh.json").read_text())["paths"]
        self.assertIn("parallel-mcp-setup", skill_names(extra_paths))

    def test_claude_marketplace_uses_productivity_category(self):
        marketplace = json.loads(CLAUDE_MARKETPLACE.read_text(encoding="utf-8"))

        self.assertEqual("productivity", marketplace["plugins"][0]["category"])

    def test_codex_manifest_uses_live_policy_urls(self):
        manifest = json.loads(CODEX_PLUGIN_MANIFEST.read_text(encoding="utf-8"))
        interface = manifest["interface"]

        self.assertEqual(
            "https://parallel.ai/privacy-policy", interface["privacyPolicyURL"]
        )
        self.assertEqual(
            "https://parallel.ai/customer-terms", interface["termsOfServiceURL"]
        )


if __name__ == "__main__":
    unittest.main()
