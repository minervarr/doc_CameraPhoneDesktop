# Status — PhoneCam

Updated: 2026-11-24

- **Phase:** 0 — Documentation + direct-path decision (DONE)
- **Canonical docs:** `.tex` files (raw LaTeX); start at `docs/INDEX.tex`. The
  `.md` siblings are retained until the owner confirms removal.
- **Last completed:** Re-scoped the plan to the direct path. v1 Android is a
  self-contained C++ `NativeActivity` in `android/` using Camera2 NDK +
  MediaCodec NDK. `libs/camera_without_blood` is an optional post-v1
  RAW/high-quality reference and is not built. Java is limited to the runtime
  camera-permission JNI.
- **Evidence:**
  - Camera recorder analysis is in `docs/CAMERA_WITHOUT_BLOOD.tex`; it is not
    the v1 path.
  - The full recorder build’s ONNX Runtime blocker is irrelevant to v1; v1
    must not need it.
  - Camera submodule remains pinned at
    `bd1b85b957512685a85780f8464219d65e93ad63` but is optional/uninitialized
    for a lean v1 build.
- **Next action:** Phase 1A — create `android/` in this repo: Gradle project,
  NativeActivity, native CMake with `vk_canvas`/`app_shell`, Camera2 NDK
  preview and permission JNI. See `docs/TASKS.md` P1A.
- **Blockers:** a real Android phone is needed for Camera2/encoder verification.
  Background/screen-off streaming needs a Java foreground service and is
  deferred; v1 is foreground-only.
- **Resume phrase:** `continue Phase 1A — self-contained Android shell`.
- **Canonical direction:** `ROADMAP.tex`.
- **Canonical architecture:** `ARCHITECTURE.tex`.
- **Camera recorder (post-v1):** `docs/CAMERA_WITHOUT_BLOOD.tex`.
- **Wire contract:** `docs/PROTOCOL.tex`.
- **Task checklist:** `docs/TASKS.tex`.

## What is in the repository now

```text
README.md / ROADMAP.md / ARCHITECTURE.md / AGENTS.md / CLAUDE.md
LICENSE                       AGPL-3.0
.gitignore / .gitmodules
prototype/                    original Bash + GTK4 prototype (reference)
libs/camera_without_blood/    optional post-v1 RAW/high-quality reference
docs/                         raw .tex docs + INDEX.tex
cmake/, scripts/, .opencode/  build helpers + handoff
```

## Verified facts

- `camera_without_blood` is a recorder, not a streamer; its encoder is
  hardcoded to max-resolution HEVC Main10. It is not the v1 path.
- Full `:camera:assembleDebug` fails without ONNX Runtime; v1 must not depend
  on it.
- The direct path is Camera2 NDK + MediaCodec NDK, native `NativeActivity`;
  only runtime camera permission needs JNI.
- The camera recorder submodule is pinned but optional. `scripts/bootstrap.sh`
  initializes only the v1 framework/fonts.
- Reference desktop: Arch/Wayland, Vulkan 1.4, FFmpeg 9.0.2, v4l2loopback
  0.15.4, SDK 36/37, NDK 29/30. No phone attached.

## Do not

- Do not build v1 on `camera_without_blood`.
- Do not add Java UI/camera session/service to v1.
- Do not add ONNX/ncnn/matroska/FLAC/ISP/audio to v1.
- Do not put webcam code in the camera recorder app.
- Do not delete `prototype/`.
- Do not reuse the camera app's hardcoded signing password.

## After the next session

Update this file with:

1. exact commands that built the Android APK,
2. evidence (APK path/size, asset counts, logcat, preview screenshot),
3. any Camera2/encoder workaround,
4. the next task ID.
