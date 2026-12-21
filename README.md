# Parallel Agent Skills

Web search and page fetching for AI coding agents, through [Parallel](https://parallel.ai) — plus [Agent Skills](https://agentskills.io/specification) for deep research, data enrichment, entity discovery, and web monitoring.

The plugin ships two things:

- **A hosted MCP server** (`parallel-search`). In Claude, it provides anonymous `web_search`, `web_fetch`, and `web_decisions`, plus `web_research` with Parallel sign-in. Authenticated calls are billed to your Parallel account. The Codex and Antigravity packages use Parallel MCP for anonymous, rate-limited Search and Fetch.
- **CLI-backed skills** for deep research, enrichment, FindAll, and Monitor. These run through `parallel-cli` and need it installed, authenticated, and funded.

You can use the first without ever setting up the second.

## Prerequisites

Claude Search, Fetch, and Decisions work without a Parallel account, subject to anonymous usage limits. Research requires a Parallel account with sufficient balance. No API key or local CLI is needed for MCP tools. Codex and Antigravity retain anonymous search and fetch with no account required.

The execution skills require an installed, authenticated, and funded `parallel-cli`. After installing the plugin, run [`/parallel:parallel-cli-setup`](skills/parallel-cli-setup/SKILL.md) to set up the CLI and check your balance.

`migrate-to-parallel` updates an application's own web-data integration. It uses the appropriate Parallel API or SDK and needs `PARALLEL_API_KEY` only for an explicitly authorized live smoke test.

To preview the CLI without a global install, run `npx --yes parallel-web-cli@latest search --help` or `uvx --python 3.12 --from parallel-web-tools parallel-cli extract --help`. Both commands show help without signing in. Use `uvx` on Windows arm64 or if `unzip` is missing on macOS or Linux.

## Installation

### Agent Skills

Use `parallel-cli` to install skills into Cursor, Cline, GitHub Copilot, and other compatible agents.

```bash
# Install all Parallel skills
parallel-cli skills install
```

### Claude Code

Available as a [Claude Code Plugin Marketplace](https://code.claude.com/docs/en/discover-plugins).

```bash
/plugin marketplace add parallel-web/parallel-agent-skills
/plugin install parallel
# restart Claude Code before continuing!
```

After restarting, run `/mcp` to inspect the plugin-provided `parallel-search`
server. Search, Fetch, and Decisions support anonymous use. Research requires
Parallel sign-in; in clients that support tool-level authentication, requesting
Research prompts you to connect your account. Once signed in, all authenticated
MCP calls are billed at [Parallel API rates](https://parallel.ai/pricing).

Some Claude clients do not complete tool-level sign-in or expose Research
before authentication. If that happens, use the connection's sign-in control.
If the server supplies an authenticated fallback URL, review the account and
billing implications before switching to it. Do not silently change endpoints
or add a duplicate server. See the setup skill for the explicit-login fallback.

Upgrading from v0.10.0 moves the Claude plugin to Parallel MCP at
`https://mcp.parallel.ai/mcp/claude`. Update the plugin, fully exit Claude Code,
and start a fresh session. Existing conversations can retain old tool arguments
after `/reload-plugins`; if a call rejects `model_name` or `session_id`, start a
fresh session and use the current schema. An old endpoint's login may not carry
over. If you previously added a separate Parallel connection, verify the new
one works before disabling the duplicate.

For the CLI-backed skills (deep research, enrichment, FindAll, Monitor), install
and authenticate the CLI:

```bash
# this will install/update CLI and authenticate if not done already
/parallel:parallel-cli-setup
```

### OpenAI Codex

Install the Parallel plugin:

```bash
codex plugin marketplace add parallel-web/parallel-agent-skills
codex plugin add parallel@parallel-web
```

Restart Codex and check `/mcp` for `parallel-search`. Search and Fetch work
without a Parallel account. For an existing plugin installation, see the
[upgrade steps](skills/parallel-search-setup/SKILL.md#codex-and-antigravity-plugins).

For a skills-only installation, run the built-in skill installer inside Codex:

```text
$skill-installer parallel-web/parallel-agent-skills
```

For CLI-backed skills, run the setup skill to install and authenticate the CLI:

```text
/parallel:parallel-cli-setup
```

### Google Antigravity

Install this repository's Antigravity package with the Antigravity CLI:

```bash
git clone https://github.com/parallel-web/parallel-agent-skills.git
cd parallel-agent-skills
agy plugin install ./plugins/antigravity/parallel
```

This package provides free web search and page fetching without a Parallel account,
API key, or local Parallel CLI. For project-local installation, validation,
example prompts, and removal, see the [Antigravity package README](plugins/antigravity/parallel/README.md).

## CDN and discovery

A human + machine-readable catalog is published at [skills.parallel.ai](https://skills.parallel.ai).

Useful endpoints:

- [skills.parallel.ai](https://skills.parallel.ai) — human-friendly catalog and install instructions
- [skills.parallel.ai/index.json](https://skills.parallel.ai/index.json) — machine-readable skill index
- `https://skills.parallel.ai/<skill>/SKILL.md` — live raw skill file
- `https://skills.parallel.ai/<skill>/manifest.json` — file manifest + checksums
- `https://skills.parallel.ai/<skill>/versions.json` — release history for that skill
- `https://skills.parallel.ai/archives/<skill>/<version>.zip` — immutable GitHub Release archive via CDN redirect

## Skills

Skills follow the [Agent Skills](https://agentskills.io/specification) specification. Skills bundled with the Claude plugin also work as Claude Code slash commands.

| Skill                        | Description                                               |
| ---------------------------- | --------------------------------------------------------- |
| **parallel-search-setup**    | Verify and troubleshoot Parallel MCP; sign in for Research     |
| [**parallel-mcp-setup**](standalone-skills/parallel-mcp-setup/SKILL.md) | Connect Bifrost to authenticated Parallel MCP. Available separately and in Codex. |
| **parallel-web-search**      | CLI-backed search for explicit CLI use or when MCP is unavailable |
| **parallel-web-extract**     | CLI-backed extraction for explicit CLI use or when MCP is unavailable |
| **parallel-decide**          | CLI-backed yes/no, choice, and score answers grounded in current web evidence |
| **parallel-api**             | Build on the Parallel API: choose an API, set up the key, write the integration, fix errors |
| **parallel-search-evaluation** | Benchmark web search providers on your own workload. |
| **parallel-deep-research**   | Comprehensive research and analysis                       |
| **parallel-data-enrichment** | Enrich lists of companies, people, products               |
| **parallel-findall**         | Discover entities matching a natural-language description |
| **parallel-monitor**         | Continuously track the web for changes (with webhooks)    |
| **parallel-web-monitor**     | Create and read monitors through MCP `web_monitor` tools; only works when signed in |
| **parallel-memory**          | Recall and manage saved Parallel runs                     |
| **migrate-to-parallel**      | Migrate Exa, Tavily, Perplexity, or Firecrawl integrations to Parallel |
| **parallel-cli-setup**       | Install/update CLI, authenticate, and handle balance      |
| **status**                   | Check running research task status                        |
| **result**                   | Get completed research task result                        |

## Examples

```text
/parallel:parallel-web-search latest React 19 features
/parallel:parallel-search-evaluation compare search providers on production questions
/parallel:parallel-web-extract https://docs.parallel.ai
/parallel:parallel-decide Will it rain in San Francisco tomorrow?
/parallel:parallel-deep-research competitive landscape of AI code assistants
/parallel:parallel-data-enrichment Apple, Microsoft, Google - get CEO names
/parallel:parallel-findall AI startups that raised Series A in 2026
/parallel:parallel-monitor track price changes for the iPhone 16 Pro
/parallel:parallel-memory retrieve past research about AI code assistants
/parallel:parallel-api add Parallel web search to this app
/parallel:migrate-to-parallel migrate this app from Tavily to Parallel
/parallel:migrate-to-parallel migrate this app from Perplexity to Parallel
/parallel:migrate-to-parallel migrate this app from Firecrawl to Parallel
/parallel:parallel-cli-setup
```

## Accounts, billing, and free access

### Claude

The Claude plugin connects to
`https://mcp.parallel.ai/mcp/claude`.
Search, Fetch, and Decisions accept anonymous calls. Research requires OAuth
and usable account credits. After sign-in, authenticated calls are billed under
your account's [pricing and limits](https://parallel.ai/pricing). Manage balance
and usage at [platform.parallel.ai](https://platform.parallel.ai).

MCP research returns a cited answer. The existing deep-research skill continues
to run asynchronous Task API reports through the CLI; it is a separate workflow.

### Codex and Antigravity

Both plugins use the default tools from Parallel MCP. Search and Fetch work
without an account, API key, or login, subject to free-tier rate limits. The
free tier is intended for personal agents, hobby projects, and exploration.

For higher limits, usage analytics, and production workloads, add an
authenticated connection. Follow the [Parallel MCP installation guide](https://docs.parallel.ai/integrations/mcp/installation)
and use [`parallel-search-setup`](skills/parallel-search-setup/SKILL.md) to switch
from the bundled anonymous connection. Authenticated calls are billed to your
account under [Parallel API pricing](https://parallel.ai/pricing).

The CLI-backed skills are separate: deep research, enrichment, FindAll, and
Monitor run through `parallel-cli` against your own funded Parallel account and
are billed as ordinary API usage.

## Privacy and terms

Parallel hosts the MCP service. Tool arguments sent to Parallel can include
objectives, search queries, requested URLs, research questions, decision inputs,
and optional session and model metadata. Parallel also receives standard
connection and MCP client metadata.
This data is handled under the
[Customer Terms](https://parallel.ai/customer-terms) and
[Privacy Policy](https://parallel.ai/privacy-policy). The MCP server does not
automatically receive the rest of your conversation or local files, but an agent
can include context in tool arguments when it is relevant. Do not send secrets,
credentials, or sensitive local content through MCP tools.

The CLI-backed skills run `parallel-cli` locally using credentials you have
already configured. They send task inputs to Parallel's API under the same terms.

Claude uses OAuth when account access is needed. Codex and
Antigravity retain anonymous MCP connections. No bundled connection forwards
CLI credentials. CLI-backed skills authenticate separately to Parallel through
`parallel-cli`; the setup skill can check authentication status and start the
CLI's sign-in flow.

Migration examples describe authentication for the application being migrated.
Provider credentials shown in scanner tests are synthetic source-code fixtures,
not real keys or live requests. Neither those examples nor the test fixtures run
automatically when the plugin loads.

## Support and security

- **Questions and bugs:** [open an issue](https://github.com/parallel-web/parallel-agent-skills/issues) with your client, version, and error message (leave out API keys and other credentials), or see the [documentation](https://docs.parallel.ai/home).
- **Product support:** contact Parallel at [support@parallel.ai](mailto:support@parallel.ai).
- **Security concerns:** report privately to [support@parallel.ai](mailto:support@parallel.ai) — see [SECURITY.md](SECURITY.md). Please don't file security reports as public issues.

## Contributing

See [MAINTAINERS.md](MAINTAINERS.md) for maintainer workflows, release process, and dev setup.

## Resources

- [Documentation](https://docs.parallel.ai/home)
- [API Platform](https://platform.parallel.ai)
- [parallel-cli](https://github.com/parallel-web/parallel-web-tools)
- [Pricing](https://parallel.ai/pricing)

## Local Development

**Claude Code:**

```bash
git clone https://github.com/parallel-web/parallel-agent-skills.git
claude --plugin-dir /path/to/parallel-agent-skills
/parallel:parallel-cli-setup
```

**Codex:**

```bash
git clone https://github.com/parallel-web/parallel-agent-skills.git
cd parallel-agent-skills
codex
# Skills are auto-discovered via .agents/skills/
```

## License

MIT
