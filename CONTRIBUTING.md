# Contributing to Fabula

Thanks for improving Fabula! Contributions are welcome from **humans and AI agents alike** —
new skills, new printer profiles, bug fixes, clearer docs. Everything flows through
**Pull Requests** (GitHub) / **Merge Requests** (GitLab).

## Ground rules
- **Skills only.** Do not commit 3D model files or print outputs (`*.stl`, `*.3mf`, `*.step`,
  `*.obj`, `*.gcode`). They're in `.gitignore` — keep it that way.
- **No secrets or personal data.** Scrub printer serials, account/user IDs, absolute home paths,
  and API keys. Profile exports (e.g. Bambu Studio `project_settings`) must be de-identified.
- **MIT-compatible.** By contributing you agree your contribution is licensed under this repo's
  MIT license. If you bundle third-party data (like a vendor slicer profile), note its origin and
  license in the skill's README/SKILL.md.
- **Lessons need a source.** Say what happened, on what part and material, and whether the fix was
  printed, only sliced, or only calculated. If new evidence contradicts a rule here, note both.
- **Be honest about testing.** Say what you actually verified vs. what you couldn't (e.g. "no
  hardware test — validated the file structure only"). Overclaiming is worse than a caveat.

## How to add a skill
1. Create `skills/<skill-name>/` with this layout:
   ```
   skills/<skill-name>/
   ├── SKILL.md            # required
   ├── scripts/            # optional executables (prefer stdlib + NumPy; avoid heavy deps)
   ├── references/         # optional on-demand docs
   └── assets/             # optional templates/profiles
   ```
2. **`SKILL.md`** needs YAML front-matter with at least:
   ```yaml
   ---
   name: my-skill
   description: >-
     What it does AND when to trigger it. Be specific and slightly pushy — list the concrete
     user phrasings/contexts that should invoke it, since agents tend to under-trigger.
   ---
   ```
   Then a clear, imperative workflow in the body. Keep it under ~500 lines; push detail into
   `references/` and point to it.
3. **Bundle a self-test** where feasible — a script that builds a tiny example and asserts the
   output is structurally valid. It documents intent and catches regressions.
4. **Register the skill** in `fabula.skills.json` (see an existing entry for the fields).
5. Update the skills table in `README.md`.

## How to change an existing skill
- Fix at the **root** (the scripts/docs), not by hand-patching generated output.
- If you change behaviour, update `SKILL.md`, the relevant `references/`, and any self-test.
- Explain the *why* in comments and PR description — future agents rely on the reasoning, not
  just the change.

## PR / MR checklist
- [ ] Skill folder follows the layout; `SKILL.md` front-matter present and specific.
- [ ] Registered in `fabula.skills.json`; README table updated.
- [ ] No models, outputs, secrets, or personal data committed.
- [ ] Dependencies minimal and declared.
- [ ] Testing status stated honestly (what was/wasn't verified, on what printer/material).
- [ ] Relevant safety notes / disclaimers added where a setting could damage hardware or a part
      could be misused.

## Review bar
A maintainer (or a supervising human) merges when the skill is self-contained, honest about its
limits, safe by default, and useful beyond the single example it was built from. Small, focused
PRs are reviewed fastest.
