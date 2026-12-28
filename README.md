# Skill Compass

**Choose a local agent skill from a short English or Vietnamese task. See the evidence you would need to trust the result.**

[Hướng dẫn tiếng Việt](docs/huong-dan.md) · [Security boundaries](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

This starter is for teams with overlapping agent tools. It turns a small set of
familiar phrases into an inspectable recommendation. It runs offline with
Python 3.11+ and the standard library. Try it without an account, a model,
a package manager or a running agent.

## Try it in a minute

In the repository root, run the following with a trusted [Python installation](https://www.python.org/downloads/).
Use `python3` on Linux or `py -3.11` on Windows if your interpreter has a different name.

```sh
python -I -B -X utf8 skills/skill-compass/scripts/compass.py "Tối ưu truy vấn chậm"
```

```json
{
  "role": "query",
  "lookup": "query-plan",
  "evidence": "Compare query plans and result rows on the same data.",
  "status": "unverified"
}
```

The task suggests a query specialist. The tool has no evidence yet that such
a skill exists. If your team calls its query specialist `team-sql`, explicitly
bind the role and point at a trusted local folder.

```sh
python -I -B -X utf8 skills/skill-compass/scripts/compass.py "Explain this slow SQL query" --root skills --bind query=team-sql
```

This clean checkout returns `missing`. Substitute your own skills root. When
`team-sql/SKILL.md` is a regular file there, the status becomes `candidate`.
The helper only checks the path and file metadata. Confirm the host recognizes
the skill, review its instructions and check permissions before using it.
The helper never reads or executes that skill.

## What the decisions mean

| Request or observation | Decision | Next step |
| --- | --- | --- |
| “Fix a typo in the heading” | `direct` | Make the scoped edit if authorized and inspect the diff. |
| “Fix a typo and deploy” | `clarify` | Establish which actions are actually in scope. |
| “Vẽ sơ đồ rồi kiểm tra điểm nối video” | `clarify` | Separate the two deliverables and their evidence. |
| “Rà soát hợp đồng API” with no root | `unverified` | Check the host's advertised capabilities. |
| A bound folder lacks a marker in the selected root | `missing` | Check other approved locations only if needed. |
| The named folder contains a regular marker | `candidate` | Verify identity and availability before using it. |

Run the helper with `--list` to see all seven roles, example names, phrases
and evidence checks. These are example bindings. The only bundled skill is
[Skill Compass](skills/skill-compass/SKILL.md). Use `-` as the task argument
to supply a short summary through standard input instead of command history.

### Why this design

- **Small context.** Only named metadata is probed. An entire collection of
  instructions need not be loaded for a lookup.
- **Auditable decisions.** Inspect the rules in [one file](skills/skill-compass/scripts/compass.py).
  The matcher folds accents for many Vietnamese phrases and checks the word
  “đừng” before it can be confused with “dùng”.
- **A useful failure mode.** Ambiguous or mixed requests can return `clarify`.
  Phrase rules will miss some paraphrases and may misread negation. These
  labels must never be used to grant permissions or approve risky operations.

## Optional installation

Use a clean demo folder first. Review [install.py](install.py), then run from
the repository root. The commands work in PowerShell or a POSIX shell.
The first command creates a disposable folder in this checkout.

```sh
mkdir .scratch
python -I -B -X utf8 install.py --root .scratch
python -I -B -X utf8 install.py --root .scratch --apply
python -I -B -X utf8 install.py --root .scratch --verify
python -I -B -X utf8 .scratch/skill-compass/scripts/compass.py "Check the PDF layout"
python -I -B -X utf8 install.py --root .scratch --remove
python -I -B -X utf8 install.py --root .scratch --remove --apply
```

A second install of the same version returns `unchanged`. To use a real host,
replace `.scratch` with **one existing directory you control**, outside this
checkout. Keep the original checkout to verify or remove that version.

| Host | Workspace folder | Personal folder |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills) | `.agents/skills` | `~/.agents/skills` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills` | `~/.claude/skills` |
| [Antigravity](https://antigravity.google/docs/skills/) | `.agents/skills` | `~/.gemini/config/skills` |

Folders are relative to the intended workspace or home. Pass a full path to
`--root`. In PowerShell, for example, use `"$HOME/.agents/skills"`. If two
hosts use one workspace folder, install a single copy there. Start a fresh
session and check the host's list before relying on automatic discovery.
These paths describe [Agent Skills](https://agentskills.io/specification)
support in local clients. Hosted chat products can use different mechanisms.

## Reproduce the checks

```sh
python -I -B -X utf8 -m unittest discover -s tests -v
```

The suite tests decisions, privacy of output, isolated installation,
modification conflicts, removal and link handling. It uses disposable local
files. The commands do not call an AI provider.

| Environment | Passed | Skipped |
| --- | ---: | ---: |
| Windows x64 · Python 3.11.9 | 18 | 2 POSIX symlink checks |
| Windows x64 · Python 3.12.15 | 18 | 2 POSIX symlink checks |
| Alpine Linux x86_64 on WSL 2 · Python 3.14.11 | 20 | 0 |

In a disposable workspace, three fresh Codex CLI processes reported zero,
one enabled and zero matching entries via `skills/list` before installation,
after installation and after removal respectively. A separate Windows
junction check rejected both a lookup and an install without writing to the
link target. The other host paths were tested as ordinary directories only.

Two negative controls were checked on separate copies. Removing the
negation guard broke the refusal test. Removing the byte comparison
caused the edited-copy test to catch a false verification. These checks do not measure
a model's actual tool choices, latency or token savings.

## Project and rights

An independent, AI-assisted project maintained by
[wom-sama](https://github.com/wom-sama). The starter includes original code,
instructions and synthetic tests. [MIT](LICENSE) permits reuse, including
commercial use, with the required notices. The license covers this distribution
only. Host products, tools and skills you connect carry their own terms.
