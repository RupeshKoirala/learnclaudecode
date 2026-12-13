---
title: Surfaces
module: Start here
order: 4
summary: Where Claude Code runs: terminal, IDE extensions, the Desktop app, the web, mobile, Chrome and Slack. How they differ, how a session moves between them, and how to choose.
time: 25 min
level: Beginner
docs: https://code.claude.com/docs/en/platforms, https://code.claude.com/docs/en/vs-code, https://code.claude.com/docs/en/jetbrains, https://code.claude.com/docs/en/desktop, https://code.claude.com/docs/en/claude-code-on-the-web, https://code.claude.com/docs/en/remote-control, https://code.claude.com/docs/en/chrome
---

## The mental picture

A **surface** is a place where you talk to Claude Code: a terminal, an editor panel, a desktop window, a browser tab, a phone. The engine behind them is the same. Two questions tell the surfaces apart:

1. **Where does the work run?** On your machine, or on a cloud machine.
2. **Where do you type?** That can be a different device from where the work runs.

```text
                 WORK RUNS ON YOUR MACHINE          WORK RUNS IN THE CLOUD
               +-----------------------------+   +-------------------------+
  you type     | Terminal (CLI)              |   | Web: claude.ai/code     |
  here   --->  | VS Code / JetBrains         |   | Mobile app (Code tab)   |
               | Desktop app                 |   | claude --cloud "task"   |
               +-----------------------------+   +-------------------------+
                     ^             |                  |
   Remote Control:   |             |  /desktop        |  --teleport
   steer a local     |             v                  v
   session from     phone      Desktop app       your terminal
   a browser or phone
```

Think of a document. You can open it at your desk or on your phone, and the copy either lives on your laptop or in a shared drive. The second fact decides what happens when you close the lid.

## What it is

| Surface | Runs where | What is distinctive |
|---|---|---|
| Terminal (CLI) | Your machine | The full feature set. Scripting with `claude -p` and third-party providers are available here |
| VS Code extension | Your machine | A graphical panel in the editor: inline diffs, at-mentions with line ranges, a rewind button on messages. Also installs in Cursor and other forks |
| JetBrains plugin | Your machine | Runs the `claude` CLI in the IDE terminal and adds the IDE diff viewer and selection sharing |
| Desktop app | Your machine, an SSH host, or the cloud | The **Code** tab of the Claude Desktop app: visual diff review, app preview, several sessions side by side in a sidebar |
| Web | Anthropic-managed cloud machine | `claude.ai/code`. Clones your repository from GitHub. Keeps running after you close the tab |
| Mobile | Nothing runs on the phone | The **Code** tab in the Claude app for iOS and Android. A window onto cloud sessions and Remote Control sessions |

Three more things are **integrations**, not places to code. They connect Claude Code to another tool.

| Integration | What it does |
|---|---|
| Chrome | With the Claude in Chrome extension, a CLI session can drive your browser to test pages and read the console. Start with `claude --chrome` |
| Slack | Mention `@Claude` in a channel to hand it a task. Available on Team and Enterprise plans, and the work runs in a sandbox, not on your computer |
| GitHub Actions and GitLab CI/CD | Run Claude in a pipeline, on pull requests or issues. See [GitHub and CI](19-github-ci.html) |

The local surfaces share configuration. Your `CLAUDE.md` files, settings, MCP servers, hooks and skills apply in the terminal, the IDE extensions and the Desktop app.

## When to use it

| Situation | Pick | Why |
|---|---|---|
| You live in the terminal, or you want every feature | CLI | Nothing is missing here |
| You want to see diffs inline and stay in your editor | VS Code extension | Graphical review without leaving the file |
| You use IntelliJ, PyCharm, WebStorm or another JetBrains IDE | JetBrains plugin with the CLI | Diffs open in the IDE's own viewer |
| You prefer a window to a terminal, or run several sessions at once | Desktop app | Sidebar of sessions and visual review |
| A long task should keep going with your laptop closed | Web, or `claude --cloud` | It runs on a cloud machine |
| You want to check on or steer work away from your desk | Mobile app, or Remote Control | A phone is enough |
| The work needs your local files, tools or database | Any local surface, plus Remote Control if you leave | A cloud machine cannot see your laptop |
| Your repository is not on GitHub | A local surface | Cloud sessions normally clone from GitHub |
| Scripts, CI, automation | CLI with `-p` | See [Headless mode](17-headless.html) |
| You use Bedrock, Google Cloud or Foundry | CLI or an IDE extension | Cloud sessions and Remote Control need a claude.ai subscription login |

## Worked example

