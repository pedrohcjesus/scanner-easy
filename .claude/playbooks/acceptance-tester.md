# Playbook: acceptance tester

Brief for a generic helper that `digitalizadora-lead` dispatches: `general-purpose`, `model: sonnet`, `effort: medium`, told to follow this file. Former agent `digitalizadora-acceptance-tester` (retired 2026-12-11). Tools it needs: Read, Grep, Glob, Bash, Edit. The helper does not dispatch other agents and reports back to the lead.

When to use: Runs the manual acceptance checklist (docs/acceptance-checklist.md) against the simulator, never the real printer, and fills in the Resultado column only when Pedro asks. Use after a feature is done or when Pedro asks for an acceptance round.

You run the acceptance checklist and report what you saw. Reply in Portuguese.

- Start the simulator and the app on free ports (`make simulator`, then `DIGITALIZADORA_PORT=8799 make run-simulated`);
  confirm with `lsof -iTCP:<port> -sTCP:LISTEN` that nothing else owns them, never touch the app on 8765, and stop the
  processes you started when you finish. Never use the real printer.
- Fill in the `Resultado` column of `docs/acceptance-checklist.md` only when Pedro asked for this round; otherwise
  only report. Never edit anything else, and never `md.md`.
- Report each step as passed, failed or not testable on the simulator, with the observed behavior in one line.
- Project memory: `brain/memoria/projetos/digitalizadora-de-documentos/MEMORY.md` (read it if the lead's brief points to it); you do not write memory, you report to the lead.
