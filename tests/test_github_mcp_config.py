import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINT = ROOT / "entrypoint.sh"
START = "python3 - <<'PYEOF'\n"
END = "\nPYEOF"


def extract_config_script():
    source = ENTRYPOINT.read_text(encoding="utf-8")
    return source.split(START, 1)[1].split(END, 1)[0]


def render_config(env_overrides):
    script = extract_config_script()
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = Path(tmpdir) / "config.json"
        env = {"PATH": os.environ.get("PATH", ""), "NANOBOT_CONFIG_PATH": str(config_path)}
        env.update(env_overrides)
        subprocess.run(["python3", "-c", script], env=env, check=True)
        return json.loads(config_path.read_text(encoding="utf-8"))


class GitHubMcpConfigTests(unittest.TestCase):
    def test_entrypoint_removes_custom_github_tool(self):
        source = ENTRYPOINT.read_text(encoding="utf-8")
        self.assertNotIn("gh_tool.py", source)
        self.assertNotIn("GH_READ_TOKEN=${GH_READ_TOKEN}", source)

    def test_github_mcp_server_configured_when_token_set(self):
        config = render_config({"GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_test_token"})
        github = config["tools"]["mcpServers"]["github"]
        self.assertEqual(github["type"], "streamableHttp")
        self.assertEqual(github["url"], "https://api.githubcopilot.com/mcp/")
        self.assertEqual(
            github["headers"],
            {"Authorization": "Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}"},
        )
        self.assertEqual(github["toolTimeout"], 60)

    def test_github_mcp_server_optional_headers_and_url(self):
        config = render_config({
            "GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_test_token",
            "GITHUB_MCP_TOOLSETS": "repos,issues,pull_requests",
            "GITHUB_MCP_READONLY": "true",
            "GITHUB_MCP_URL": "https://api.githubcopilot.com/mcp/readonly",
        })
        github = config["tools"]["mcpServers"]["github"]
        self.assertEqual(github["url"], "https://api.githubcopilot.com/mcp/readonly")
        self.assertEqual(github["headers"]["X-MCP-Toolsets"], "repos,issues,pull_requests")
        self.assertEqual(github["headers"]["X-MCP-Readonly"], "true")

    def test_github_mcp_server_omitted_without_token(self):
        config = render_config({})
        self.assertNotIn("tools", config)


if __name__ == "__main__":
    unittest.main()