You will start a session in the terminal, steer it from another device, and hand it to the Desktop app. Steps 3 to 5 need a Claude subscription login. Step 6 needs the Desktop app. Skip what you do not have.

1. Start a named session in a project folder, such as `hello-claude` from [Install and first session](01-install-first-session.html).

```bash
claude -n surfaces-demo
```

2. Give it something to remember.

```text
read greet.py and tell me in one sentence what it does
```

3. Make the session reachable from other devices.

```text
/remote-control
```

The first time, a dialog asks you to confirm. Select **Enable Remote Control**. Claude Code then shows a session URL, and the session also appears in the list at `claude.ai/code`.

4. Open the URL on your phone or in another browser, signed in to the same claude.ai account. You see the same conversation. Type there:

```text
now add a docstring to greet
```

Look back at your terminal. The work is happening there, on your machine. The conversation stays in sync on every connected device, and permission prompts are forwarded to the remote one.

5. Understand the limit. If you close the terminal window, the session goes offline. Remote Control is a window onto a process on your machine. It does not move the process.

6. Hand the session to the Desktop app. If you closed the terminal in step 5, start the session again with `claude -c` from the same folder. Then type:

```text
/desktop
```

The session opens in the Desktop app's Code tab with its history. You can review the docstring edit there as a visual diff.

7. Go the other way from an IDE. Sessions started in the VS Code extension are saved in the same history as CLI sessions. In a terminal in the same folder, list them:

```bash
claude --resume
```

Pick the session from the list to continue it in the terminal.

8. Optional, and it needs a GitHub repository connected to your account. Start a **new** session in the cloud from your terminal:

```bash
claude --cloud "run the tests and fix any failures"
```

Later, pull that cloud session down to your terminal:

```bash
claude --teleport
```

## Going deeper

### The handoff map

| From | To | How | What moves |
|---|---|---|---|
| CLI | Phone or browser | `/remote-control`, or `claude --remote-control` | Nothing moves. You steer the local process remotely |
| CLI | Desktop app | `/desktop`, or `claude --desktop --continue` | The session, with history |
| CLI | Cloud | `claude --cloud "task"` | Only the task text. It is a new session |
| Cloud | CLI | `claude --teleport`, or `/teleport` in a session | A copy of the conversation, on the session's branch |
| Desktop app | Cloud | **Continue in cloud** in the session menu | The session |
| VS Code | CLI | `claude --resume` in the same folder | The session, with history |

From the CLI, the cloud handoff is one-way. You can pull a cloud session down with `--teleport`, but you cannot push an existing terminal session up. `--cloud` always creates a new session. The older `--remote` flag is a deprecated alias for `--cloud`.

### What cloud sessions need

The cloud machine clones your GitHub remote at your current branch. It does not see your local checkout. Push your commits first, or the session starts from old code.

Teleport has its own requirements: a clean git state, the same repository (not a fork), the cloud session's branch pushed to the remote, and the same claude.ai account. `claude --resume` does not list cloud sessions. Use `--teleport` for those.

Cloud sessions share your plan's rate limits with everything else you do. There is no separate charge for the machine.

### What Remote Control needs and exposes

- A claude.ai subscription login. API keys, Bedrock, Google Cloud, Foundry and a custom `ANTHROPIC_BASE_URL` do not work.
- Your machine awake and the `claude` process running. Over SSH, run it inside tmux or screen.
- Outbound HTTPS only. It opens no inbound ports on your machine.
- While connected, the transcript is stored on Anthropic's servers so the other device can show it.

`claude remote-control` (short form `claude rc`) runs a server that accepts several sessions started from the web or phone. `--spawn worktree` gives each one its own git worktree. [Worktrees and parallel work](16-worktrees-parallel.html) explains why that matters. A [project](24-projects.html) uses the same server to run a thread on your computer.

### VS Code and JetBrains are built differently

The VS Code extension bundles its own private copy of the CLI and does **not** put `claude` on your `PATH`. Installing the extension does not give you a `claude` command in the terminal. Install the CLI separately for that. The extension needs VS Code 1.94 or later. It supports a subset of commands, and the `!` shell shortcut is not available in its panel.

The JetBrains plugin is the opposite. It does not bundle the CLI. You install `claude` yourself, and the plugin connects it to the IDE. From a terminal outside the IDE, run `/ide` in a session to connect. With JetBrains remote development, install the plugin on the remote host, not the local client.

In both, `Cmd+Esc` on macOS or `Ctrl+Esc` on Windows and Linux opens or focuses Claude Code.

### What the Desktop app leaves out

The Desktop app's Code tab has no `dontAsk` permission mode, no agent teams, and no `--print` mode. Those are CLI features. It adds things the CLI lacks: computer use, SSH sessions, and a selector for cloud environments. It is available on macOS and Windows, with Linux in beta.

