# Current Pause & Tell integration

Edit `experiments/insertion-poc/index.template.html` and the JavaScript modules in that directory. Its `build.mjs` bundles `insertion-poc.js` through esbuild. Both the root route and the earlier insertion preview route serve this editor. The historical `src/index.template.html` preserves the former continuous recorder for comparison.

## Media pipeline

The editor checks the candidate's tracks and decodes its first frame in a detached video element. The current preview and session stay intact until the user confirms the replacement. Failed and cancelled candidates release their own resources.

`export-format.js` fits display-oriented dimensions within 1920 pixels on the long edge and 1080 on the short edge. The drawing canvas, immutable freeze frames, capability probe and render canvas use the same even dimensions. CSS scales only the displayed preview. `drawing.js` renders normalized coordinates for both preview and export. Completed strokes are shared between immutable 15 fps snapshots. Only the active stroke needs copying.

`timeline.js` maps each original frame to the output in chronological order. Export consumes a single ordered sequence of source timestamps, pausing that sequence to render explanations. A new result replaces the previous download only after successful preview decoding.

## Overview

The repository separates editable source from the release artifacts.

```text
app.config.json              Product metadata
APP_SPEC.md                  Product behavior and acceptance contract
experiments/insertion-poc/
  index.template.html        Editor layout, styles, bilingual controls and Help
  insertion-poc.js           Runtime entry with adjacent JavaScript modules
  build.mjs                  Embedded editor bundle, icon and library license
  package.json               Editor runtime and build dependencies
  package-lock.json          Exact npm versions and integrity
components/                  Reusable source snippets
src/app-info.json            Offline version and license configuration
src/index.template.html      Historical recorder for comparison only
build-standalone.ps1         Dependency lock verification, embed, and build
scripts/verify-standalone.ps1 Static release checks
<repo-name-without-htmlapps->.html  Generated repository-root copy of the readable artifact
dist/index.html              Generated readable release artifact
dist/index.self-extract.html Generated gzip self-extracting artifact
dist/build-size-report.json    Generated size and embedded-asset storage report
```

`dist/index.html`, `dist/index.self-extract.html`, and the repository-root readable copy are generated and must not be edited manually. The root copy is named from `app.config.json` `repository.name`, with a leading `htmlapps-` removed, and must remain byte-for-byte identical to `dist/index.html`.


## Reusable component layer

`components/` contains reusable source snippets for common UI and connection patterns. These files are not loaded at runtime and are not a separate bundle layer. Adapt the needed CSS, HTML and JavaScript in the editor template and modules under `experiments/insertion-poc/`.

The starter includes the canonical confirmation and toast APIs in the default source, while `components/` also carries the mobile bottom bar/page-tabs pattern, compact popover, preset/custom setting field, async source-state guard, and a fully serverless WebRTC QR-pairing component. Reversible operations should normally use Toast + Undo; irreversible/high-risk operations use `AppConfirm`. The WebRTC component is dependency-aware and uses the normal pinned embedded-asset pipeline rather than a runtime CDN. See `docs/COMPONENTS.md` and `docs/WEBRTC_QR_PAIRING.md`.

## Editor build

1. Run `scripts/check-powershell-syntax.ps1`, then `scripts/check-repository.ps1`.
2. The root `build-standalone.ps1` runs `npm ci --ignore-scripts` and `node build.mjs` in the editor directory, verifies the installed runtime dependency against the npm lock and embeds the build metadata and offline app information.
3. The build verifies the readable HTML, copies it to the repository root, creates and verifies the gzip self-extracting HTML and writes the manifests and size report.

## Inherited template reference

The following generic dependency tools, placeholders and embedded asset API describe the original template. The insertion editor uses its npm lock and inline bundle instead. The current builder requires the generic `dependencies.json` list to be empty.

### Generic build pipeline

