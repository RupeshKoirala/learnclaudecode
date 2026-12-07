---
title: Install and first session
module: Start here
order: 1
summary: Install Claude Code, sign in, run a first session in a project, and learn the handful of commands you will use every day.
time: 25 min
level: Beginner
docs: https://code.claude.com/docs/en/quickstart, https://code.claude.com/docs/en/setup, https://code.claude.com/docs/en/authentication, https://code.claude.com/docs/en/commands, https://code.claude.com/docs/en/cli-reference
---

## The mental picture

Claude Code is a program called `claude` that you start inside a project folder. It talks to a Claude model over the network, and it can read your files and run commands in that folder. Three things have to be in place before any of that works: the program, an account, and a folder.

```text
  1. install            2. sign in                3. start in a project
  +--------------+      +--------------------+    +---------------------+
  | claude       | ---> | subscription, or   | -> | cd my-project       |
  | (one binary) |      | Console account, or|    | claude              |
  +--------------+      | cloud provider     |    |  > your prompt      |
                        +--------------------+    +---------------------+
        ^ updates itself (native install)               ^ /help, /init, /clear ...
```

Think of it like hiring a contractor. Installing is giving them a desk. Signing in decides who pays. The folder you start in is the job site: Claude works on what is there.

## What it is

Claude Code ships as a single native binary. There are several ways to get it, and they differ mainly in how updates arrive.

| Method | Command | Updates |
|---|---|---|
| Native installer (recommended) | `curl -fsSL https://claude.ai/install.sh | bash` on macOS, Linux, WSL. `irm https://claude.ai/install.ps1 | iex` in Windows PowerShell | Automatic, in the background |
| Homebrew | `brew install --cask claude-code` | Manual: `brew upgrade claude-code` |
| WinGet | `winget install Anthropic.ClaudeCode` | Manual: `winget upgrade Anthropic.ClaudeCode` |
| apt, dnf, apk | Signed repositories, see the setup docs | Through your system upgrades |
| npm | `npm install -g @anthropic-ai/claude-code@latest` | Auto-updates when the npm global directory is writable |

The npm package needs Node.js 22 or later to install, but it only downloads the same native binary. The `claude` you run does not use Node.

**System requirements:** macOS 13 or later, Windows 10 1809 or later, Ubuntu 20.04 or later, Debian 10 or later, or Alpine 3.19 or later. You need 4 GB of RAM, an x64 or ARM64 processor, an internet connection, and Bash, Zsh, PowerShell or CMD.

**Accounts.** The free claude.ai plan does not include Claude Code. You need one of these:

| Account | How you sign in | Billing |
|---|---|---|
| Claude Pro, Max, Ultra, Team or Enterprise | Browser login with your claude.ai account | Your plan's usage limits |
| Claude Console | Browser login with Console credentials | Pay per token |
| Amazon Bedrock, Google Cloud's Agent Platform, Microsoft Foundry | Environment variables set before `claude` starts | Your cloud account |

A **session** is one conversation tied to the folder you started in. A **command** is something you type that starts with `/` and is handled by Claude Code itself instead of being sent to the model as a request.

## When to use it

| Situation | Choice | Why |
|---|---|---|
| Your own laptop | Native installer | It keeps itself up to date |
| You manage everything with Homebrew or WinGet | That package manager | One update routine, but you must remember to upgrade |
| Windows with Linux toolchains | Install inside WSL 2 | Linux tools, and sandboxing is supported there |
| Windows-native project | Native Windows install | Git for Windows is optional. Without it, Claude runs shell commands through PowerShell |
| Shared server or CI | apt, dnf, apk, or a pinned version | Updates happen when you decide |
| You have a Claude subscription | Sign in with it | Simplest, and unlocks cloud sessions, Remote Control and Chrome |
| Your company pays per token | Console account | Usage is billed to the organization |
| You do not want a terminal | The Desktop app | Same engine with a graphical interface. See [Surfaces](04-surfaces.html) |

## Worked example

You will install, check the install, and run a first session in a tiny project.

1. Install with the native installer. On macOS, Linux or WSL:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

On Windows PowerShell, run `irm https://claude.ai/install.ps1 | iex` instead. The installer prints no progress while it downloads. Wait for it to finish, then open a new terminal window.

2. Check the version.

```bash
claude --version
```

You should see a version number followed by `(Claude Code)`, such as `2.1.332 (Claude Code)`. If the shell says the command is not found, the install directory is not on your `PATH` yet. The troubleshooting page linked from the setup docs has the fix for each shell.

3. Run the diagnostic. It only reads, and it does not start a session.

```bash
claude doctor
```

Look at the install health lines and the `Auto-updates` line.

4. Make a small project to work in.

```bash
mkdir hello-claude
```

```bash
cd hello-claude
```

Create a file named `greet.py` with this content:

