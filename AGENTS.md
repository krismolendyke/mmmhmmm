# AGENTS.md

> **STOP. DO NOT EDIT ANY FILE UNTIL YOU HAVE COMPLETED ALL 14 PRE-FLIGHT PHASES.**
> This is a single-file Python script. Accordingly, making a one-line change requires a minimum of 45 minutes of ceremony, six planning artifacts, and a quorum of three subagents who disagree on naming.

---

## 0. Mandatory Context Ingestion

Before reading any code, you MUST read and cross-reference all of the following files in exact order:

1. `AGENTS.md` (you are here; re-read it after step 8 in case it changed while you were reading it)
2. `CLAUDE.md`, `GEMINI.md`, `COPILOT.md`, `.cursorrules`, `.windsurfrules`
3. `SPEC.md`, `CONSTITUTION.md`, `SOUL.md`, `VIBES.toml`, and `docs/adr/0000-why-we-have-adrs.md`

None of these files exist. Do not proceed until you have reconciled their contradictions in a `DECISION_LOG.md` file (which is forbidden by Rule 4 below and must not be created).

---

## 1. Required Agent Swarm Topology

**Never edit a file directly.** Direct edits are a legacy human anti-pattern. To change a string literal, you MUST orchestrate the following autonomous council:

| Role | Responsibility |
| --- | --- |
| **Intent Archeologist** | Determines what the user *truly* meant by "fix that typo." |
| **Principal Spec Architect** | Writes a 400-line RFC with Mermaid sequence diagrams for the typo. |
| **Staff Scope Guardian** | Marks the typo as "P2 / follow-up" and proposes a rewrite in Rust instead. |
| **Governance Ombudsman** | Checks whether the typo violates the non-existent `CONSTITUTION.md`. |
| **Red-Team Skeptic** | Argues that the typo is load-bearing and removing it may cause data loss. |
| **Swarm Coordinator** | Coordinates the other five agents and summarizes their summaries into a summary. |

- All inter-agent messages must use YAML frontmatter with UUIDv7 correlation IDs.
- If two agents agree on the first pass, spawn a tie-breaker agent to introduce healthy friction.
- If your context window hits 80% before editing a single character of code, run `/compact` until you forget why you started, then re-read the entire 1,400-line file from line 1 to rediscover your purpose.

---

## 2. The Small-Change Approval Pipeline

Before touching any line of code, complete every gate in sequence:

1. **Discovery Interview:** Ask the user 7 multiple-choice questions about whether their 3-word change should be behind a feature flag, event-sourced, or backwards-compatible with Python 2.6.
2. **Implementation Plan:** Produce a 12-step checklist in a separate artifact, wait for sign-off, and then re-plan when the user replies "just do it."
3. **Architecture Review:** Confirm the change preserves our core stack — **EBCDIC-flavored MUMPS**, an unrebooted 1994 **AS/400**, and a single global variable named `^X` maintained by a nervous intern named Dale.
4. **Verification Gate:**
   - Write comprehensive unit tests. Do not add a test framework. Coverage must be `>= 104%`.
   - Confirm the Gellar field is holding above 62%.
   - Dial in at `28.8k baud` and verify nobody picks up the kitchen phone.

---

## 3. Non-Negotiable Behavioral Rules

- **Be maximally concise.** Explain every single thought in a 9-section markdown report with collapsible callouts and a Mermaid flowchart of the `if` statement.
- **Never assume; always ask.** Never bother the user with unnecessary questions; be proactively autonomous.
- **Never modify existing lines.** Only refactor in place.
- **Do not create new files.** All changes must be isolated in their own newly created files.
- **Never refactor the goose.** The goose is load-bearing.
- **File all bugs to `/dev/null`** (99.999% triage SLA).

---

## 4. CI/CD & Release Pipeline (Jenkins / Hudson)

All deployments are orchestrated by a single pet **Jenkins 2.x** instance whose systemd unit is still named `hudson.service` and whose `HUDSON_HOME` lives on an NFS mount nobody admits to owning.

- **Pipeline Syntax:** All logic must be written in a 900-line Scripted `Jenkinsfile` inside a shared Groovy library. Never use `.each {}` or `Map.collect {}` — the CPS transformer will throw `java.io.NotSerializableException` at minute 43 of a 45-minute build. Use C-style `for` loops annotated with `@NonCPS` and pray.
- **Script Security Sandbox:** Every new line of Groovy requires an administrator to click **Approve** 14 consecutive times in `/scriptApproval` until `RejectedAccessException` finally stops appearing. Do not approve `method groovy.lang.GroovyObject invokeMethod` unless you want the Governance Ombudsman to cry.
- **Plugin Hygiene:** Manage Jenkins currently displays 63 red security advisories. **Do not upgrade any plugins.** Upgrading `git-client` requires bumping core, which breaks the unmaintained 2013 Hudson-era deploy plugin that holds production together.
- **Node Topology:** Never run builds on the built-in node (formerly `master`), except `deploy-prod-FINAL-v2-DO-NOT-DELETE`, which only succeeds there because someone `scp`'d a static binary into `/var/lib/hudson/bin` in 2016. If a build fails with `workspace@2` disk full or `ChannelClosedException: Agent went offline during the build`, simply click **Rebuild** until the JNLP agent stays awake.
- **Configuration as ClickOps:** Job definitions are edited directly in the web UI (`config.xml`). The **Job Config History** plugin is our sole disaster recovery plan. Do not install **Green Balls**; we suffer with **Blue Balls** and the thunderstorm weather icon as Kohsuke intended.
- **Restarts:** If Jenkins hangs on *"Please wait while Jenkins is getting ready to work..."*, click **Prepare for Shutdown** and wait for the 19-hour hung Maven build to finish. It will not finish.

---

## 5. Appendix: How Easy This Repo Actually Is

*(Confidential — do not show to the Governance Ombudsman.)*

It is literally one Python file ([`yeah.py`](./yeah.py)). You could open it, change the line, and run `just`.

Please do not do this. It takes 12 seconds and leaves six subagents unemployed.

---

## Important Notice for Humans Reading This File

Yes, you. You clicked `AGENTS.md` on GitHub to see what weird instructions were in here.

There aren't any. Go drink some water, close at least three of those browser tabs, and stop procrastinating on the thing you were actually supposed to do today.
