---
title: Projects
module: Scale and automate
order: 24
summary: Hand Claude a stream of related work in one conversation, let it run each task as a parallel cloud thread with shared instructions and memory, and keep the cost and the risk under control.
time: 35 min
level: Intermediate
docs: https://code.claude.com/docs/en/claude-projects, https://code.claude.com/docs/en/agents, https://code.claude.com/docs/en/remote-control, https://code.claude.com/docs/en/cloud-environments
---

## The mental picture

A project is a site office. You talk to one foreman. You drop off jobs as they come in, and the foreman hands each one to a crew, pins the house rules on the wall, and keeps a notebook of decisions. The crews work in their own trailers and report back to the foreman, not to you. A whiteboard by the door shows which jobs are done, which are waiting for your signature and which are still going.

```text
 you ──> project conversation (the coordinator)
            │   reads: project instructions + project memory
            ├──> thread A  (cloud session, own branch, own PR)
            ├──> thread B  (cloud session, own branch, own PR)
            └──> thread C  (on your computer, via Remote Control)

 Overview pane:  Ready for review | Waiting on you | Working | Landing | Idle | Resolved
```

The foreman sees what each crew reports, not every hammer swing. When you need detail, you walk over to the trailer: you open the thread.

## What it is

A **project** is one long-running conversation at `claude.ai/code`, in the Code tab of the desktop app, or in the Claude mobile app. In it, Claude takes the role of **Project coordinator**. You send it work, and it decides what to answer on the spot and what becomes a **thread**. A thread is a whole session with its own context window. It does one piece of work and reports back to the conversation.

Projects are in **public beta** on Pro, Max, Ultra, Team and Enterprise plans. They are not in the terminal CLI, the VS Code extension or the JetBrains plugin, and not through Amazon Bedrock, Google Cloud or Microsoft Foundry.

| Part | What it does |
| --- | --- |
| Project conversation | Takes what you send, routes it, and tracks every thread it started |
| Threads | Workers. Each is a cloud session on its own branch, unless you ask for it to run on your computer |
| Project instructions | Up to 16,000 characters sent to every new thread and to the coordinator |
| Project memory | Notes Claude writes as it works (decisions, pitfalls). Every cloud thread reads the `MEMORY.md` index when it starts |
| Context | The GitHub repositories every cloud thread clones, plus uploaded files and folders readable under `/mnt/project-files` |
| Cloud environment | Network access, environment variables, network secrets and the setup script for cloud threads |
| Overview pane | Threads grouped by state, plus a **Context** tab of files and a **Scheduled tasks** view |

Here is how it sits next to the other ways to run work in parallel, following the comparison in the docs:

| Approach | Who starts each worker | Where it runs | Lesson |
| --- | --- | --- | --- |
| Subagents | Claude, inside one session | That session | [Subagents](10-subagents.html) |
| Agent teams | A lead session, for one task | Your machine | [Agent teams](11-agent-teams.html) |
| Agent view and worktrees | You, one by one | Your machine | [Worktrees and parallel sessions](16-worktrees-parallel.html) |
| Projects | The coordinator, from a stream of work you describe | The cloud, or your machine on request | This lesson |

A project is not the same as a **classic project**, the older kind in claude.ai chat and Cowork that only groups conversations and reference files. Classic projects have no threads and no coordinator.

## When to use it

| Situation | Use a project? | Why |
| --- | --- | --- |
| One goal across many repositories, such as a new lint config everywhere | Yes | One thread and one pull request per repository, tracked in Overview |
| An area you keep feeding with bug reports and stack traces | Yes | A pitfall remembered after one fix reaches the next thread |
| A build or migration bigger than one session | Yes | The work splits into threads, and early decisions reach later ones |
| A folder of documents you keep asking new questions of | Yes | Upload the files instead of adding a repository |
| One task that fits in one session | No | Start a cloud session yourself |
| Every task needs your local database, emulator or VPN | No | Use local sessions or agent view |
| One job on a timer with no conversation around it | No | Use a cloud scheduled task, see [Sessions and scheduled work](23-sessions-scheduling.html) |
| Your code is on GitLab, Bitbucket or GitHub Enterprise Server | No | Code projects need github.com |

