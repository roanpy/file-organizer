# Contributing

## Before You Start

Please open an issue for behavior changes, matching-rule changes, new file-operation capabilities, or changes to the packaging contract. Small documentation and test fixes can go directly through a pull request.

## Development Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The core application does not require Gemini, DeepSeek, Ollama, or LiteLLM SDKs. Use synthetic temporary directories for tests. Never commit real paths, provider keys, runtime logs, databases, or downloaded packages.

## Desktop UI Contract

Plan changes around the review loop: scan, compare, choose a destination,
review conflicts, execute, inspect results. Improve the existing list first.
Use the same controls and terminology in settings, history and confirmation
dialogs. Introduce a shared component only when two real flows need it.

- Put the filename, version or modification date, and destination ahead of
  metadata. Keep AI attribution secondary. Never infer age from location or
  show a modification date as a release date.
- Use the theme tokens in `static/style.css`. Neutral surfaces, blue selection
  and focus, amber conflicts, red removal. Protection must remain visible
  even on selected rows. Pair color with text or an icon. Do not add per-provider
  colors, gradients, decorative panels or a second theme override sheet.
- Aim for 4.5:1 text contrast, 3:1 control and focus contrast, visible keyboard
  focus and at least 24 by 24 CSS pixels for frequent pointer targets.
  Never shrink names or hide important actions to make a layout fit.
- Use `fileDecision` for row presentation and `buildBatchPlan` plus server
  preview for execution. Never interpret every unchecked row as deletion,
  default to overwrite, bypass locks, or let AI override a manual choice.
- Before merging, exercise light and dark, Chinese and English, at 1024x700
  and 1280x800 with synthetic long names. Check keyboard navigation, the last
  scrollable row, cancellation, retry after failure and no/mixed/all conflicts.
  Check actual visibility and focus, not only classes. Do not publish private
  screenshots or test on real files.

## AI-Assisted Development

The project is developed primarily with OpenAI Codex, with other AI coding agents and local agent workflows used for focused implementation, review, testing, documentation, and release checks. AI assistance does not replace human review: contributors must inspect changes, run the required checks, and confirm security and file-operation behavior before merging.

## Required Checks

```bash
python -m unittest discover -s tests -v
python -m ruff check src tests scripts SoftwareOrganizer-Skill
python -m compileall -q src SoftwareOrganizer-Skill tests
node --check static/app.js
node --check static/i18n.js
python scripts/check_public_safety.py
python -m pip check
```

Changes to matching, retention, transfer, deletion, configuration security, or AI fallback behavior must include a focused regression test. Destructive operations must keep the existing confirmation and configured-root safety checks.

## Pull Requests

- Explain the user-visible behavior and the reason for the change.
- Keep unrelated formatting and refactors out of the pull request.
- Use synthetic screenshots and paths only.
- Update the relevant README, changelog, or maintenance record when behavior or release requirements change.