```python
def greet(name):
    return "Hello, " + name


if __name__ == "__main__":
    print(greet("world"))
```

5. Start Claude Code.

```bash
claude
```

On first launch a browser window opens for login. If it does not, press `c` to copy the login URL and paste it into a browser. When the terminal shows `Login successful`, press `Enter`. If Claude Code asks whether you trust this folder, read the dialog and accept. Only accept for folders whose contents you trust.

You now see a prompt, with the version, the current model and the working directory above it.

6. Ask a question. Type this and press `Enter`:

```text
what does this project do?
```

Claude reads `greet.py` on its own and summarises it. You did not have to attach the file.

7. Look at what is available.

```text
/help
```

Then check your account and model:

```text
/status
```

`/status` opens the Settings interface on the Status tab. It shows the version, the model, the account in use, and connectivity. Press `Esc` to close it.

8. Ask for a change:

```text
add a function shout(name) that returns the greeting in upper case, and call it from the main block
```

Claude proposes an edit. Depending on the permission mode shown under the prompt, it either asks you to approve the edit or applies it. If it asks, select **Yes**. Run the file from inside the session by typing `!` first:

```text
! python3 greet.py
```

You should see two greetings, the second in capitals. On Windows, use `python` or `py` if `python3` is not found.

9. Create a project instruction file:

```text
/init
```

Claude writes a `CLAUDE.md`, a Markdown file that is loaded into every future session in this folder. [CLAUDE.md and memory](05-claude-md-memory.html) covers what belongs in it.

10. Start a fresh conversation, then leave.

```text
/clear
```

```text
/exit
```

11. Come back. From the same folder, this reopens the most recent session:

```bash
claude -c
```

Your daily kit is small:

| Command | What it does |
|---|---|
| `/help` | Lists commands |
| `/init` | Writes a starter `CLAUDE.md` for the project |
| `/clear` | Starts a new conversation with empty context. The old one is saved. Aliases: `/reset`, `/new` |
| `/model` | Switches model. See the warning in Common mistakes |
| `/config` | Opens settings. Alias: `/settings` |
| `/status` | Shows version, model, account and connectivity |
| `/resume` | Reopens a saved conversation |
| `/login`, `/logout` | Switch account or sign out |
| `/exit` | Leaves. Alias: `/quit`. Pressing `Ctrl+D` twice also exits |

## Going deeper

### Update channels and version pinning

Native installs follow one of two channels, set with the `autoUpdatesChannel` setting or in `/config` under **Auto-update channel**:

- `latest` (the default): every release as soon as it ships.
- `stable`: a version that is usually about a week old and skips releases with major regressions.

Switching to `stable` can move you **down** to an older version. To switch without the downgrade, also set `minimumVersion` to the version you run now. Updates then refuse to install anything lower.

```json
{
  "autoUpdatesChannel": "stable",
  "minimumVersion": "2.1.332"
}
```

Homebrew ignores this setting and picks the channel by cask name: `claude-code` is stable and `claude-code@latest` is latest. The Linux package repositories pick it by repository URL.

Two environment variables control updates, and they are not the same:

| Variable | Effect |
|---|---|
| `DISABLE_AUTOUPDATER=1` | Stops the background check only. `claude update` and `claude install` still work |
| `DISABLE_UPDATES=1` | Blocks every update path, including manual ones |

`claude update` applies an update now. `claude install stable`, `claude install latest` or `claude install 2.1.118` installs a specific channel or version.

### Which credential wins

If more than one credential is present, Claude Code picks the first of these:

1. Cloud provider credentials, when `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX` or `CLAUDE_CODE_USE_FOUNDRY` is set.
2. `ANTHROPIC_AUTH_TOKEN`, sent as a bearer token. This is for gateways and proxies.
3. `ANTHROPIC_API_KEY`, sent as an API key.
4. The output of an `apiKeyHelper` script from settings.
5. `CLAUDE_CODE_OAUTH_TOKEN`, a long-lived token from `claude setup-token`.
6. Anthropic profile and federation credentials.
7. Your subscription login from `/login`.

The subscription login is last. That is the source of a common surprise: you pay for a plan, but an `ANTHROPIC_API_KEY` left in your shell profile gets used instead, and you are billed per token. In interactive mode Claude Code asks once whether to use the key and remembers your answer. With `claude -p` it always uses the key. `/status` shows which method is active.

### Two doctors

`claude doctor` runs in your shell, reads only, and prints install and settings diagnostics without starting a session. `/doctor` runs inside a session as a bundled skill. It checks installation, settings, extensions and `CLAUDE.md`, proposes fixes, and applies them after you confirm.

### Checking and scripting authentication

