# VPU — Visual Processing Unit

Research code for giving an LLM fast, honest sight of video: the looker (attention search), VL (a scene language),
the transcriber, and MDTree memory. Design doc: `docs/VPU-design.md`. Running log of results: `vl/NOTES.md`.

- `attention/` — where-to-look search (KR-UCT / SS-MCTS), footage registry (`footage.py`).
- `vl/` — VL language, pipeline (`build_v3.py`), subject finder (`subject_*.py`), pace, residual patches + labelling,
  reader formats (`compress*.py`, `longvl.py`, `hybrid.py`).
- `memory/` — MDTree memory.
- `results/` — blind-reader quizzes, answer keys, reader answers and grades.

Footage is not committed (copyright / size). Key finding so far (2026-12-11): on short clips frames beat VL at equal
tokens; on longer video a split budget (sparse frames + VL timeline) beats either alone.
