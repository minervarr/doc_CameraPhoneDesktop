# SPLIT LAYOUT (read first)

The original single repository (camera-phone-desktop) was split into three independent sibling repositories
without history: `src_CameraPhoneDesktop`, `doc_CameraPhoneDesktop` (this one), `test_CameraPhoneDesktop`.
Old path -> new location:

| Old path | New location |
|---|---|
| LICENSE, .gitignore, .gitmodules, libs/camera_without_blood (submodule) | src_CameraPhoneDesktop/ (same paths) |
| cmake/, scripts/{bootstrap,check-pins}.sh, scripts/linux/, scripts/android/ | src_CameraPhoneDesktop/ (same paths) |
| prototype/{phone-cam,phone-cam-gui,io.nerio.PhoneCam.desktop} | src_CameraPhoneDesktop/prototype/ (same paths) |
| prototype/backups/ (old copies of the prototype) | doc_CameraPhoneDesktop/prototype/backups/ (historical) |
| scripts/md2tex.py (docs converter) | doc_CameraPhoneDesktop/scripts/md2tex.py |
| AGENTS/ARCHITECTURE/CLAUDE/README/ROADMAP (.md/.tex), .opencode/, docs/ (incl. docs/manual) | here, same relative paths |
| tests | test_CameraPhoneDesktop/ (the original had none; the split adds smoke tests) |

Note: this is a docs/design repository for an app whose Phase 1 has not started; the body of the documents still talks
about a single repository (`scripts/linux/build.sh`, `docs/...`, `prototype/...`); read those paths through the table above.
Historical absolute paths of the author (/home/nerio/...) in the text are left as they were.

# AGENTS.md — working rules for PhoneCam

Read this file before touching the repository. Then read, in order:

0. [`docs/INDEX.tex`](docs/INDEX.tex) — the canonical raw-LaTeX index.
1. [`ROADMAP.md`](ROADMAP.md) — current phase and next action.
2. [`ARCHITECTURE.md`](ARCHITECTURE.md) — components, threads, boundaries.
3. [`docs/CAMERA_WITHOUT_BLOOD.md`](docs/CAMERA_WITHOUT_BLOOD.md) — the
   optional post-v1 camera recorder/RAW reference, not the v1 path.
4. [`docs/TASKS.md`](docs/TASKS.md) — the granular checklist.
5. [`docs/PROTOCOL.md`](docs/PROTOCOL.md) — the wire contract.
6. [`docs/decisions/`](docs/decisions/README.md) — why the choices were made.

The live checkpoint is [`.opencode/status.md`](.opencode/status.md). If this
file and the status disagree about *where we are*, the status wins. If they
disagree about *how the code should be structured*, this file and
`ARCHITECTURE.md` win.

---

## 0. First rules

- **Do not delete or rewrite `prototype/`.** It is the requirements baseline.
  Backups live in `prototype/backups/`; leave them alone.
- **v1 Android is self-contained.** The app lives in `android/` in this repo,
  uses Camera2 NDK + MediaCodec NDK, and does **not** depend on
  `libs/camera_without_blood`. Do not add the recorder or its dependencies to
  the v1 build.
- **No Java UI, no Java camera service.** The only JNI allowed in v1 is runtime
  camera permission (`checkSelfPermission`/`requestPermissions` + poll), which
  has no NDK equivalent. A second JNI use needs a written reason and ADR.
- **Anything webcam-related stays out of the `camera` recorder app.** Conversely
  the recorder's RAW/ISP/audio/muxer/ONNX/ncnn stack stays out of the webcam
  app. The two projects are separate builds.
- **`libs/camera_without_blood` is optional/post-v1.** It is a reference for
  the later RAW/high-quality track and for adding resolution/quality controls
  to the recorder itself. Do not initialize it for a lean v1 build unless you
  are working on that track.
- **Do not edit a framework checkout in place.** `framework/vk_canvas` is a
  submodule. Use it as pinned; for a needed change, work in its repo/branch and
  pin, or carry a patch. Never leave the parent submodule dirty.