- `claude auth status` prints the authentication state as JSON and exits with code 0 when logged in and 1 when not. Add `--text` for a readable version. That makes it usable in scripts.
- `claude auth login --console` signs in with a Console account for API billing instead of a subscription.
- `claude setup-token` prints a one-year OAuth token for CI. It does not save it. You set it as `CLAUDE_CODE_OAUTH_TOKEN` where the job runs. It needs a subscription plan.

### Two accounts on one machine

Each configuration directory has its own settings, session history and login. Point `CLAUDE_CONFIG_DIR` at a second one to stay signed in to two accounts:

```bash
alias claude-work='CLAUDE_CONFIG_DIR=~/.claude-work claude'
```

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Running `claude` in your home directory | Claude treats your whole home folder as the project | `cd` into a project first |
| Leaving `ANTHROPIC_API_KEY` exported while on a subscription | The key is used and billed per token, or fails if it is expired | `unset ANTHROPIC_API_KEY`, then confirm in `/status` |
| Assuming Homebrew or WinGet installs update themselves | You fall behind and new models may refuse to run | Upgrade with the package manager, or set `CLAUDE_CODE_PACKAGE_MANAGER_AUTO_UPDATE=1` |
| Typing `/model sonnet` to try a model once | It is saved as your default for all new sessions | Run `/model` with no argument and press `s` on a row to switch for this session only |
| Using `/clear` to free space in the middle of a task | The conversation context is gone (it can be reopened with `/resume`) | Use `/compact` to keep working with a summary |
| Pasting the PowerShell command into CMD, or the reverse | Errors such as `'irm' is not recognized` or `The token '&&' is not a valid statement separator` | Check the prompt: `PS C:\` means PowerShell |
| Switching to the stable channel without `minimumVersion` | A downgrade to the older stable build | Set both settings together |

## Self-check

```quiz
[
  {"q": "You have a Claude Max subscription and are logged in, but `ANTHROPIC_API_KEY` is also exported in your shell and you approved it when asked. Which credential does an interactive session use?", "options": ["The subscription, because it was set up first", "The API key, because it ranks above the subscription login", "Whichever was used most recently", "Both, alternating per request"], "answer": 1, "why": "The subscription login from `/login` is last in the precedence order. An approved `ANTHROPIC_API_KEY` wins, so usage is billed to the key."},
  {"q": "What is the difference between `claude doctor` and `/doctor`?", "options": ["They are the same command", "`claude doctor` is a read-only shell diagnostic, `/doctor` is an in-session checkup that can apply fixes", "`/doctor` only works on Windows", "`claude doctor` reinstalls Claude Code"], "answer": 1, "why": "`claude doctor` prints diagnostics without starting a session. `/doctor` runs inside a session and can fix what it finds after you confirm."},
  {"q": "A colleague installed with `brew install --cask claude-code` three months ago and never ran another brew command. What is true?", "options": ["They are on the latest release because all installs auto-update", "They are probably on an old version, because Homebrew installs do not auto-update by default", "Homebrew installs cannot be updated at all", "They are on the latest channel"], "answer": 1, "why": "Only native installs update in the background by default. Homebrew needs `brew upgrade claude-code`, and that cask follows the stable channel."},
  {"q": "You want to stop background update checks but still be able to run `claude update` yourself. Which variable do you set?", "options": ["`DISABLE_UPDATES=1`", "`DISABLE_AUTOUPDATER=1`", "`CLAUDE_CONFIG_DIR`", "`ANTHROPIC_MODEL`"], "answer": 1, "why": "`DISABLE_AUTOUPDATER` stops only the background check. `DISABLE_UPDATES` blocks manual updates too."},
  {"q": "What does `/clear` do to the conversation you were in?", "options": ["Deletes it permanently", "Summarises it and keeps going", "Starts a new empty conversation and keeps the old one saved for `/resume`", "Logs you out"], "answer": 2, "why": "`/clear` starts fresh but the previous session stays on disk and can be resumed. `/compact` is the one that summarises and continues."}
]
```

## What was verified

Checked on 2026-12-06.

- **Doc pages read:** `quickstart`, `setup`, `authentication`, `commands`, `cli-reference`, `model-config` (for `/model` saving a default), `permission-modes` (starting mode), `permissions` (workspace trust), all under `https://code.claude.com/docs/en/`.
- **Run locally:** `claude --version` (printed `2.1.332 (Claude Code)`), `claude --help`, `claude doctor --help`, `claude update --help`, `claude auth --help`. The help output confirmed the `doctor`, `update` and `auth login|logout|status` subcommands.
- **Not run:** any installer, `claude doctor` itself, `claude update`, `claude install`, `claude setup-token`, the login flow, and every step inside an interactive session (`/help`, `/status`, `/init`, `/clear`, `/exit`, the edit in step 8). Those steps follow the docs but were not executed for this lesson, so exact screen text may differ.
- **Not tested:** Windows, WSL, Linux package managers, Homebrew, WinGet and npm installs. The `greet.py` file was not run through Claude, only written by hand.