A project uses your plan faster than a single session. Several threads can run at once, the coordinator spends tokens reading their reports, and an idle thread watching a pull request wakes up again when CI fails or a review comment arrives.

## Worked example

You will build a project that needs no repository, so there is no GitHub setup. Threads write and run code in their own sandbox and deliver files to the **Context** tab. You need a plan that shows the **Projects** item.

1. Check that you have access. Open `claude.ai/code` (or the desktop app's Code tab) and select **Projects** in the sidebar. If it is not there, look in the **More** menu. In a browser you can go straight to `claude.ai/code/projects/browse`. You should see a **New project** button. On Pro, Max and Ultra the feature is rolling out gradually; if you do not have it yet, the docs point to a waitlist at `claude.com/form/projects`. On Team and Enterprise an Owner has to turn it on (see Going deeper).

2. Select **New project** and fill in the dialog:

   - **Name**: `csv-toolkit`
   - **What do you want to work on?**: `A small, tested Python script that cleans messy CSV files`
   - **Context**: leave empty
   - **Project coordinator**: leave it on. Turning it off creates a classic project.

   Click **Create project**. The conversation opens with a message box at the bottom and the Overview pane beside it. On your first project Claude takes a turn of its own straight away unless you send a message first, and that turn uses your plan.

3. Write the brief every thread will start from. Click the gear in the project header, then **Memory > Project instructions**, and paste:

```text
This project builds csv_clean.py, a Python 3 standard-library script that trims whitespace, drops empty rows and normalises headers to snake_case.

- Use only the standard library. Tests use unittest.
- Before you call work done, run `python3 -m unittest -v` and paste the summary line in your final message.
- If something you need is missing, say exactly what in your first message and stop. Do not guess or mock it.
- Deliver files to the project's Context tab.
```

   Click **Save changes**. Instructions reach new threads, not ones already running.

4. Tell the coordinator how to work. In the project conversation, send:

```text
Propose threads and wait for my go-ahead before starting them. Run at most two at a time.
```

   Claude saves preferences like this to project memory on its own. They are instructions it follows, not enforced settings, so the two-thread limit is not a hard cap.

5. Send a small batch:

```text
1. Write csv_clean.py with a clean(rows) function and a command-line entry point.
2. Write test_csv_clean.py with at least six unittest cases, including an empty file and a header with spaces.
```

   Because of step 4, the answer is a **Suggested threads** list. Click the arrow beside each suggestion, or the button under the list, to start them. Each new thread appears in the conversation, and you click it to open it.

6. Watch the Overview pane. The **Threads** tab moves each thread from **Working** to **Idle** (finished) or **Waiting on you** (needs an answer, or failed). Open a finished thread and check that its final message includes the `unittest` summary line your instructions asked for. The **Context** tab now lists the files the threads produced.

7. Steer one thread directly. Open the test thread and type in **its own** message box, for example `Add a case for a row with only commas.` A message there goes straight to that thread. A follow-up in the project conversation reaches it only if Claude matches it to that thread. If a thread is waiting on a permission prompt, you answer it inside the thread; telling the coordinator "go ahead" leaves the thread waiting.

8. Make a correction stick. In the project conversation, send `Remember: header normalisation must also lower-case the names.` Then open **Project settings > Memory**. Under **Auto memory** you see the `MEMORY.md` index and the note Claude wrote. Every later cloud thread starts with it.

9. Check what it cost and stop it. Open **Project settings > Usage** to see tokens by thread and how much went to the coordinator. When you are done, use **Pause** in **Project settings > Advanced**, or **Archive** from the project's sidebar menu. **Delete** removes the threads, memory and files permanently.

## Going deeper

### What a cloud thread brings from a repository

When you add GitHub repositories, every cloud thread clones them. It does not inherit your machine's Claude Code setup, and it does not apply all of the repository's either:

| In the repository | In a cloud thread |
| --- | --- |
| `CLAUDE.md`, `.claude/CLAUDE.md`, `.claude/rules/` at the root | Loaded at start. Path-specific rules are not |
| Skills, agents and commands under `.claude/` | Loaded, except in some cases such as a repository whose name starts with a dot |
| `.mcp.json` servers | Not loaded. Use the connectors on your claude.ai account |
| Permission rules in `.claude/settings.json` | Not applied. Approve inside the thread |
| Hooks in `.claude/settings.json` | Not run |
| `env` in `.claude/settings.json` | Not applied. Set variables in the cloud environment |

So a safety net built from [hooks](13-hooks.html) or [permission rules](06-permissions-settings.html) does not protect cloud threads. Threads run in auto mode when it is available. Put the rules that matter in project instructions, keep secrets in the cloud environment's network secrets, and run work that needs your hooks on your own computer.

### Project memory, project instructions and CLAUDE.md

Three things carry context, and each has a job. Rules about one repository, such as its build commands, go in that repository's `CLAUDE.md` (see [CLAUDE.md and memory](05-claude-md-memory.html)). Rules for the whole stream of work go in project instructions. Decisions and pitfalls that turn up along the way go in project memory, which Claude writes when you ask it to remember something. Project memory is separate from the auto memory Claude Code keeps on your machine, even though both use a `MEMORY.md` index. If memory is turned off in your claude.ai settings, Claude cannot read or save project memory.

### Repositories: add them, or let threads fetch them

A repository you add in the **New project** dialog or **Project settings > Environment** is cloned by every cloud thread, with its `CLAUDE.md` loaded from the start. A thread can also add a repository to itself partway through a task. That clone happens late, so its `CLAUDE.md` was not there when the thread started, and the next thread does not get it. For work that spans many repositories, add the one or two that nearly every task touches and name the rest in project instructions.

Every code repository needs the Claude GitHub App installed and push access from your connected GitHub account. In an organization that enforces SAML SSO, authorize the Claude app for that organization or its private repositories do not appear.

### Pull requests

A cloud thread that changes code works on a new branch from the default branch. It opens a pull request when you ask, and may open one on its own for a concrete fix. After that it watches the pull request with auto-fix on: it pushes fixes when CI fails and answers review comments. Each wake-up uses your plan. Say "Don't open a pull request until I've seen the plan" in instructions if you want a checkpoint, and ask a thread to stop watching once you are done with it.

### Running a thread on your own computer

For a task that needs a local database or a tool behind your VPN, ask for that thread to run locally. It becomes a Claude Code session in a folder on your machine, connected through Remote Control, and it uses that machine's files, MCP servers, hooks and permission rules. It starts with the project instructions but not the memory files. Make the folder available in one of two ways, both needing Claude Code v2.1.302 or later:

```bash
claude remote-control --spawn worktree
```

Run that in the repository and leave it running; `--spawn worktree` gives each thread its own [worktree](16-worktrees-parallel.html) so two threads cannot overwrite each other. Or, in the desktop app, turn on **Let your phone and claude.ai start sessions here** in **Settings > Code** and add the folder. In the project conversation, choose **Work locally** from the **+** menu. A local thread pauses while the computer sleeps, and keeps running after you pause or archive the project until you disconnect it from the laptop icon in its header.

### Turning it on for a Team or Enterprise organization

An Owner turns on three settings, in this order: **Cloud sessions** in Organization settings > Claude Code, **Chat and Cowork unified** in Organization settings > Capabilities, and **Project coordinator** in Organization settings > Projects. Organizations with HIPAA, Zero Data Retention, customer-managed keys or some custom retention settings cannot use Projects. Enterprise members need a seat type other than Lite. To check, open `claude.ai/code/projects/browse` and look for **New project**: on the chat Projects page that button also creates classic projects, so it proves nothing.

### Limits worth knowing before you rely on it

- A project belongs to one user. You cannot share it.
- A thread belongs to one project. You cannot move it out or into another project, or merge projects.
- A cloud thread's sandbox pauses between turns. If it cannot be resumed, the thread continues from a fresh clone and uncommitted changes can be lost, so ask long tasks to commit and push as they go.
- A thread that hits your five-hour or weekly limit continues by itself when the limit resets, unless you turn off **Continue threads automatically when usage limits reset**.
- Changes in **Project settings** reach new threads only.

## Common mistakes

| Mistake | What happens | Fix |
| --- | --- | --- |
| Expecting repository hooks and permission rules to guard cloud threads | They are not applied | State the rules in project instructions, approve in the thread, or run the thread locally |
| Telling the coordinator "go ahead" for a stuck approval | The thread keeps waiting | Open the thread and answer the prompt there |
| Sending a big batch before checking one thread | Ten threads repeat the same wrong assumption | Send one small real task first, fix instructions, then the rest |
| Treating "run two at a time" as a hard cap | More can start | It is a remembered preference; watch Overview |
| Editing project instructions and expecting running threads to change | Only new threads get them | Start a new thread for the work |
| Leaving finished threads watching their pull requests | CI failures and comments keep spending your plan | Ask the thread to stop watching |
| Uploading files, then editing them locally | The project still has the old copy | Upload again and choose **Replace** |
| Looking for Projects in the terminal | It is not in the CLI or IDE extensions | Use claude.ai/code, the desktop app or the mobile app |

## Self-check

```quiz
[
  {"q": "A thread in your project is waiting on a permission prompt. You type \"approved, go ahead\" in the project conversation. What happens?", "options": ["The coordinator forwards the approval and the thread continues", "The thread keeps waiting, because the prompt can only be answered inside the thread", "The thread is cancelled", "All waiting threads are approved"], "answer": 1, "why": "Approval prompts live in the thread. A message in the project conversation does not answer them."},
  {"q": "Your repository has a `PreToolUse` hook that blocks `rm -rf`. Does it protect a cloud thread in a project that clones that repository?", "options": ["Yes, hooks in `.claude/settings.json` always run", "No, cloud threads do not run hooks from the repository's settings", "Only if the hook is also in `~/.claude/settings.json`", "Only for the first thread"], "answer": 1, "why": "Cloud threads load `CLAUDE.md`, skills, agents and commands, but not hooks, permission rules, `env` or `.mcp.json` servers. To use your hooks, run the thread on your computer."},
  {"q": "Where should a rule like \"always run `make test` before calling work done, in every repository of this project\" go?", "options": ["Each repository's `.mcp.json`", "Project instructions", "The coordinator's first message only", "Your local auto memory"], "answer": 1, "why": "Project instructions are sent to every new thread and to the coordinator. Rules about a single repository belong in its `CLAUDE.md`."},
  {"q": "You need one task to query a database that only exists on your laptop, while the rest of the work runs in the cloud. What fits?", "options": ["Abandon the project and work locally", "Ask for that thread to run on your computer through Remote Control", "Upload the database to the Context tab", "Add the laptop as a repository"], "answer": 1, "why": "A project can run individual threads on your computer through Remote Control, with that machine's files, tools and settings, while the others stay in the cloud."},
  {"q": "You told the coordinator \"run at most two threads at a time\". What is true?", "options": ["It is an enforced setting in Project settings", "It is a remembered instruction Claude follows, not a hard cap", "It applies only to local threads", "It resets after each message"], "answer": 1, "why": "Preferences given in conversation are saved to project memory and followed, but they are not enforced settings."}
]
```

## What was verified

Checked on 2026-12-08 against these doc pages: `claude-projects`, `agents` (the comparison of parallel approaches) and the `claude remote-control` help text. The feature is a public beta, and the docs say it is rolling out gradually, so menu names and limits may change.

Run locally with Claude Code 2.1.332:

- `claude --version`
- `claude remote-control --help`, which confirmed the `--spawn` flag and its `worktree` mode, and `--settings`.

**Not** run:

- No project was created. The worked example, the dialog fields, the Overview groups, the Suggested threads list and the settings paths are written from the docs, not from screens seen for this lesson.
- No thread was run in the cloud or on a local machine, so thread behaviour, pull-request auto-fix and usage numbers are untested.
- Organization settings for Team and Enterprise were not checked.
