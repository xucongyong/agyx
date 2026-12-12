# agyx

English | [简体中文](README.zh-CN.md)

Run multiple Google accounts side by side with the official Antigravity CLI (`agy`, macOS & Linux). Each profile gets its own login and settings while keeping your **real `HOME`** and sharing conversations, history, brain, skills, and MCP config. Plain `agy` and your system keyring stay untouched.

POSIX `sh`, zero runtime dependencies.

![agyx](assets/demo.svg)

## Install

Install [the official `agy`](https://antigravity.google/docs/cli/overview) (`>= 1.5.16`) first, then clone this repository and run the installer:

```sh
# 1. Install official agy (>= 1.5.16)
curl -fsSL https://antigravity.google/cli/install.sh | bash

# 2. Download this repository and install agyx
git clone https://github.com/xucongyong/agyx.git
cd agyx
sh scripts/install.sh
```

The installer copies `bin/` and `runtime/` into `~/.local/lib/agyx` and symlinks `~/.local/bin/agyx` (add `~/.local/bin` to your `PATH` if it is not already there; agyx never edits shell startup files). To install the symlink into a custom directory (for example `~/.bin`), run:

```sh
sh scripts/install.sh --bin-dir "$HOME/.bin"
```

To upgrade later, pull the latest commits and re-run the installer (`~/.local/share/agyx` profile data is never touched; `agyx update` passes straight through to `agy update`):

```sh
cd agyx
git pull
sh scripts/install.sh
```

## Usage

```sh
agyx profile login work            # create profile and sign in (first login becomes default)
agyx profile login personal
agyx profile default work          # show or set the default profile
agyx profile list                  # list profiles and accounts
agyx profile usage                 # quota for the default profile
agyx profile usage personal        # quota for one profile
agyx profile usage --all --json    # every profile's quota, in parallel, as JSON
agyx profile current               # which profile a launch would use
agyx profile rename personal me    # rename a profile in place, keeping its login (alias: mv)
agyx profile remove personal       # move a profile to the Trash (alias: rm)

agyx                               # launch the profile with the most 5-hour quota left
agyx -y                            # launch with --dangerously-skip-permissions (alias: --yolo)
agyx -y -c                         # continue the latest conversation with --dangerously-skip-permissions
agyx --profile work -y -c          # specific profile + skip permissions (-y can also come before --profile)
AGYX_AUTO=0 agyx                   # turn off auto-selection: launch the default profile
agyx --profile personal -p "hi"    # launch a specific profile
agyx --profile work -c             # continue the latest conversation
agyx --profile work -r <id>        # resume a specific conversation
AGYX_PROFILE=work agyx models      # select profile via environment variable

agyx -h                            # show agyx help (including auto-selection and -y/--yolo)
agyx doctor                        # check installation, permissions, and links
agyx uninstall                     # move agyx data to Trash and uninstall
```

Profile precedence: leading `--profile NAME` > `AGYX_PROFILE` > automatic (most 5-hour quota) > default. Profile names match `[a-z][a-z0-9_-]{0,31}` (`profile`, `doctor`, and `uninstall` are reserved). Leading `-y` / `--yolo` expands to `agy`'s `--dangerously-skip-permissions`. Any other arguments pass straight through to `agy`. `agyx profile usage` runs agy's `/usage`.

### Skip-permissions shorthand (`-y` / `--yolo`)

To avoid typing `--dangerously-skip-permissions` on every launch (without modifying the official `agy` binary), pass `-y` or `--yolo` anywhere in top-level `agy` launch flags:

- `agyx -y`, `agyx -y -c`, `agyx -c -y`, `agyx --yolo -c`, `agyx --profile work -c -y`, and `agyx -y --profile work -c` all expand to `--dangerously-skip-permissions`;
- automatically deduplicated if `--dangerously-skip-permissions` is also present;
- never expands values of value-taking flags (e.g. `agyx -p "-y"`), anything after `--` (e.g. `agyx -- -y`, `agyx -c -- -y`), or subcommand arguments (e.g. `agyx mcp ...`);
- does not conflict with `-y` (`--yes`) on management commands such as `agyx profile remove NAME -y` or `agyx uninstall -y`.

### Automatic quota selection

With no `--profile` and no `AGYX_PROFILE`, `agyx` first runs one `usage --all` query (one native agy per logged-in profile, 7-10 s) and launches the profile with the **highest `Gemini Models` / `Five Hour Limit Remaining` percentage**:

- the 5-hour window only; weekly and `Claude and GPT models` are ignored;
- a profile at 0% is skipped (it cannot work right now); if every profile is at 0%, or the query or parse fails, the default profile is used;
- ties go to the default profile, so repeated launches stay put;
- `--profile NAME` and `AGYX_PROFILE` always win; `AGYX_AUTO=0` turns the feature off entirely;
- the launch prints the whole `usage --all` table on stderr, marks the deciding row with `<== Gemini 5h highest`, reports any failed/expired profiles with their email and suggested fix (re-login vs. proxy/network check), and ends with `picked NAME (email, ...)`; an explicit `--profile` skips the query entirely;
- each profile's `/usage` probe times out after 25s by default (`AGYX_USAGE_TIMEOUT=25`, `0` disables) so a hung verification/network error never blocks healthy profiles;
- interactive terminal launches announce `agyx: using profile NAME (email)` and set the terminal tab/window title so you always know which account triggered a browser sign-in or verification;
- `agyx profile current` reports the same pick (`"source":"auto"` with `--json`).

### Agentic IDEs & Multiplexers (Herdr, Zed, JetBrains, T3 Code)

Point the tool's `agy` binary path to `~/.local/share/agyx/agy` (the stable shim entry that survives upgrades). Select a profile by setting `AGYX_PROFILE=work` in the environment or passing leading `--profile work` before `agy` / `agy acp` arguments; without either, it auto-selects the profile with the most 5-hour quota left (set `AGYX_AUTO=0` to use the default instead).

### For AI agents and scripts

- `--json` on `profile list | current | default | usage | remove` and `doctor` prints one JSON document on stdout; on failure it prints `{"ok":false,"error":{"code","message","hint"}}`. Without `--json`, stdout carries only data and notes go to stderr.
- Exit codes: `0` ok, `1` error (or `doctor` found issues), `2` usage, `3` not set up / no or unknown profile, `4` not logged in, `5` needs a person (a terminal or browser sign-in).
- Nothing waits for input without a terminal: confirmations fail with `5` unless `--yes` (or `AGYX_ASSUME_YES=1`). `agyx profile login` always needs a person.
- `agyx profile usage --all --json` checks every logged-in profile in parallel (about 10 s): `[{"profile","ok","limits":[{"group","window":"5h|weekly","remaining","resets_at"}]}]`.
- Every subcommand has `--help` with its JSON shape and exit codes, e.g. `agyx profile usage --help`.

## How it works & paths

- **Data directory (`${AGYX_DATA_DIR:-~/.local/share/agyx}`):** asked once on first write (`AGYX_ASSUME_YES=1` skips prompts). Holds the `agy` app entry, `default`, and `profiles/<name>/`.
- **Shared vs. private:** conversations, `history.jsonl`, `conversation_summaries.db`, `brain`, `skills`, and `mcp` link to `~/.gemini/antigravity-cli/`. Tokens, `settings.json`, `installation_id`, `cache/`, `daemon/`, `persistent_terminals/`, and native `log/` stay private per profile. If a shared entry drifts, the next launch asks once before merging and moving displaced copies to the OS Trash.
- **Isolation:** `agy` is `exec`d directly with `--app_data_dir` pointing at the profile directory and `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` across all platforms (macOS, Linux, desktop, SSH, and `agy acp`), leaving OS keyrings and shell startup variables (`ZDOTDIR` / `BASH_ENV`) completely untouched.

No shell startup files, `PATH`, or system keychains are modified. Native `agy` is discovered from `PATH` or `~/.local/bin/agy` (`AGYX_REAL_AGY=/path/to/agy` overrides).

## Security & Compliance

- **Not a proxy or account rotator:** `agyx` never reads, extracts, or relays OAuth tokens, never alters network requests or prompts, and never automates account rotation. Every launch `exec`s your unmodified official `agy` binary directly using upstream's own `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` and `--app_data_dir` profile isolation.
- **Local credential storage:** Logins are stored as `0600` token files inside `0700` profile directories — the same format `agy` uses natively on Linux and SSH, with practical security comparable to the login keychain on an encrypted disk (like `~/.ssh` keys). Any process running as your OS user can read them: do not sync `~/.local/share/agyx` or back it up unencrypted, and empty the Trash after `agyx uninstall`.

## Development

```sh
sh test/run.sh
sh test/release.sh
shellcheck -s sh -S warning bin/agy bin/agyx runtime/sync.sh test/run.sh test/release.sh scripts/release.sh scripts/install.sh
```

## License

MIT, see [LICENSE](LICENSE).
