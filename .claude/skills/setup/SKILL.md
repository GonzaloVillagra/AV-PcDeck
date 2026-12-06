---
name: setup
description: Install and configure AV PcDeck on this Windows PC from the cloned repo — checks Python, creates the venv, asks which phone or tablet will be used and what for, picks the features, sets up USB (adb) and/or WiFi, and starts the server. Use when the user types /setup, or asks to install, set up, configure or reconfigure AV PcDeck.
---

# AV PcDeck setup

Follow [INSTALL.md](../../../INSTALL.md) in the repo root, step by step. It is the single install guide, shared with other AI tools.

Claude Code specifics:
- Step 2: ask the four questions in one AskUserQuestion call (device model as free text through "Other"; "What for" as multi-select).
- Keep the task list current: one item per INSTALL.md step.