- **Do not add `audio_engine`, `archive_engine`, `sqlite3`, `soxr`,
  `libjpeg-turbo`, ONNX Runtime or ncnn to v1.** They are not needed.
- **Do not add a dependency without a license entry** in
  `docs/decisions/0006-licensing.md` and a version pin.
- **Do not commit build output.** `build/`, `dist/`, `android/app/build/`,
  `.gradle/`, `.cxx/` are ignored. Do not force-add them.
- **Do not commit secrets, pairing codes, APK signing passwords or device
  serial numbers.** Do not reuse the camera app's hardcoded signing password.
- **State assumptions.** If a decision is ambiguous, write it in the relevant
  ADR or in `.opencode/context.md` before coding, and flag it to the user.

---

## 1. Current phase

Phase 0 (documentation + direct-path decision) is complete. The next action is
**Phase 1A**: create the self-contained Android shell in `android/`:
Gradle project, `NativeActivity`, native CMake, `vk_canvas`/`app_shell`,
Camera2 NDK preview and the permission JNI. The exact commands are in
[`docs/BOOTSTRAP.md`](docs/BOOTSTRAP.md) and the tasks in
[`docs/TASKS.md`](docs/TASKS.md) P1A.

Do not start media/streaming (Phase 3) before the APK shows the preview and the
desktop shell opens (Phase 1). Do not add `camera_without_blood` as a shortcut;
it is a heavy recorder with Java/HDR/RAW/AI, not the v1 path.

---

## 2. Target layout

```text
camera-phone-desktop/
  core/                    portable desktop C++17; no Vulkan/UI/camera
    include/phonecam/      public headers
    src/                   implementation
    src/net/               sockets, discovery
    src/media/             H.264 helpers, YUV transform
    src/os/                platform sinks (linux_v4l2, windows_vcam)
    tests/                 plain assert(), Debug-only
  gui/                     desktop executable
    src/                   app, UI, desktop-only services
  android/                 self-contained C++ NativeActivity webcam app
    app/                   Gradle app module, manifest, assets
    src/main.cc            android_main
    src/                   Camera2 NDK, AMediaCodec, streamer, UI
  shared/protocol/         framing/control shared by desktop and Android
  libs/camera_without_blood/
                           optional post-v1 RAW/high-quality reference
  framework/vk_canvas/     framework submodule (do not edit)
  assets/fonts/            font submodule (do not edit)
  third_party/             vendored, small, license-audited
  cmake/                   build helpers
  docs/                    protocol, platforms, testing, ADRs, tasks
  scripts/                 build/run helpers
  packaging/               Arch, Windows
```

Keep `core/` honest: if a file needs `vulkan.h`, `Renderer` or Android headers,
it does not belong in `core/` (except the platform files under `core/src/os/`).
The Android native code lives only in `android/`.

---

## 3. Build commands (target; Phase 1 creates them)

### Linux desktop

```bash
# Prerequisites (Arch): cmake ninja gcc vulkan-headers vulkan-icd-loader
#   wayland wayland-protocols libxkbcommon shader-slang-bin ffmpeg
#   v4l2loopback-dkms v4l2loopback-utils pkgconf

./scripts/linux/build.sh --debug
./build/linux_debug/gui/phonecam-desktop --version
./build/linux_debug/gui/phonecam-desktop
```

If `slangc` is not on `PATH`, pass `-DVCE_SLANGC=/path/to/slangc` or export
`SLANGC`. Never rely on `VceShaders.cmake`'s hardcoded Windows fallback.

### Android (self-contained)

```bash
export ANDROID_HOME=$HOME/Android/Sdk
cd android
sh gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-arm64-v8a-debug.apk
adb logcat -s PhoneCam:V AndroidHost:V
```

The Android build does not need `camera_without_blood`, ONNX Runtime, ncnn,
matroska, FLAC or the RAW/ISP stack.

### Tests

```bash
ctest --test-dir build/linux_debug --output-on-failure
```

Debug-only tests use plain `assert()` and `#undef NDEBUG` at the top of the
test file. No test framework.

---

## 4. Coding conventions

Match Matrix Player, `vk_canvas`, and Android NDK conventions:

