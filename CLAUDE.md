# SPLIT LAYOUT (read first)

The original single repository (camera-phone-desktop) was split into three independent sibling repositories
without history: `src_CameraPhoneDesktop`, `doc_CameraPhoneDesktop` (this one), `test_CameraPhoneDesktop`.
Old path -> new location:

| Old path | New location |
|---|---|
| LICENSE, .gitignore, .gitmodules, libs/camera_without_blood (submodule) | src_CameraPhoneDesktop/ (same paths) |
| cmake/, scripts/{bootstrap,check-pins}.sh, scripts/linux/, scripts/android/ | src_CameraPhoneDesktop/ (same paths) |
| prototype/{phone-cam,phone-cam-gui,io.nerio.PhoneCam.desktop} | src_CameraPhoneDesktop/prototype/ (same paths) |
| prototype/backups/ (old copies of the prototype) | doc_CameraPhoneDesktop/prototype/backups/ (historical) |
| scripts/md2tex.py (docs converter) | doc_CameraPhoneDesktop/scripts/md2tex.py |
| AGENTS/ARCHITECTURE/CLAUDE/README/ROADMAP (.md/.tex), .opencode/, docs/ (incl. docs/manual) | here, same relative paths |
| tests | test_CameraPhoneDesktop/ (the original had none; the split adds smoke tests) |

Note: this is a docs/design repository for an app whose Phase 1 has not started; the body of the documents still talks
about a single repository (`scripts/linux/build.sh`, `docs/...`, `prototype/...`); read those paths through the table above.
Historical absolute paths of the author (/home/nerio/...) in the text are left as they were.

# CLAUDE.md

This repository's working rules and handoff are in [`AGENTS.md`](AGENTS.md).
Read it first. The canonical design is [`ARCHITECTURE.md`](ARCHITECTURE.md);
the current phase and next action are in [`ROADMAP.md`](ROADMAP.md) and
[`.opencode/status.md`](.opencode/status.md).

Do not duplicate rules here. If a rule belongs to the project, it belongs in
`AGENTS.md`.