1. Read `app.config.json`, `dependencies.json`, and `dependencies.lock.json`.
2. Require one matching lock entry for every configured dependency.
3. Resolve each exact npm version through the npm registry when it is not already cached.
4. Verify the tarball SHA-256 against the committed lock before embedding anything.
5. Cache and extract each tarball.
6. Validate the package's own version.
7. Read only the explicitly listed asset files.
8. Calculate SHA-256 hashes for every original embedded asset.
9. Optionally gzip each declared asset (`gzip` / `auto`), then Base64-encode the stored bytes exactly once.
10. Embed the asset bundle JSON directly, avoiding a second Base64 wrapper around the whole bundle.
11. Replace the three source placeholders exactly once.
12. Write and verify `dist/index.html`, then copy it byte-for-byte to the repository root using `repository.name` with a leading `htmlapps-` removed.
13. Gzip that HTML, embed it into a small ASCII-only native `DecompressionStream` loader, inherit the readable HTML favicon, and write `dist/index.self-extract.html`.
14. Verify that the loader stays ASCII-only and embedded-only, the favicon matches the readable HTML, and the gzip payload restores byte-for-byte.
15. Write manifests, `build-size-report.json`, and `dist/.nojekyll`; emit warning-only size-budget messages when configured thresholds are exceeded.
16. Reject the declared unresolved build placeholders and common external runtime resource references.

### Dependency maintenance lifecycle

The runtime build stays deterministic while release discovery remains separate from source changes:

1. `scripts/check-dependency-updates.ps1` reads update policies and queries npm for newer versions.
2. `.github/workflows/dependency-updates.yml` runs weekly and creates/refreshes one open maintenance Issue when updates exist.
3. No dependency source file is changed by the scheduled workflow.
4. A human reviews release notes and chooses whether to run `scripts/update-dependency.ps1`.
5. The update helper refreshes the selected lock entry, verifies declared asset paths, runs the standalone build, and rolls config/lock files back if the process fails.

The update checker is a repository-maintenance network operation. It does not run inside the distributed browser app and does not weaken the app's runtime `connect-src 'none'` boundary.

### Build placeholders

The source template contains exactly one of each data placeholder:

- `__APP_CONFIG_JSON__`
- `__BUILD_MANIFEST_JSON__`
- `__EMBEDDED_ASSET_BUNDLE_JSON__`

`__APP_ICON_DATA_URI__` intentionally appears exactly twice: once for the browser favicon and once for the upper-left application brand icon. The builder reads `assets/favicon.svg` once and substitutes the same Base64 data URI into both locations; the standalone verifier rejects mismatched icon payloads.

Do not rename or duplicate these placeholders without changing the builder and verifier. Other runtime identifiers that happen to use a `__NAME__` convention are allowed and must not be rejected as build placeholders.

### Embedded asset API

The generated page exposes `window.StandaloneAssets`:

```js
StandaloneAssets.list();
StandaloneAssets.has('library-id', 'asset-key');
StandaloneAssets.bytes('library-id', 'asset-key'); // uncompressed only
await StandaloneAssets.bytesAsync('library-id', 'asset-key'); // compressed or uncompressed
StandaloneAssets.text('library-id', 'asset-key'); // uncompressed only
await StandaloneAssets.textAsync('library-id', 'asset-key');
StandaloneAssets.blobUrl('library-id', 'asset-key'); // uncompressed only
await StandaloneAssets.blobUrlAsync('library-id', 'asset-key');
await StandaloneAssets.loadClassicScript('library-id', 'main', 'ExpectedGlobal');
const module = await StandaloneAssets.importModule('library-id', 'main');
```

Blob URLs are revoked after script/module loading and on page exit. Gzip assets are expanded with native `DecompressionStream` and cached in memory after first use.

#### Important limitation

`importModule` does not rewrite relative imports inside a module. Choose a self-contained browser bundle, list every required file and implement a package-specific loader, or bundle the library before embedding.

### Runtime security boundary

The default Content Security Policy blocks ordinary fetch/XHR/WebSocket-style runtime connections with `connect-src 'none'`. It also blocks frames, objects, forms, and external base URLs. Inline CSS and JavaScript are allowed because the release is intentionally one HTML document. Embedded scripts and workers may be loaded through `blob:` URLs. An application that intentionally uses peer-to-peer WebRTC DataChannels may still keep this CSP and the fully serverless `iceServers: []` design; its privacy copy must distinguish “no server/cloud transfer” from “no data leaves this device.”

Static scanning is a guardrail, not a proof. Browser developer tools should still be used to verify that the generated app makes no unexpected request.

### Large applications

Keep these properties when organizing development modules.

- Two generated one-file release variants.
- Pinned and auditable dependencies.
- No runtime external resource.
- Clear state ownership.
- A build that fails on missing input.