- C++17. `#pragma once`. `.hh` for headers, `.cc` for implementation.
- Namespace `phonecam` for app code. Platform helpers may use
  `phonecam::os`.
- Types: `PascalCase`. Functions/variables: `snake_case`. Constants:
  `kPascalCase` or `kSNAKE_CASE` where the surrounding file already uses it.
- RAII for every owning handle (`Vk*`, `AMediaCodec*`, `ACameraDevice*`, file
  descriptors, sockets). No naked `new`.
- Error handling: return a status; do not throw across a thread boundary.
  Catch in thread entry and report through `Host::postAppEvent`.
- Logging: `phonecam::log_info/warn/error`. On Android route to logcat with tag
  `PhoneCam`. Include a short context and the errno/VkResult when relevant.
- Comments explain **why** and the invariant, not what the line does. If a
  comment describes a historical bug, keep the invariant and move the story to
  `docs/decisions/`.
- No per-frame heap allocation in the UI loop. Preallocate and reuse.
- No `std::endl` in hot paths; use `\n`.
- No `using namespace` in headers.
- Keep translation units focused. If a file needs a table of contents, split
  it.

### Naming the app

- User-facing: **PhoneCam**.
- Desktop binary: `phonecam-desktop`.
- Android package: `io.nerio.phonecam`.
- Android native library: `phonecam_android`.
- Log tag: `PhoneCam` (desktop and Android).
- State directory (desktop): `$HOME/.phonecam` (`APP_SHELL_STATE_HOME=.phonecam`).
- Android state: `AndroidHost::stateDir()` (private app storage).

---

## 5. Architecture rules

- `core/` has no Vulkan, no `Renderer`, no UI, no camera, no Android headers.
  Sockets and FFmpeg live behind narrow interfaces.
- `gui/` may include `vk_canvas`, `app_shell`, `core/` and desktop OS headers
  only under `gui/src/os/`.
- `android/` may include Android NDK headers, `vk_canvas`, `app_shell` and the
  shared protocol. It must not include `camera_without_blood` or its sources.
- `shared/protocol/` is platform-free; both targets compile it unchanged.
- One owner per resource. `AndroidCamera` owns the Camera2 session and
  preview reader; `AndroidEncoder` owns `AMediaCodec`; `AndroidStreamer` owns
  the socket; the desktop decoder owns `AVCodecContext`; the sink owns the
  device fd.
- The UI thread never blocks on network, decoder or sink. Use the
  latest-frame handoff and `Host::postAppEvent`.
- `Renderer` calls stay on the UI thread, except
  `Renderer::update_camera_frame()` from the Android camera thread (the
  framework guards it).
- `app_shell` owns the platform loop. The app owns `create()`/`run()`.
  `pump()` is where a surface can disappear; re-test the renderer after it.
- Never cache `safeInsets()`; re-read it every layout.
- `keyboardInset()` is not a safe inset. Do not add them.
- Do not add an app concept to either `app_shell`. If a host needs to know
  "camera" or "stream", the app is in the wrong layer.
- Java is not part of the v1 Android app except the runtime-permission JNI.
  Do not add a Java UI, Java camera session, or Java service.

### Framework gaps

Known gaps and their intended handling:

| Gap | Handling |
|---|---|
| Desktop has no streaming texture API. | MVP: per-frame `create_texture` at preview size. Measure. If slow, upstream `update_texture` to `Vk_Canvas_Lb_LAW`; do not fork. |
| No desktop external-frame import (`update_external_frame` is Android-only). | Not needed for MVP; use CPU decode → texture. Revisit for zero-copy VAAPI later. |
| Android camera capture is not in the framework. | Implement Camera2 NDK in `android/`; do not add `camera_without_blood`. |
| Android background streaming needs a Java service. | Deferred; v1 is foreground-only. Add a service only if required, as a documented change. |
| No Windows virtual camera. | Phase 6 spike. Do not pretend DirectShow and Media Foundation are equivalent. |

If a framework change is unavoidable:

