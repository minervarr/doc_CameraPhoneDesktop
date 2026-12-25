# PhoneCam

Use an Android phone as a webcam on Linux and Windows.

PhoneCam is a native C++17 application pair:

- **PhoneCam Android** is a **self-contained C++ app** (`android/` in this
  repo) built directly on Android's Camera2 NDK and MediaCodec NDK. It uses a
  `NativeActivity`, native Vulkan UI, and a native H.264 encoder/streamer. It
  does **not** depend on `camera_without_blood` and contains no webcam code in
  that app.
- **PhoneCam Desktop** receives the stream, decodes it with FFmpeg, previews it
  in a native Vulkan window, and publishes it as a system webcam
  (`v4l2loopback` on Linux; a virtual camera on Windows is a later phase).

Both UIs use `vk_canvas` + `app_shell` from Matrix Player's framework family.
The Android app uses the Android host/backends; the desktop app uses the
Wayland/Win32 hosts. They share the wire protocol.

`libs/camera_without_blood` is kept as an **optional post-v1 reference** for
the RAW/highest-quality pipeline. It is not a v1 build dependency. See
[`docs/CAMERA_WITHOUT_BLOOD.md`](docs/CAMERA_WITHOUT_BLOOD.md).

> **Status: design phase, direct path chosen.**
> v1 uses Android's standard Camera2 + MediaCodec path — the fastest and most
> efficient route, with no Java UI and no extra camera library. The original
> `camera` recorder can later gain resolution/quality controls and the RAW
> pipeline; that is a separate, later track.
> Phase 0 is complete; the next action is the self-contained Android shell in
> [`ROADMAP.md`](ROADMAP.md).

### Setup on a new PC

```bash
git clone https://github.com/minervarr/camera-phone-desktop.git
cd camera-phone-desktop
./scripts/bootstrap.sh
```

`bootstrap.sh` adds the v1 framework and fonts. It deliberately does **not**
initialize `libs/camera_without_blood`; that recorder is optional/post-v1.
Do not use `git clone --recurse-submodules` for a lean v1 checkout.

---

## Why this exists

The prototype in [`prototype/`](prototype/) already proves the idea:

```text
phone camera  ->  scrcpy (USB/ADB)  ->  v4l2loopback  ->  OBS / browser / Zoom
```

It works, but it has structural limits:

| Limit | Consequence |
|---|---|
| Requires `scrcpy` at runtime | Not a self-contained app; a second project owns the media path. |
| Requires `adb` and USB debugging | A developer setup, not a user setup. |
| GTK4 panel | A second UI toolkit beside the one Matrix Player already maintains. |
| Linux only | No Windows desktop, no real Android app. |
| Restart to apply settings | Visible gap when changing camera, rotation or resolution. |
| No preview | The user cannot see what the phone is sending before opening a consumer. |
| No pairing or discovery | Manual device/port handling; no safe default on a shared LAN. |
| No control channel | The phone and the desktop cannot negotiate camera, resolution or bitrate. |

PhoneCam replaces the whole path with one protocol and two native apps, while
keeping `v4l2loopback` as the Linux virtual-camera mechanism (there is no
better userspace API for the job on Linux).

The prototype is kept as a reference and is **not** deleted by this project.
Its behavior is the requirements baseline: camera facing, rotation, mirror,
vertical flip, resolution, frame rate, virtual-camera setup, friendly errors.

---

## Target architecture

```text
┌──────────────────────────── Android phone ────────────────────────────┐
│  PhoneCam Android (self-contained C++ NativeActivity)                 │
│  Camera2 NDK ──► MediaCodec NDK H.264 ──► framed TCP sender           │
│        │                                      │                        │
│        └──► AHardwareBuffer ──► vk_canvas Renderer (preview)            │
│                                                                       │
│  app_shell AndroidHost + direct Canvas UI                             │
│  Java: none except the JNI runtime-permission call                    │
└───────────────────────────────┬───────────────────────────────────────┘
                                │ Wi-Fi (TCP) or USB (adb forward)
                                ▼
┌──────────────────────────── Desktop (Linux first) ────────────────────┐
│  framed TCP receiver ──► FFmpeg H.264 decoder ──► YUV420 frames        │
│                                      │                                 │
│                                      ├──► vk_canvas preview texture (preview)
│                                      └──► V4L2 output ──► /dev/videoN  │
│                                                                       │
│  vk_canvas UI + app_shell WaylandHost / Win32Host                      │
└───────────────────────────────────────────────────────────────────────┘
```

`libs/camera_without_blood` is not in this v1 diagram. It is a separate
recorder project and a later reference for RAW/high-quality capture.

The wire protocol is documented in [`docs/PROTOCOL.md`](docs/PROTOCOL.md).
It carries both media frames and a JSON control channel, so the desktop can
change camera, resolution, frame rate, bitrate and image orientation without
reconnecting.

---

## What is reused

### Android v1: Matrix Player framework + Android NDK

| Component | Use |
|---|---|
| `vk_canvas` (Matrix Player pin) | Renderer, Canvas, text, Android HWB camera import, Android backend. |
| `app_shell` (folded into `vk_canvas`) | `Host`/`AppView`, `AndroidHost`, `FrameInputView`, paths, timers, events. |
| `android_platform.{hh,cc}` | Android `SurfaceProvider`/`AssetReader`/`FrameWaker`. |
| Android NDK | `ACameraManager`/`ACameraDevice`, `AImageReader`, `AMediaCodec`, `AHardwareBuffer`. |
| `assets/fonts` (submodule) | UI faces, copied by an allowlist. |