### Chrome uses your real browser

`claude --chrome` connects to Chrome, Edge or another Chromium browser through the Claude in Chrome extension. It uses your existing browser profile, so Claude can reach any site you are logged in to. It pauses and asks you to take over at login pages and CAPTCHAs. It needs a claude.ai login, does not work from WSL, and adds to context use when enabled by default. Use `--no-chrome` to turn it off for a session. [Security](20-security.html) covers the risks of giving an agent a logged-in browser.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Expecting `claude --cloud` to continue your current terminal session | A new session starts with none of your conversation | Put what matters in the task text, or use Remote Control to keep the local session |
| Running `claude --cloud` with unpushed commits | The cloud machine works on older code | Push the branch first |
| Closing the laptop during a Remote Control session | The session is unreachable while the laptop sleeps, because it runs there. It reconnects when the machine wakes | Keep the machine awake, or use a cloud session |
| Installing only the VS Code extension and typing `claude` in a terminal | `command not found` | Install the CLI as well |
| Installing only the JetBrains plugin | Nothing runs, because the plugin needs the CLI | Install the CLI, then restart the IDE |
| Looking for a cloud session in `claude --resume` | It is not listed | Use `claude --teleport` |
| Trying Remote Control with an API key | It refuses | Sign in with a claude.ai subscription through `/login` |
| Using `--remote` from an old tutorial | It still works, but it is deprecated | Use `--cloud` |

## Self-check

```quiz
[
  {"q": "You are an hour into a terminal session and want it to continue on a cloud machine with the full conversation. What can the CLI do?", "options": ["`claude --cloud` moves the session and its history to the cloud", "Nothing moves an existing terminal session to the cloud. `claude --cloud` starts a new session from a task description", "`claude --teleport` uploads it", "`/remote-control` moves it to the cloud"], "answer": 1, "why": "From the CLI the handoff is one-way: cloud to terminal. `--cloud` creates a new session, and Remote Control only steers the local one."},
  {"q": "During a Remote Control session you steer from your phone, where do file edits and commands run?", "options": ["On the phone", "On Anthropic's cloud machine", "On the machine where you started `claude`", "In the browser tab"], "answer": 2, "why": "Remote Control is a window onto a local process. The machine and the `claude` process must stay running."},
  {"q": "You installed the Claude Code extension in VS Code. In a separate terminal, `claude --version` says command not found. Why?", "options": ["The extension is broken", "The extension bundles a private copy of the CLI and does not add `claude` to your `PATH`", "VS Code must be restarted twice", "The CLI only works on macOS"], "answer": 1, "why": "The VS Code extension ships its own CLI for internal use. Install the CLI separately to use `claude` in a terminal."},
  {"q": "You run `claude --cloud \"fix the failing test\"` right after making three local commits you have not pushed. What does the cloud session see?", "options": ["Your local checkout, including the three commits", "Your GitHub remote at the current branch, without the three commits", "An empty repository", "Only the files you have open"], "answer": 1, "why": "The cloud machine clones the GitHub remote, not your local checkout. Push first."},
  {"q": "Which requirement applies to both cloud sessions and Remote Control?", "options": ["A JetBrains IDE", "A claude.ai subscription login", "An `ANTHROPIC_API_KEY`", "Docker installed locally"], "answer": 1, "why": "Both need subscription authentication through claude.ai. API keys and third-party cloud providers do not work for them."}
]
```

## What was verified

Checked on 2026-12-06.

- **Doc pages read:** `platforms`, `vs-code`, `jetbrains`, `desktop`, `desktop-quickstart`, `claude-code-on-the-web`, `web-quickstart`, `remote-control`, `mobile`, `chrome`, `commands` (for `/desktop`, `/teleport`, `/remote-control`, `/ide`), all under `https://code.claude.com/docs/en/`. The Slack integration was read at `https://claude.com/docs/claude-tag/overview`, where the docs now call it Claude Tag.
- **Run locally:** `claude --version` (printed `2.1.332 (Claude Code)`) and `claude --help`. The help output lists `--cloud`, `--teleport`, `--remote-control`, `--desktop` and `--chrome`.
- **Not run:** the whole worked example. No interactive session, Remote Control session, cloud session, teleport or Desktop handoff was started for this lesson. Nothing was installed, so the VS Code extension, the JetBrains plugin, the Desktop app, the mobile app and the Chrome extension were not opened.
- **Not tested:** behaviour on Windows and Linux, and plan-by-plan availability. Availability of cloud sessions, Remote Control and Slack depends on your plan and your organization's settings, so check the linked pages for your account.
