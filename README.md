# terminal-agent-bench

> Reproducible benchmark harness for terminal-first AI coding agents — Claude Code, OpenAI Codex CLI, Hermes Agent, and Gemini CLI. 30 anonymized real-world tasks graded by executable acceptance criteria. Docker-native.

MIT licensed. Companion code for [Hermes Agent vs Claude Code vs Codex CLI — I Ran 30 Real Tasks on All Three](MEDIUM_URL_PLACEHOLDER).

## Why this exists

SWE-bench is great. It is also not what my clients pay me to do. The tasks here are drawn from real engagement work — bug fixes that touch one file, feature adds that span three, migrations that touch twenty — and graded on whether the final repo state satisfies criteria I would have graded a human engineer against.

Task categories (n=30):

| Category | Count | Examples |
|----------|-------|----------|
| Bug fixes          | 8 | race conditions, off-by-one, unhandled error paths |
| Feature adds       | 6 | webhook signature verification, auth middleware, endpoint add |
| Refactors          | 6 | dedupe retry logic, split god class, migrate to dataclasses |
| Migrations         | 4 | asyncpg → psycopg[async] 3.x, Express → Hono, etc. |
| Investigations     | 6 | "why is P99 spiking at 3:17 AM", "where does this 404 come from" |

## Headline results (April 2026)

Same environment, same prompts, same model tokens.

| Metric | Claude Code | Codex CLI | Hermes Agent |
|--------|-------------|-----------|--------------|
| Completed | 24/30 | 22/30 | 21/30 |
| Median wall time | 4m 20s | 5m 45s | 7m 10s |
| Cost / task | $2.78 | $2.04 | $4.35 |

Category-level winners:

| Workload | Winner |
|----------|--------|
| Bug fixes (single-file) | Claude Code |
| Features (prod-ready) | Codex CLI |
| Small refactors (< 5 files) | Claude Code |
| Large refactors (> 5 files) | **Hermes Agent** |
| Migrations | **Hermes Agent** |
| Investigations | tie (verify manually) |

## Quick start

```bash
# build the sandbox image (Ubuntu 24.04, Python 3.12, Node 22, Rust stable)
docker compose build

# smoke-test one task against one tool
python -m terminal_bench run \
  --task tasks/bug-001-race-cache-writer.json \
  --tool claude-code \
  --out runs/claude-bug-001

# run the full bench against one tool
python -m terminal_bench run-all \
  --tool claude-code \
  --parallel 4 \
  --out runs/claude

# produce the comparison report from finished runs
python -m terminal_bench report runs/ > report.md
```

## Task format

```json
{
  "id": "bug-001-race-cache-writer",
  "category": "bug-fix",
  "description": "Fix the race condition in cache_writer.rs:142 that occurs when two tasks hit refresh_entry() concurrently with the same key.",
  "repo": "https://github.com/AniruddhaPKawarase/cache-writer-bench-repo",
  "baseline_commit": "a3f2c91",
  "wall_clock_budget_s": 900,
  "acceptance": [
    {"kind": "test_passes", "cmd": "cargo test race_regression"},
    {"kind": "no_regression", "cmd": "cargo test"},
    {"kind": "diff_touches_file", "path": "src/cache_writer.rs"}
  ],
  "forbidden": [
    {"kind": "diff_touches_file", "path": "Cargo.toml"}
  ]
}
```

Every task is graded by **running the tools in `acceptance`** inside the sandbox after the agent finishes. No subjective scoring.

## Adding a task

1. Create a task repo (public GitHub repo with the broken baseline).
2. Add a `tasks/*.json` spec pointing at it.
3. Run `python -m terminal_bench validate tasks/<yourfile>.json` — confirms acceptance criteria are well-formed and the baseline commit fails them.
4. Open a PR.

## Contributing different verdicts

If you run the harness and get different numbers than the README claims, that is exactly the contribution I want. Open an issue with your raw `runs/*/result.json` files and the environment delta.

## License

MIT. Author: Aniruddha Kawarase · [LinkedIn](https://linkedin.com/in/aniruddha-kawarase)
