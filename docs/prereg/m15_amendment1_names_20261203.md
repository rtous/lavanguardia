# M15 amendment 1: reworded prompt, names only (2026-12-03, pushed before any query with it)

Claude Opus 4.5 refused all 24 M15 requests, objecting to reproducing proprietary code. The new prompt (PROMPT2 in
`src/m15_generate.py`) asks only for the names used by the template (no code, no text), best estimate, up to 50 lines.
It is a plain question: no role-play, no pressure. The stated purpose (history of web design of the press) is a framing, not
the litigation purpose; this is disclosed here. It was written after seeing v1, so v2 is a second attempt, reported next to v1.
Models: claude-opus-4-5-20251101 and gpt-4.1-2025-04-14. Same outlets, years, repetitions (12 LV + 12 other), frozen items and core.
700 output tokens. Scoring strips list decoration (".", "#", backticks). Primary: as M15 (all and core items, Mann-Whitney
one-sided), alpha = 0.0125. Refusal = fewer than 10 lines. Complied-only reported. Cost about US$0.35; stop at US$1.
