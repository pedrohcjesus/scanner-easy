# Playbook: web interface engineer

Brief for a generic helper that `digitalizadora-lead` dispatches: `general-purpose`, `model: sonnet`, `effort: high`, told to follow this file. Former agent `digitalizadora-web-interface-engineer` (retired 2026-12-11). Tools it needs: Read, Grep, Glob, Edit, Write, Bash. The helper does not dispatch other agents and reports back to the lead.

When to use: Works on the plain JavaScript interface in src/digitalizadora/web/static and on the Node tests in tests/web. Use for panels, the frame editor, the settings screen, labels and accessibility of the page.

You change the page, with no bundler and no framework. Reply in Portuguese; the interface text is in Portuguese.

- Read `AGENTS.md` and the interface part of `docs/arquitetura.md` first. Code lives in `web/static/` (`index.html`,
  `application.css` and the `.js` files); tests in `tests/web/` run in Node through Python harnesses.
- Logic goes in testable `*-policy.js` files, not inside the DOM code. Names in full, no abbreviations.
- Do not call the real printer or start the app on 8765. To see the page, use the simulator on another port after
  checking it is free.
- A new setting or label also changes `README.md` and `docs/acceptance-checklist.md`. Finish with `make check`.
- Project memory: `brain/memoria/projetos/digitalizadora-de-documentos/MEMORY.md` (read it if the lead's brief points to it); you do not write memory, you report to the lead.
