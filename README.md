# QR desktop — skills & plugin

Two portable agent skills plus a bundled Windows desktop app.

| Skill | What it does |
|---|---|
| `qr-scan` | Reads QR codes, barcodes, Data Matrix and Aztec symbols from image files; reports WeChat/Alipay private codes as undecodable |
| `windows-app-control-blocked` | Diagnoses and works around "An Application Control policy has blocked this file" / 「智能应用控制已阻止可能不安全的文件」 |

One directory, three hosts. `skills/` is identical for all of them; only the manifests differ.

```
plugin/
├── skills/                        # shared source of truth
│   ├── qr-scan/{SKILL.md, scripts/scan.py, lib/}
│   └── windows-app-control-blocked/{SKILL.md, scripts/diagnose.ps1}
├── .claude-plugin/plugin.json     # Claude Code plugin
├── plugin.json                    # Codex plugin (agent-plugins 1.0.0 layout)
├── .codex-plugin/plugin.json      # Codex compatibility layout
├── package.json                   # DeepSeek Harness bundle (dsh.bundle.patch)
├── cordis.patch.yml               # DSH bundle patch
├── lib/index.js                   # DSH skill provider
├── locale/{en,zh}.json            # DSH display metadata
├── icon.svg · docs/DETAIL.md      # DSH icon and detail page
├── AGENTS.md                      # Codex project instructions
└── README.md
```

## Host matrix

| | Claude Code | Codex CLI | DeepSeek Harness |
|---|---|---|---|
| Plugin manifest | `.claude-plugin/plugin.json` | `plugin.json` / `.codex-plugin/plugin.json` | `package.json` → `dsh.bundle.patch` |
| Project skills dir | `.claude/skills/` | `.agents/skills/` | `.agents/skills/` (rank 200) or `.dsh/skills/` (rank 100) |
| User skills dir | `~/.claude/skills/` | `~/.agents/skills/` | `~/.dsh/skills/` or `~/.agents/skills/` |
| Permanent instructions | `CLAUDE.md` | `AGENTS.md` | — |

`.agents/skills/` is the overlap between Codex and DSH: files placed there are picked up by both without any plugin install.

## Install — any host, no plugin system

```
python tools/sync_skills.py           # into ./.agents/skills  (Codex + DSH, project scope)
python tools/sync_skills.py --user    # into ~/.agents/skills (Codex + DSH) and ~/.claude/skills (Claude)
```

Rerun after editing anything under `plugin/skills`. Claude Code and DSH pick up changes on the next turn; a Codex session may need a restart to reload its skill list.

## Install — Claude Code plugin

```
claude --plugin-dir "D:/ProjectsJoe/desktop_qr_scanner/plugin"     # try it for one session
claude plugin validate "D:/ProjectsJoe/desktop_qr_scanner/plugin"  # optional check
```

Claude reads `.claude-plugin/plugin.json` (only `name` is required) and every `skills/*/SKILL.md`. Inside the plugin the skills appear as `qr-desktop:qr-scan`. To publish, put a `.claude-plugin/marketplace.json` in the repository root and add the repository with `claude plugin marketplace add`.

## Install — Codex CLI plugin

```
codex plugin marketplace add <owner>/<repo>       # when this directory is published as a repository
```

For local use, the simplest path is the project-scope copy above: Codex walks up from the working directory and loads `.agents/skills/` at every level, so running Codex in this repository is enough.

## Install — DeepSeek Harness bundle

Plugins → **Add plugin** → select this directory. DSH reads `package.json` → `dsh.bundle.patch` → `cordis.patch.yml`, then `lib/index.js` registers both skills through `ctx.skills.registerProvider`.

Skill text is read from `skills/` on every catalog refresh, so editing a `SKILL.md` takes effect without reinstalling the bundle. For the plugin market, the only requirement is the `dsh.bundle` field plus `engines.dsh`, both present here; a market index is a separate JSON file, not part of this package.

## Published

| | |
|---|---|
| Repository | https://github.com/elliott828/dsh-plugin-qr-desktop |
| Market index | https://raw.githubusercontent.com/elliott828/dsh-plugin-qr-desktop/main/market/index.json |
| Source type | `git`, pinned to a commit (no npm account involved) |

Add the index in DSH under **Plugins → Experimental plugins → Custom plugin indexes**, then install the entry from the **Discover** tab. The index pins `source.commit`, so pushing new commits is not enough — the index has to be regenerated:

```
python tools/prepare_publish.py     # rebuild publish/ from plugin/
cd publish && git add -A && git commit -m "release: 1.0.1" && git push
python tools/make_market_index.py   # re-pin the index to the new commit
cd publish && git add -A && git commit -m "market: re-pin" && git push
```

Bump `version` in both `plugin/package.json` and the `versions[]` entry when the change is user-visible.

## Frontmatter discipline

Both `SKILL.md` files carry only `name` and `description` — the intersection of all three hosts:

- `name` must be kebab-case and **identical to the parent directory**, 1–64 characters.
- `description` is capped at 1024 characters; it is the only thing a host shows before loading the skill, so every trigger phrase lives there.
- `when_to_use` (Claude) and `whenToUse` (DSH) are deliberately unused: they disagree on spelling, and an unrecognised key is fatal on some hosts. Trigger wording belongs in `description`.
- `allowed-tools`, `shell`, `model` and friends are Claude-only. They are omitted rather than risk a strict parse failure elsewhere.

`tools/check_skills.py` enforces the first three rules.

## Requirements and verification

- Python 3.9+ with Pillow. zxing-cpp ships in `skills/qr-scan/lib` for Windows x64; elsewhere `pip install zxing-cpp`.
- PowerShell 5.1+ for the diagnostic script (read-only apart from a temporary probe file).

```
python skills/qr-scan/scripts/scan.py ../samples/01-网址.png --json
powershell -NoProfile -ExecutionPolicy Bypass -File skills/windows-app-control-blocked/scripts/diagnose.ps1 -Probe
```

The first prints a JSON array containing the URL; the second prints the Smart App Control state and a launch-test verdict.
