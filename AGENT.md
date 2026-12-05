# Agent instructions

This repository documents research into running Linux on the IK316Q-EMCP_V4.1 TV box. Keep changes accurate, reproducible, and focused on that goal.

## Working guidelines

- Use English for all project content, including documentation, blog posts, comments, and user-facing text.
- Do not assume board specifications, component identities, boot behavior, or Linux compatibility. Verify claims against reliable sources or clearly label them as unverified.
- Preserve the exact model and revision identifiers. Similar-looking TV boxes may use different hardware.
- Document procedures in `docs/`, including prerequisites, commands, observed results, and recovery considerations. Separate tested steps from proposed experiments.
- Always save project-related logs, serial captures, and test output in the repository under `docs/`, organized by topic and date; do not leave the only copy in temporary storage. Redact secrets and unique device identifiers before adding logs, and note any sanitization.
- Cite external sources next to the claims they support. Prefer original vendor, kernel, or upstream project documentation.
- Avoid presenting destructive or device-modifying steps as routine. Explain their risks and prerequisites, and do not imply that a procedure is safe for every unit.
- Keep the README concise and update it when project status or documentation entry points change.
- Do not claim that a GitHub Pages site or installation procedure exists until it has actually been configured or tested.

## Changes and checks

- Make small, directly relevant changes and preserve existing user work.
- For documentation-only changes, check links and spelling where practical. Run project tests or build checks when code or site configuration is introduced.