The Android app is a native `NativeActivity`. There is **no Java UI and no
Java camera service** in v1. The only JNI is the runtime camera-permission
request (`checkSelfPermission`/`requestPermissions` + poll), which has no NDK
equivalent.

### Later, optional: `camera_without_blood`

`libs/camera_without_blood` is a separate recorder project. It is **not a v1
dependency**. It becomes relevant only for the later RAW/highest-quality path,
its HDR/RAW still pipeline, or if its camera engine is worth extracting. Do
not link its Java/ISP/audio/muxer/ONNX stack into the v1 webcam APK.

### Desktop: Matrix Player framework

| Component | Use |
|---|---|
| `framework/vk_canvas` (`Vk_Canvas_Lb_LAW`) | Vulkan renderer, Canvas, text, widgets, `ui::Context`, Linux/Win32 backends. |
| `framework/vk_canvas/app_shell` | `Host`/`AppView`, window lifecycle, input, paths, timers, desktop bootstraps. |
| `assets/fonts` (submodule) | The shipped UI faces, copied by an allowlist. |
| `cmake/MatrixSlangc.cmake` pattern | Portable `slangc` resolution. |
| `cmake/MatrixFonts.cmake` pattern | Copy only the faces the app opens. |

Deliberately **not** reused from Matrix Player: `audio_engine`,
`archive_engine`, `sqlite3`, `soxr`, `libjpeg-turbo`, AOAS, MediaSession and
the music-player panels. See [`docs/REUSE.md`](docs/REUSE.md).

---

## Repository layout (target)

```text
camera-phone-desktop/
  README.md                  this file
  ROADMAP.md                 phases, acceptance criteria, next action
  ARCHITECTURE.md            components, data flow, threading, decisions
  AGENTS.md                  rules for the next implementation agent
  LICENSE                    AGPL-3.0
  prototype/                 the original Bash + GTK4 prototype (reference)
  android/                   self-contained C++ NativeActivity webcam app
  libs/camera_without_blood/ optional future RAW/high-quality reference (submodule)
  core/                      portable desktop C++: protocol, sockets, media, settings
  gui/                       desktop application (AppView)
  framework/                 desktop vk_canvas submodule
  shared/                    protocol shared by desktop and Android (planned)
  third_party/               vendored, small, license-audited dependencies
  assets/                    fonts (submodule) and icons
  cmake/                     build helpers
  docs/                      protocol, platforms, testing, reuse, ADRs, tasks
  scripts/                   build/run helpers
  packaging/                 Arch, Windows installer
  .opencode/                 handoff state for the next agent
```

The v1 Android app lives in this repo's `android/`. It is independent of
`libs/camera_without_blood`; webcam code is never compiled into the camera
recorder, and the recorder's heavy dependencies are never compiled into the
webcam app. The optional camera app stays available as a reference for the
later RAW/high-quality track.

---

## Build (target state; not yet implemented)

```bash
# Linux desktop
./scripts/linux/build.sh --debug
./build/linux_debug/gui/phonecam-desktop

# Android (self-contained C++ app in android/)
cd android
sh gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-arm64-v8a-debug.apk
```

The Android build is independent of `camera_without_blood`; it does not need
ONNX Runtime, ncnn, matroska, FLAC or the RAW/ISP stack. Phase 1 creates the
Android Gradle project and its native CMake target; until then only the
prototype runs.

---

## Documentation

| File | What it answers |
|---|---|
| [`docs/INDEX.tex`](docs/INDEX.tex) | Canonical raw-LaTeX index and reading order. |
| [`ROADMAP.md`](ROADMAP.md) | What to build, in what order, with acceptance criteria. |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | How the pieces fit and why. |
| [`AGENTS.md`](AGENTS.md) | Rules and build commands for the next agent. |
| [`docs/BOOTSTRAP.md`](docs/BOOTSTRAP.md) | Exact commands to create the repository and pin submodules (`scripts/bootstrap.sh`). |
| [`docs/CAMERA_WITHOUT_BLOOD.md`](docs/CAMERA_WITHOUT_BLOOD.md) | Analysis of the optional camera recorder and the later RAW/high-quality track. Not the v1 path. |
| [`docs/PROTOCOL.md`](docs/PROTOCOL.md) | Wire format, control messages, state machine. |
| [`docs/PLATFORMS.md`](docs/PLATFORMS.md) | Linux, Android and Windows setup and troubleshooting. |
| [`docs/TESTING.md`](docs/TESTING.md) | Unit, integration, manual and performance tests. |
| [`docs/REUSE.md`](docs/REUSE.md) | What to take from Matrix Player and what not to. |
| [`docs/UI.md`](docs/UI.md) | Screens, states and interaction rules. |
| [`docs/TASKS.md`](docs/TASKS.md) | Granular checklist with IDs and dependencies. |
| [`docs/decisions/`](docs/decisions/README.md) | Accepted and open decisions with alternatives. |
| [`.opencode/status.md`](.opencode/status.md) | Current phase, next action, evidence. |

---

## License

PhoneCam is licensed under the GNU Affero General Public License v3.0.
The desktop framework (`vk_canvas`, `app_shell`) is AGPL-3.0. The Android app
(`camera_without_blood`) is AGPL-3.0 and has its own
`THIRD_PARTY_NOTICES.md`; its submodules keep their own licenses.

Third-party dependencies and their licenses are listed in
[`docs/REUSE.md`](docs/REUSE.md) and [`docs/decisions/0006-licensing.md`](docs/decisions/0006-licensing.md).
Do not add a dependency without adding it there.

The prototype is preserved as-is. Its original authorship and behavior are the
requirements baseline; see [`prototype/`](prototype/).
