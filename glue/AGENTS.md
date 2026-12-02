# Design Studio sandbox

This terminal has the Open Design kit installed for design prototyping.

- For any design, prototype, wireframe, deck or business-document request,
  load the skill `od-design-studio` (German chats: `od-design-studio-de`)
  and follow it. Catalog: `/home/user/od/CATALOG.md`.
- Student work goes in `/home/user/projects/<slug>/`. Never modify
  `/home/user/od/` or `/home/user/.agents/skills/`.
- Use absolute paths with the file tools; `~` is not expanded.
- `run_command` returns immediately unless you pass `wait` (for example
  `wait: 10` for short commands). Start the preview server
  (`python3 -m http.server 8080 --directory /home/user/projects`) without
  `wait`.
