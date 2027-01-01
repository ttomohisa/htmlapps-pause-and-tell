# Contributing

## Development principles

- Preserve a one-file release artifact.
- Keep runtime network access disabled unless the product specification explicitly changes the trust model.
- Prefer understandable browser-native code.
- Treat smartphone interaction, keyboard operation, and accessibility as core requirements.
- Keep dependencies exact, minimal, auditable, license-compatible, and synchronized with `experiments/insertion-poc/package-lock.json`.
- Prefer reversible action + Undo over pre-action confirmation when recovery is reliable.
- If the app exports files, expose a user-editable output filename with a sensible default and predictable extension.
- For file/media processing, invalidate stale async results when the primary source changes.

## Workflow

1. Update `APP_SPEC.md` before changing behavior.
2. Edit `experiments/insertion-poc/index.template.html` and its adjacent JavaScript modules, starting with `insertion-poc.js`. The historical `src/index.template.html` contains the former continuous recorder.
3. Generate `dist/index.html`, `dist/index.self-extract.html` and `pause-and-tell.html` through the build. Never edit these copies by hand.
4. For editor dependencies, update `experiments/insertion-poc/package.json` and its npm lock together. Review upstream changes, licenses and source notices.
5. Run `scripts/check-powershell-syntax.ps1`, then `scripts/check-repository.ps1`.
6. Review `dist/build-size-report.json` for unexpected size growth.
7. Test direct local opening and the main user flow, including a user-edited export filename when applicable.
8. Update README files, changelog, notices, and security documentation when relevant.

## Pull requests

Describe:

- User-visible behavior changed.
- Architecture or dependency changes.
- Desktop, mobile, keyboard, and language checks performed.
- Build and no-network verification results.
- Known limitations.

A pull request should not add a remote runtime resource, unpinned package, generated-only fix, or undocumented user-data flow.

## Help content checklist

When a pull request changes the user workflow, also update the in-app help section between `APP:HELP:BEGIN` and `APP:HELP:END`. Confirm the dialog opens from the upper-right button, follows the selected language, closes by button / `Esc` / backdrop click, and remains usable on a narrow mobile viewport.
