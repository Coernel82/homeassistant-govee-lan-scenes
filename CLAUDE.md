# CLAUDE.md — Govee LAN Scenes

Home Assistant custom integration (HACS), domain `govee_lan_scenes`: plays the scenes of the Govee Home app on Govee
lights over the LAN (UDP, `ptReal`), without the cloud. Scenes only, no light entity.

Read first: [docs/STATUS.md](docs/STATUS.md) (German: current state, decisions, next step; keep it updated after
every step), then [docs/PLAN.md](docs/PLAN.md) (German: goal, structure, steps, open points) and
[docs/protocol.md](docs/protocol.md) (what is known about the protocol, and how sure). Local facts about the
maintainer's own lights and Home Assistant are in `CLAUDE.local.md` (not in the repository).

## Conventions

- Everything in code is English (identifiers, comments, docstrings, file names). User texts exist only in
  `translations/`. README and `docs/protocol.md` are English, `docs/PLAN.md` is German.
- `core/` is pure Python without Home Assistant imports and is covered by tests that run anywhere. The Home Assistant
  glue lives directly in `custom_components/govee_lan_scenes/`. Same split as the sibling project `../Hydroponik`: look there for structure, `hacs.json`, test setup.
- No guessed protocol facts. A packet rule enters `rules.py` with its source. A model is listed as confirmed only after
  a person saw scenes with a parameter block play on the real light. `docs/protocol.md` marks every statement as
  measured or taken from a source; keep that up.
- No new dependencies without a reason; run `osv-scanner` on new requirements first.
- This repository is going public: no IP addresses, device ids, tokens or names from the maintainer's home in tracked
  files. They belong in `CLAUDE.local.md`.
- Third-party material (sources of other projects, Govee catalogues) lies under `temp/referenz/` and is not tracked.
  Read it, write your own implementation, credit the source in the README.
- Transparency: the project states openly that it is written by an AI (README section and badge). Keep that section
  true when the way of working changes.
- Python on the maintainer's Windows machine: `py -3.12` (`python` in the PATH is a different program).
