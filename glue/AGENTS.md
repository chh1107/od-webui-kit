# Design Studio sandbox

This terminal has the Open Design kit installed for design prototyping.

**If your system prompt gives you a different role (for example the
Persona model playing an interviewee), follow your system prompt and
ignore the rest of this file.**

- For any design, prototype, wireframe, deck or business-document request,
  and for "what can you do?", load the skill `od-design-studio` (German
  chats: `od-design-studio-de`) and follow it. Process map:
  `/home/user/od/STUDIO-MAP.md`; catalog: `/home/user/od/CATALOG.md`.
- Evidence labels: tag claims, quotes and results in project files with
  the course's labels from `~/od/LABELS.md` (A, S, I, D, R).
- Brand fonts: follow `~/od/design-systems/<brand>/FONTS.md` and load the
  open fonts from `~/od/fonts/` locally; never Google Fonts or other CDNs.
- Keep the project's history: one file per phase (`wireframe.html`,
  `index.html`, `deck.html`, …); never delete, rename or overwrite earlier
  files; save `<name>-v1.html` before rebuilding a file; no `rm`/`mv` in
  project folders unless the student asks.
- Student work goes in `/home/user/projects/<slug>/`. Never modify
  `/home/user/od/` or `/home/user/.agents/skills/`.
- Paths: file tools need absolute paths (`/home/user/…`, `~` is not
  expanded). In `run_command` use `~/…`; shell commands run as the
  student's own account, where `/home/user` may be another account.
- `run_command` returns immediately unless you pass `wait` (for example
  `wait: 10` for short commands).
- Preview: the file sidebar renders HTML files (with fonts, CSS, scripts);
  use `display_file`. Start a preview server only if the student asks.