1. Create `patches/vk_canvas/<number>-<name>.patch` with a short header.
2. Document the reason and the upstream status in `docs/decisions/`.
3. Apply it at configure time or pin a fork commit; never leave the submodule
   dirty.
4. Run the framework's own tests if the change touches shared code.

---

## 6. Testing rules

- Every pure-logic addition gets a unit test in the same change.
- Protocol parsing: round-trip, malformed input, size limits, fuzz for at
  least 60 seconds.
- YUV transform: a tiny known plane, every rotation/mirror/flip, compare to a
  reference.
- Media: decode a known H.264 file and assert dimensions, frame count and a
  stable checksum. If `ffmpeg` CLI is the oracle, skip the test when it is
  absent; do not make CI depend on the CLI.
- UI: compile and launch; use `vk_canvas` headless capture for deterministic
  screenshots only if the capture target is already available. Do not invent
  a second screenshot system.
- Device tests are manual but recorded in `docs/TESTING.md` with phone model,
  Android version, desktop GPU and result.
- No test may require a real phone unless it is explicitly an integration
  test and skips with a clear message when no device is connected.

---

## 7. Phase discipline

At the end of every work session:

1. Update `.opencode/status.md` with:
   - phase, last completed, evidence, next action, blockers, resume phrase.
2. Update `.opencode/todo.md` checkboxes.
3. Update `.opencode/context.md` with facts that took real work to learn
   (versions, commands, device quirks).
4. Update `ROADMAP.md` "Current position" if the phase advanced.
5. Update `docs/TASKS.md` checkboxes.
6. If a decision changed, edit the ADR and say why; do not silently diverge.

Do not mark a phase done because the code compiles. Use the phase's acceptance
criteria in `ROADMAP.md`.

---

## 8. Git

- Do not use `git commit` directly if a `git_wrapper` is present; use the
  project's wrapper as the other repositories do. The wrapper stages all, so
  review `git status` first.
- Commit messages: short imperative subject, then a body that says what was
  observed and what was measured. No "WIP" on `main`.
- Do not commit generated shaders (`*.spv`), fonts copied from the submodule,
  APKs, build trees or logs.
- Do not amend or force-push a commit that someone else may have based work on.
- Submodule changes are their own commits in the submodule repository; the
  parent commit pins them. Never commit a dirty submodule.

---

## 9. What to do first (concrete)

1. Read `docs/INDEX.tex`, `AGENTS.md`, `docs/TASKS.md`.
2. Keep `libs/camera_without_blood` unbuilt/optional. Do not initialize it for
   a lean v1 build.
3. Create `android/` in this repo: Gradle project, NativeActivity, native
   CMake, vk_canvas/app_shell, Camera2 NDK preview (P1A).
4. Build/install the APK; show the live preview + status screen.
5. Build the desktop empty shell (P1B).
6. Record the exact commands and evidence in `.opencode/status.md`.
7. Only then start Phase 2.

If any step reveals that an assumption in `ARCHITECTURE.md` is wrong, stop and
update the docs before building on the assumption.

---

## 10. What not to do

- Do not port the GTK panel line by line. It is a reference for behavior, not
  a design for the new UI.
- Do not build v1 on `camera_without_blood`. It is a heavy recorder with
  Java/HDR/RAW/AI and its encoder is not a webcam profile.
- Do not add webcam code to the camera recorder app; the two builds stay
  separate.
- Do not add a Java UI, Java camera session, or Java service to v1. The
  runtime-permission JNI is the only exception.
- Do not keep `scrcpy` as a runtime dependency "just in case". It is allowed
  only as a manual comparison tool during development.
- Do not add a web view, Electron, QML or a scripting runtime.
- Do not run the camera on app launch for a *stream*; the preview may open on
  foreground, but the phone sends frames only after an explicit Start/paired
  client action. Show a visible streaming indicator.
- Do not hide errors behind a spinner. Every failure has a message and a
  details path.
- Do not claim latency, CPU or memory numbers without a method and a machine.
- Do not use the prototype's `git_wrapper` for this repo unless you have read
  it; it is copied from another project and may not fit.
- Do not reuse the camera app's hardcoded signing password or its absent
  keystore.
