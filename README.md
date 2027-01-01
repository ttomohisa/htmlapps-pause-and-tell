# Pause & Tell

[![GitHub Pages](https://github.com/ttomohisa/htmlapps-pause-and-tell/actions/workflows/deploy-pages.yml/badge.svg)](https://github.com/ttomohisa/htmlapps-pause-and-tell/actions/workflows/deploy-pages.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Single HTML](https://img.shields.io/badge/distribution-single%20HTML-0ea5e9)](https://ttomohisa.github.io/htmlapps-pause-and-tell/)

[日本語版 README](README.ja.md)

Pause a video, draw on a frame and add optional narration. This single-HTML app inserts your explanations into the full video and processes your media locally.

## 🚀 Live demo

### [Open Pause & Tell on GitHub Pages](https://ttomohisa.github.io/htmlapps-pause-and-tell/)

GitHub Pages delivers the initial HTML. After it loads, video import, narration recording, drawing and composition are processed locally on your device. Selected videos and recorded audio are not automatically uploaded.

[![Pause & Tell with a ball circled on a paused pool video and an arrow pointing toward the corner pocket](assets/screenshot-en.png)](https://ttomohisa.github.io/htmlapps-pause-and-tell/)

## Features

- **Explain without a microphone** — Choose “Do not record audio” to draw silently. The time between “Add explanation here” and “Finish explanation” is inserted into the video.
- **Explain at the right moment** — Choose a source position and record your voice and drawings over a frozen frame.
- **Keep the original sequence** — Insert explanations while retaining every original video interval and its soundtrack around them.
- **Show what you mean** — Use Point, Circle, Arrow or Pen, three colors, Undo/Redo and Clear.
- **Review each explanation** — Preview, delete or redo a clip. Cancelling a redo keeps the original.
- **Save for your audience** — Export standard WebM or experimental short MP4 on compatible devices, with editable filenames and optional device sharing.
- **Private, single-HTML operation** — Embedded runtime, Japanese/English UI and responsive desktop/phone controls.

## Quick start

### Use the web demo

Just [open the demo](https://ttomohisa.github.io/htmlapps-pause-and-tell/). No installation or account is required.

### Use the download file

1. Save the published [readable HTML](https://ttomohisa.github.io/htmlapps-pause-and-tell/index.html) to your device.
2. Open the saved file in a browser with WebCodecs support. Voice narration also requires MediaRecorder.

If local-file microphone access is unavailable, use the HTTPS app. The hosted file follows the merged main branch.

### Build for offline use (advanced)

1. Download or clone this repository.
2. Run `build-standalone.bat` on Windows with Node.js installed.
3. The build obtains dependencies pinned in `experiments/insertion-poc/package-lock.json`.
4. Copy the generated `dist/index.html` or byte-identical `pause-and-tell.html` wherever you need it.
5. Open that single file later without an internet connection. Microphone and codec availability still depend on your browser.

The smaller `dist/index.self-extract.html` is also generated and additionally requires `DecompressionStream`. Python and a local web server are unnecessary for normal use; building requires Node.js and PowerShell.

## Usage

1. [Open the app](https://ttomohisa.github.io/htmlapps-pause-and-tell/) and choose a video. On phones you can also choose **Choose from files**. Both selectors use the same video-loading checks. Move **Position** to the frame you want to explain.
2. For a silent explanation, check **Do not record audio** before choosing **Add explanation here**. Allow microphone access only if you want to narrate. Draw with Pen, Point, Circle or Arrow.
3. Choose **Finish explanation** to insert the elapsed time. Silent explanations must last more than 0.15 seconds. Select an explanation to review its drawing and any recorded audio. **Redo selected explanation** keeps the same position. Cancelling keeps the original. The trash icon opens a deletion confirmation.
4. Check the **Output size** next to the format, choose **Create video**, review the result, then **Save video**. Open the saved file separately to check playback. Sharing appears only when supported by the device.

**Keyboard** — Starting an explanation focuses the drawing tools. Activate **Point** with Enter or Space to focus the video. If Point is already active, focus goes straight to the video. Use the arrow keys to move, Shift + arrow for fine adjustments and Enter or Space to place a mark. Tab through the controls to **Finish explanation**. Finishing or cancelling returns focus to the button you used to start.

**Changing videos** — The app checks the new video and its first frame before asking to discard any explanations. If loading fails or you cancel, the current video, drawings, explanations and previous download remain available. Errors receive focus and scroll into view. The language switch also updates errors, progress, result details and accessible names.

Source seeking chooses insertion positions before recording. During an explanation the source stays frozen. Drawing changes appear at their narration times; Undo/Clear do not retroactively erase earlier output frames. Export re-encodes video, so it is not lossless.

## Publish with GitHub Pages

The repository includes a workflow that builds and verifies the single HTML before publishing it to GitHub Pages.

1. In repository **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**.
2. Changes to `main` automatically run **Deploy standalone app to GitHub Pages**.
3. After success, the [public app](https://ttomohisa.github.io/htmlapps-pause-and-tell/) is updated.

Deployment rebuilds from pinned dependencies and checks readable/self-extracting HTML and network restrictions. PR previews are separate from production.

## Development and build layout

```text
.
├─ experiments/insertion-poc/    # Current editor, package.json and npm lock
├─ assets/favicon.svg           # Canonical app icon
├─ app.config.json              # App identity and build settings
├─ build-standalone.bat          # Windows build entry point
├─ build-standalone.ps1          # Single-HTML builder
├─ scripts/                     # Validation and self-extract builder
├─ dist/index.html              # Readable standalone HTML
└─ dist/index.self-extract.html  # Self-extracting variant
```

Edit `experiments/insertion-poc/index.template.html` and its adjacent JavaScript modules. Run `./scripts/check-powershell-syntax.ps1`, then `./scripts/check-repository.ps1` in PowerShell to build and verify both distributions. Never hand-edit generated HTML.

### Update dependencies

Update `experiments/insertion-poc/package.json` and its npm lock together, review the license/source notices, then rebuild. The build verifies pinned package versions/integrity, embeds the library and full MPL license, and generates `dist/dependency-manifest.json`.

Read [AGENTS.md](AGENTS.md), [APP_SPEC.md](APP_SPEC.md) and [test policy](docs/INSERTION_TEST_POLICY.md). Short regressions are routine; long/native milestones remain opt-in. The historical `insertion-poc` directory name does not select another product.

## Privacy and runtime network protection

Video, audio and drawings are processed inside your browser. There are no automatic uploads, runtime CDN downloads, analytics or remote media processing. Hosted use downloads the initial HTML. Explicit device sharing sends only the generated file to the destination you choose.

Explanations are session-only: closing/reloading or OS process termination can lose them. Save successful output before leaving. A failed or cancelled rerecording retains the previous explanation. This is not persistent project recovery.

The generated HTML includes a Content Security Policy with `connect-src 'none'` and directly embedded runtime code. Apart from explicit device sharing to a destination you choose, the app does not transmit your media. For fully disconnected use, open the saved HTML locally.

## Limitations

Video conversion requires WebCodecs. Only voice narration needs MediaRecorder and microphone permission. Available codecs vary by device. Use the HTTPS app if local-file microphone access is unavailable.

- **WebM VP8/Opus is standard.** Native AVC/AAC **MP4 is experimental**, limited to **30 seconds of completed output**. It can be useful when the recipient's video app does not support WebM.
- Output follows the displayed orientation, up to **1920 pixels on the long edge and 1080 on the short edge**. Larger videos scale down proportionally to limit memory use. Smaller videos stay at their original size, with both dimensions rounded down to even pixels. For example, 1280×720 and 720×1280 stay unchanged.
- Attempt ceilings are **5 minutes/250 MiB** per source, **2 minutes** per explanation and **10 minutes** of WebM output. These are not processing-speed, memory or success guarantees; use shorter videos on constrained devices.
- Export re-encodes video and is not lossless. Camera formats such as HEVC/HDR and variable-frame-rate footage may not work correctly on every browser.
- Explanations are session-only. Reloading, closing the page or OS termination can lose them. There is no project-save or automatic-restoration feature; save needed completed videos before leaving.
- Broad Android/iPhone compatibility and maximum-capacity operation are not guaranteed. Unsupported codecs are reported rather than silently replaced.

See [validation results](docs/INSERTION_POC_VALIDATION.md) for tested environments and measured limits. No optional AAC/WASM fallback is bundled.

## Dependencies

| Library | Version | License | Purpose |
| --- | ---: | --- | --- |
| Mediabunny | 1.61.5 | MPL-2.0 | Media import, decoding, audio/video composition and export |
| esbuild (build-time only) | 0.25.12 | MIT | Bundle JavaScript into the single HTML |

The esbuild executable is not embedded in the app. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); full runtime license and exact source-package links are available in Help.

## Contributing

Bug reports and feature proposals are welcome through GitHub Issues. See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidance.

## License

Copyright © 2026 ttomohisa

Application code is licensed under the [MIT License](LICENSE). Bundled libraries retain their separate licenses above.

## Catalog metadata

`app.config.json` describes the version, standalone distribution and network-blocking policy. Metadata does not add runtime network permissions. The normal build creates `dist/index.html`, its byte-identical root `pause-and-tell.html`, and the self-extracting variant. These are distributions of the same editor.

## Version and licensing

In Help, open **About this app** for the version, UTC build time, full app license and source address. This works even in a saved HTML file with no connection. **Copy version info** copies only public build details. Input and filenames stay out of the clipboard. Review the separate credits and licenses for bundled software or assets.

## v1.0.2

Explain how to replace an empty video. Offer a silent explanation or a permission retry when the microphone is blocked, keeping the current video and notes.

## v1.0.3

The list of added explanations now has a name for assistive technology.

## v1.0.4

The editor checks the first frame before asking to replace a video, shows the output size and supports keyboard placement of Point markers. See the [changelog](CHANGELOG.md) for details.
