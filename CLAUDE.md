# pi5-llm-runtime

Raspberry Pi 5 (16 GB) LLM runtime, benchmark and service layer. Rules: `AGENTS.md` (no invented numbers, ask before touching the Pi, no push to the parent repo's remote). Plan: `docs/PLAN.md`. Pi day-one steps: `docs/PI5-DAY-ONE.md`.

- Verify (ruff + pytest + shellcheck if present): `bash .claude/verify.sh`
- State and next steps: `notes/progress.md`
- Pi access: `ssh -i ~/.ssh/pi5_llm ahi6@192.168.137.217` (laptop Ethernet + Windows ICS)
