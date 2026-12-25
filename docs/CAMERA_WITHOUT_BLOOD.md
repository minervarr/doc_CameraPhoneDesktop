# Analysis — `libs/camera_without_blood` (optional post-v1)

Status: post-v1 reference analysis, 2026-11-24.
**This is not the v1 path.** v1 Android is a self-contained C++
`NativeActivity` using Camera2 NDK + MediaCodec NDK in `android/` (ADR 0009).
This document is kept for the later RAW/highest-quality track and for adding
resolution/quality controls to the original recorder app. It must not be used
to justify linking the recorder into the v1 webcam APK.

Path: `libs/camera_without_blood`
Remote: `https://github.com/minervarr/camera_without_blood`
Pinned commit: `bd1b85b957512685a85780f8464219d65e93ad63`

---

## 1. Executive summary

`camera_without_blood` is a mature **Android camera recorder**, not a webcam
streamer. It solves hard Camera2/HDR/RAW problems:

- Java Camera2 session for HLG10/HDR and RAW, because the 10-bit dynamic-range
  profile has no NDK equivalent.
- Native Vulkan preview via `AHardwareBuffer` (`Renderer::update_camera_frame`).
- MediaCodec HEVC Main10 encoding with a JNI drain path that delivers codec
  config + access units to native.
- A foreground service + wake lock for background/screen-off capture.
- Runtime permission handling via JNI, a native Vulkan UI, orientation, and a
  clean `AppView` lifecycle.

It has **no networking, streaming, webcam mode or desktop client**. Its encoder
is configured for recording quality (largest sensor resolution, HEVC Main10, up
to ~200 Mbps), which is wrong for a low-latency webcam.

**v1 decision:** do not use it. Build a direct C++ Camera2/MediaCodec app in
`android/` (ADR 0009). The direct path is smaller, faster to iterate, and has
no Java camera session or ONNX/audio/ISP/muxer baggage.

**Post-v1 use:** if the RAW/highest-quality track or the recorder's own
resolution/quality controls are needed, this document is the starting point.
Any reuse then must keep the two builds separate: no webcam code in the
`camera` APK, and no recorder/ONNX stack in the webcam APK. The rest of this
document analyzes that option; it is not a v1 task.

Why v1 was changed to the direct path:

- `camera_without_blood` is a recorder; its encoder is not a webcam profile.
- Reusing it unmodified cannot give 720p/1080p H.264; the encoder config is
  private and hardwired to max-resolution HEVC.
- Modifying it first couples v1 to a heavy app with Java/HDR/RAW/AI.
- Android's Camera2 NDK + MediaCodec NDK is the direct, efficient path and is
  self-contained.

---

## 2. What is in the repository

Gradle modules:

| Module | Type | Role |
|---|---|---|
| `:camera` | Android library | The whole camera scene: native `libcamera_recorder.so`, Java `HdrCameraSession`, `CameraActivity`, `RecordingService`, UI, assets. Produces the `.aar`. |
| `:engine-audio` | Android library | `audio_engine`'s Java as a coordinate; not needed for webcam. |
| `:demo` | Android app | Thin launcher that opens `CameraActivity`. The on-device build. |

Native layout (`camera/src/main/cpp/`):

| Path | Role | Webcam need |
|---|---|---|
| `main.cc` | `android_main`, `AndroidHost`, `App` | **Reuse pattern**; new `webcam/src/main/cpp/main.cc` instead. |
| `app.cc/.hh` | AppView lifecycle, Vulkan, UI, Recorder | **Reuse pattern**, not the recorder itself. |
| `jni/jni_camera.cc/.hh` | Java `HdrCameraSession` bridge; preview + record sinks | **Post-v1 only**; requires a config seam. |
| `camera/camera.cc` | Camera2 NDK still/RAW path | Not needed for webcam (live session is Java). |
| `camera/still_writer.cc` | YUV still → PNG | Only needed because `jni_camera.cc` implements the JNI still method; keep or stub. |
| `camera/dng_*`, `hdr_merge`, `mtb_align` | DNG/HDR stills | Not needed. |
| `isp/` | RAW16 → Vulkan compute demosaic/PQ → HEVC | **Not needed** for webcam. |
| `recorder/` | Recorder state machine, muxer, audio, finalize | **Not needed**; webcam has its own controller. |
| `audio/` | USB/AAudio + FLAC + DeepFilterNet | **Not needed** (no audio in v1). |
| `muxer/` | MKV via libmatroska | **Not needed**. |
| `ui/ui.cc` | Direct `Canvas` shutter UI | **Reuse pattern**; new webcam status UI. |
| `logger.cc`, `permissions.hh`, `archive.cc` | Logging, JNI permission list, path helper | Reuse the patterns; trim the permission list. |

Java layout (`camera/src/main/java/io/nava/camera/`):

| File | Role | Webcam need |
|---|---|---|
| `HdrCameraSession.java` | Camera2 session, preview HWB, HLG/RAW encoder, encoder drain, stills | **Post-v1 only**; would need a webcam config/AVC path. |
| `RecordingService.java` | Foreground service + partial wake lock | **Post-v1 only**; v1 has no Java service. |
| `CameraActivity.java` | `AppShellActivity` + host result/launch config | Not needed in the slim webcam app; `WebcamActivity` replaces it. |
| `CameraLauncher.java` | Intent helper | Not needed. |

Framework pins in this repo:

| Repo | Pin | Note |
|---|---|---|
| `Vk_Canvas_Lb_LAW` | `234295950ddca870602bb160f4c4963e382448ed` | Older than Matrix Player's `6292ece`; **no `ui/` toolkit**, uses direct `Canvas`. |
| `app_shell` | `ec4d8fa5cd0b2e70f07c2c5c538f8be08a254cfb` | Separate submodule; expects `ui_min_text_size.gen.h` (the camera CMake writes a fallback). |
| `audio_engine` | `8e549a9caf1aa9fcbac9fe89ea795325d08d2e00` | Not needed for webcam. |
| `vulkan_font_engine` | `4dbaf84...` (nested) | Comes with the canvas pin. |

**The Android stack and the desktop stack are not the same version.** The
desktop plan uses Matrix Player's `vk_canvas` `6292ece` (with `ui/` and
`app_shell` folded in). This camera app uses the older separate `app_shell` and
no `ui/`. Do not mix headers or assume `ui::Context` exists on Android. The
shared contract between the two is the wire protocol, not UI code.

---

## 3. What was verified on this machine

### 3.1 Gradle configuration works

Using Matrix Player's Gradle 9.5 wrapper (the camera repo does not commit
`gradlew`; its `.gitignore` excludes it):

```bash
cd ~/code/minervarr/matrix_player/android
ANDROID_HOME=$HOME/Android/Sdk ANDROID_SDK_ROOT=$HOME/Android/Sdk \
  sh ./gradlew -p ~/code/minervarr/camera-phone-desktop/libs/camera_without_blood \
  :camera:tasks --dry-run --no-daemon
# BUILD SUCCESSFUL
```

Installed SDK: platforms `android-36`, `android-37.0`, `android-37.2`; build
tools 36/37; NDK 29.0.14206865. `compileSdk 37` is present.

### 3.2 The full native build currently fails on ONNX Runtime

```bash
... sh ./gradlew -p .../libs/camera_without_blood :camera:assembleDebug --no-daemon
# ninja: error: '.../libs/thirdparty/onnxruntime/lib/arm64-v8a/libonnxruntime.so'
#   needed by '.../libcamera_recorder.so', missing and no known rule to make it
```

`libs/thirdparty/onnxruntime` contains headers only; the `.so` is git-ignored.
`scripts/build_onnxruntime.sh` builds it from source: **30–99 minutes, several
GB, network access**, for the DeepFilterNet audio denoiser. A webcam does not
need any of it.

This is the strongest argument for a **slim webcam native target** instead of
building the full recorder app for the post-v1 track.

### 3.3 Other build/repo facts

- `camera/build.gradle`: `compileSdk 37`, `minSdk 26`, NDK
  `29.0.14206865`, **arm64-v8a only**, no `targetSdk` (library), `abiFilters`.
- `demo/build.gradle`: `targetSdk 28`, and it contains a **hardcoded
  keystore password** (`storePassword`/`keyPassword`) while `bruno.jks` is
  absent. Do not reuse that signing config; use debug signing for development
  and an external keystore for release.
- `gradlew`/`gradle/` are git-ignored, so a fresh clone cannot build with
  `./gradlew` until a wrapper is generated. `scripts/build.sh` says it will
  generate one, but it needs a system `gradle`, which is not installed here.
  Add a committed wrapper (or use the parent's wrapper).
- `camera/src/main/cpp/compile_commands.json` is committed and contains
  Windows absolute paths. It is stale; remove it from git and ignore it.
- `camera/src/main/assets/shaders/*.spv` are committed even though CMake
  regenerates them. Decide whether to keep them as a fallback; do not let stale
  ones mask a shader build failure.
- No automated tests. Verification is on-device.
- `settings.gradle` currently includes `:demo`; `scripts/build.sh` has a
  stale "reference-only / placeholder" comment. Clean this up.
- `.gitignore` ignores `*.so`, `*.spv`, `*.jks`, `gradlew`, which is why the
  full build is not reproducible from a fresh clone.

Device verification history in `CLAUDE.md`:

- Galaxy S23 Ultra: RAW_PQ 4080×3060 at 30 fps, HEVC Main10 PQ.
- Moto G06: no RAW; legacy HLG video + YUV→PNG stills; HEVC encoder capped
  around 1440×1088.

This matters for webcam expectations: do not assume 1080p30 H.264 is
available on every device; query MediaCodec capabilities and fall back.

---

## 4. Existing pipeline vs webcam requirements

| Requirement | Existing recorder | Webcam needs | Gap |
|---|---|---|---|
| Capture | Java Camera2, HLG/RAW | Java Camera2 (SDR) | Add a webcam mode that skips HDR/RAW/still streams. |
| Preview | Java ImageReader → HWB → Renderer | Same | Reuse. |
| Encoder | Java MediaCodec HEVC Main10, max sensor size, up to ~200 Mbps, 1 s GOP | H.264 baseline/main, 720p/1080p, 30 fps, CBR 4–10 Mbps, 1 s GOP, low latency | Add a webcam encoder config; reuse the drain loop. |
| Output | MKV muxer | Framed TCP | Add `StreamSink`/`WebcamStreamer`; no muxer. |
| Audio | USB/AAudio → FLAC + AI denoise | None in v1 | Exclude audio sources. |
| Stills | DNG/PNG | None | Skip still streams; keep JNI stubs if needed. |
| UI | Shutter + PHOTO/VIDEO | Server status, preview, start/stop, pairing | New status UI; reuse Canvas/AppView. |
| Background | Foreground service + wake lock | Same, desirable | Reuse `RecordingService`. |
| Permissions | Camera, audio, storage | Camera, network, foreground service | Trim/declare. |
| Build | Full app + ORT/ncnn/matroska/FLAC | Camera + canvas + protocol only | Slim CMake target. |

---

## 5. Post-v1 option: slim `:webcam` module (not v1)

**Do not implement this in v1.** It is the option if the project later decides
to reuse the camera engine for the RAW/high-quality track.

Add a **new Android application module** to `camera_without_blood`:

```text
camera_without_blood/
  webcam/
    build.gradle                 com.android.application
    src/main/AndroidManifest.xml
    src/main/java/io/nava/phonecam/
      WebcamActivity.java        extends io.nava.appshell.AppShellActivity
      (optional) WebcamService.java  if not reusing RecordingService
    src/main/cpp/
      CMakeLists.txt             slim target: libcamera_recorder.so
      main.cc                    android_main -> WebcamApp
      webcam_app.cc/.hh          AppView: renderer, preview, UI, server
      webcam_ui.cc/.hh           direct Canvas status screen
      webcam_streamer.cc/.hh     TCP server, protocol, sinks
      webcam_encoder.cc/.hh      config + packet queue (or drive JNI directly)
      protocol/                  shared protocol (see below)
    src/main/assets/shaders/     compiled by CMake
    src/main/assets/fonts/       copied by CMake
```

`webcam/build.gradle`:

- `namespace 'io.nava.phonecam'`
- `applicationId 'io.nerio.phonecam'`
- `compileSdk 37`, `targetSdk 36`, `minSdk 26`, NDK `29.0.14206865`
- `abiFilters 'arm64-v8a'` for the post-v1 target (the camera/encoder path is
  device-verified on arm64; x86_64 emulator support can be added later if
  MediaCodec allows)
- `externalNativeBuild.cmake.path 'src/main/cpp/CMakeLists.txt'`
- `sourceSets.main.java.srcDirs += [
      '../camera/src/main/java',                 // HdrCameraSession, RecordingService
      '../libs/firstparty/app_shell/platform/android/java' // AppShellActivity
  ]`
- `sourceSets.main.jniLibs`/assets: let CMake/AGP handle the `.so` and assets.
- Dependencies: none from `:camera` (that would pull the heavy AAR). The Java
  source is compiled from the shared source directory; the native library is
  built by this module.

`webcam/src/main/AndroidManifest.xml`:

- `CAMERA`, `INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`,
  `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_CAMERA`, `WAKE_LOCK`.
- `WebcamActivity` as `android.app.NativeActivity`, `android.app.lib_name`
  = `camera_recorder` (the Java `HdrCameraSession` static block loads that
  name), `configChanges` as in the camera app.
- `io.nava.camera.RecordingService` with `foregroundServiceType="camera"`
  (no microphone in v1).
- No `CameraActivity`/`CameraLauncher` needed; they can stay compiled but not
  declared.

### 5.0 First: a camera profile/config seam (not a whole module)

Do this before the `:webcam` module. It is the “resolution and simpler
configurations” layer the project actually needs.

Add a small, generic value object in the camera app:

```text
io.nava.camera.CameraConfig
  int     width
  int     height
  int     fps
  int     bitrate
  String  codec          // "h264" | "hevc"
  int     facing         // front | back | external
  Mode    mode           // RECORD | WEBCAM
  boolean hdr            // only meaningful for RECORD
```

Add to `HdrCameraSession`:

- `setConfig(CameraConfig)` — call before `startPreview()`.
- `getActiveConfig()` — the actual values after capability validation, not
  the requested ones.
- `listCapabilities()` — cameras, facing, sensor orientation, supported
  sizes/fps, encoder codecs/profiles. A JSON string over JNI is enough for
  v1; do not add a new serialization dependency.
- A `configureEncoder()` branch:
  - no config set: preserve today’s recorder behavior exactly (HEVC Main10,
    max resolution, existing bitrate heuristic);
  - `WEBCAM`: AVC/H.264 (fallback HEVC only if explicitly allowed), requested
    size/fps, CBR where supported, 1 s GOP, SDR BT.709 limited, no RAW/still
    readers.
- `pickCamera(facing)` instead of `pickBackCamera()` when a config is set.
- “Closest supported” fallback: choose the nearest advertised resolution/fps
  and report the actual values; never silently pick an unadvertised mode.
- The recorder’s `CameraActivity`/`Recorder` code stays untouched; a caller
  without a config gets the old behavior.

This seam benefits **both** products: the recorder can later expose resolution
and fps choices, and the webcam module gets a supported profile without
hardcoding.

Only after this exists does `:webcam` become a thin network/UI module.

### 5.1 Native target

`webcam/src/main/cpp/CMakeLists.txt` builds a **slim** `camera_recorder`
shared library. The camera app's `app_shell` pin expects a generated
`ui_min_text_size.gen.h`; generate the same fallback the camera app writes
(`kMinReadableTextSizePx = 8.0f`) before `add_subdirectory(app_shell)`:

```cmake
set(_gen_dir ${CMAKE_BINARY_DIR}/generated)
file(MAKE_DIRECTORY ${_gen_dir})
file(WRITE ${_gen_dir}/ui_min_text_size.gen.h
    "// Auto-generated fallback for cross-compilation.\n"
    "#pragma once\n"
    "static constexpr float kMinReadableTextSizePx = 8.0f;\n")
```

Then the slim target:

```cmake
set(CAMERA_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/../../../..)  # webcam/src/main/cpp -> camera_without_blood
set(CAMERA_CPP  ${CAMERA_ROOT}/camera/src/main/cpp)
set(CANVAS_DIR  ${CAMERA_ROOT}/libs/firstparty/Vk_Canvas_Lb_LAW)
set(APP_SHELL_DIR ${CAMERA_ROOT}/libs/firstparty/app_shell)
set(NATIVE_GLUE ${ANDROID_NDK}/sources/android/native_app_glue)
# PHONECAM_PROTOCOL_DIR is passed by the parent build/script.

add_library(camera_recorder SHARED
    main.cc
    webcam_app.cc
    webcam_ui.cc
    webcam_streamer.cc

    # Shared camera bridge (no recorder, no ISP, no muxer)
    ${CAMERA_CPP}/jni/jni_camera.cc
    ${CAMERA_CPP}/logger.cc
    ${CAMERA_CPP}/camera/still_writer.cc   # only for the JNI still symbol
    ${CANVAS_DIR}/platform/android/android_platform.cc
    ${NATIVE_GLUE}/android_native_app_glue.c

    # Shared protocol implementation
    ${PHONECAM_PROTOCOL_DIR}/protocol.cc
)
```

It links:

```cmake
vk_canvas_core app_shell app_shell_android
android log vulkan
```

It does **not** add `ncnn`, `onnxruntime`, `FLAC`, `libebml`, `libmatroska`,
`soxr`, `kiss_fft`, `usb1`, `aaudio`, or the ISP/audio/muxer sources. That is
the point: a webcam APK does not need a 30–99 minute ONNX build or a multi-GB
native tree.

### 5.2 Java changes (additive, shared with the recorder)

`HdrCameraSession.java`:

- Add a `webcamMode` field and `setWebcamConfig(int w, int h, int fps,
  int bitrate, String codec, int facing)`.
- In `startPreview`:
  - if `webcamMode`, skip the RAW reader and still reader setup;
  - choose `recordWidth/Height` from the requested size (clamped to advertised
    sizes; default 1280×720);
  - choose a small preview size;
  - call `configureWebcamEncoder()` instead of `configureEncoder()`;
  - `pickCamera(facing)` instead of `pickBackCamera()`.
- `configureWebcamEncoder()`:
  - `MediaCodec.createEncoderByType(MIMETYPE_VIDEO_AVC)`; fall back to HEVC only
    if AVC is unavailable and the desktop advertised HEVC (v1 does not).
  - `COLOR_FormatSurface`, requested width/height, fps 30,
    `KEY_BIT_RATE` (e.g. 6 Mbps at 1080p, 3 Mbps at 720p),
    `KEY_BITRATE_MODE = BITRATE_MODE_CBR` (fallback VBR),
    `KEY_I_FRAME_INTERVAL = 1`,
    `KEY_PROFILE = AVCProfileMain` (fallback baseline/default),
    `KEY_PRIORITY = 0` (realtime) and, where supported, `KEY_OPERATING_RATE`
    or `KEY_LATENCY`.
  - No BT.2020/HLG/PQ color tags; SDR BT.709 limited is the webcam default.
- `startRecording`/`stopRecording`: reuse the legacy branch; it already starts
  the encoder, adds the surface to the repeating request, drains output and
  calls `nativeOnVideoFormat`/`nativeOnVideoPacket`.
- Keep the raw/still code paths for the recorder; they are simply unused in
  webcam mode.
- Add a camera-facing selector; recreate the session on change (a visible
  reconfiguration is acceptable).

`jni_camera.cc`:

- Add `hdr_set_webcam_config(...)` mapping to the Java setter.
- Keep `hdr_start_preview`, `hdr_start_recording`, `hdr_stop_recording`.
- `RecordSink` already gives native exactly what the streamer needs: CSD +
  access units + PTS + keyframe.
- `PreviewSink` already gives the HWB for the phone UI.
- Provide no-op implementations for still/raw/USB sinks if the slim target does
  not use them; the Java methods are never called in webcam mode.

### 5.3 Native `WebcamApp`

Keep it small and separate from `Recorder`:

```text
WebcamApp : AppView
  host_ (AndroidHost)
  renderer_ (vk_canvas Renderer)
  canvas_/font_/ui_
  WebcamStreamer server_
  jni::hdr_init(preview, record, ...)
  onAppForegrounded: hdr_start_preview(); server_.start()
  onAppBackgrounded: keep streaming (RecordingService + wake lock) or stop;
                    v1 may keep it alive because the service holds the camera
  onSurfaceLost/Recreated: renderer only; camera survives
  shutdown: server_.stop(); hdr_stop_recording(); hdr_stop_preview()
```

- Preview sink: `renderer_->update_camera_frame(hb, release)`.
- Record sink: enqueue CSD/packets to `WebcamStreamer`; never block the Java
  drain thread (bounded queue, drop old non-key frames).
- Server: one client, protocol from `docs/PROTOCOL.md`, control messages map to
  `hdr_set_webcam_config` / start/stop / keyframe request.
- UI: direct `Canvas` (the older `Vk_Canvas` pin has no `ui::Context`):
  preview + status + server address/code + Start/Stop; keep it simple.

### 5.4 Protocol sharing

The desktop `core/` and the Android `webcam/` need the same framing/control
code. Options, in order:

1. **Shared directory in this parent repo** (`shared/protocol/`), passed to the
   Android CMake as `-DPHONECAM_PROTOCOL_DIR=...`. Best for this integration
   repo; one source of truth.
2. A tiny `phonecam_protocol` git submodule under
   `camera_without_blood/libs/firstparty/`, if the camera app must build
   standalone.
3. Duplicate from the spec only as a last resort; the protocol is small but
   drift is a real risk.

Do not put the protocol inside the desktop `core/` and include it from Android
by relative path across a submodule; that breaks standalone builds.

---

## 6. Alternative considered: add webcam mode to the full `:camera` app

Pros:

- One APK with recording + webcam.
- No new module; reuse `Recorder`/`App`/UI directly.
- Least new file structure.

Cons:

- Requires the full ONNX Runtime build (30–99 min) or a missing `.so`.
- Ships ncnn, ONNX, audio, muxer, ISP, FLAC and matroska in a webcam APK.
- `Recorder` is a recording state machine with muxer/audio/finalize; using it
  for streaming means adding a mode to a class whose contract is "write a
  file", not "stream".
- The full app's camera pipeline is tuned for recording quality; webcam needs
  a different encoder profile anyway.
- A large APK and a heavy build make iteration slow.

Verdict: keep the recorder app as-is; this is a post-v1 option. v1 uses the
self-contained C++ Camera2/MediaCodec app. If a combined app is ever wanted,
add a product flavor that shares the native target, not the ORT stack.

---

## 7. Concrete changes required in `camera_without_blood`

These are the work items for the next agent; the parent repo's docs must point
to them.

1. **Repo hygiene**
   - Commit a Gradle wrapper (`gradlew`, `gradlew.bat`, `gradle/wrapper/*`) or
     add a parent build script that uses Matrix Player's wrapper. Remove
     `gradle/` and `gradlew` from `.gitignore` if committing.
   - Remove `demo/build.gradle`'s hardcoded keystore password. Use debug
     signing for development; read release secrets from environment/keystore
     outside the tree. Do not reuse `bruno.jks`.
   - Remove `camera/src/main/cpp/compile_commands.json` from git; add it to
     `.gitignore`.
   - Decide whether committed `.spv` assets are a fallback; if not, remove
     them and ignore `*.spv` only in the build output, not the source asset
     directory.
   - Clean the stale `settings.gradle`/`scripts/build.sh` demo placeholder.
2. **Add `:webcam` module** as described in §5.
3. **Parameterize `HdrCameraSession`** for webcam config, AVC, facing, and
   request sizes. Keep the recorder behavior unchanged when `webcamMode` is
   false.
4. **Add `jni::hdr_set_webcam_config`** and no-op sinks for unused paths.
5. **Add the native `WebcamApp`/streamer/UI** and the shared protocol.
6. **Declare network/foreground permissions** in the webcam manifest; keep the
   camera permission request path (JNI `checkSelfPermission`/`requestPermissions`
   already exists in `permissions.hh`; trim the list to camera only for webcam).
7. **Add the recorder's own resolution/quality controls**: use the same
   `CameraConfig`/capability seam to expose resolution, fps, bitrate and
   record/webcam mode in the camera UI. Keep RAW/PQ as the opt-in
   highest-quality mode, not the forced default.
8. **Add a device test log**: install the webcam APK, confirm preview, stream
   start/stop, foreground/background, screen-off, reconnect.
9. **Optional slim recorder**: add `CAMERA_WEBCAM_ONLY` to the existing
   `:camera` CMake later if the user wants a single small APK. Not required for
   the `:webcam` module.

---

## 8. Compatibility and risks

| Risk | Impact | Mitigation |
|---|---|---|
| Android and desktop use different `vk_canvas`/`app_shell` pins | UI code cannot be shared; headers drift | Share only the protocol; keep Android on the camera repo's pins; upgrade later as a deliberate change. |
| `HdrCameraSession` is tuned for HEVC/HLG | Webcam H.264 config is a new branch | Additive `webcamMode`; do not change the recorder path. |
| Some devices lack a low-latency AVC encoder at 1080p30 | Lower resolution/bitrate or fall back to HEVC later | Query `MediaCodecInfo.VideoCapabilities`; advertise actual values; fall back to 720p. |
| Java encoder drain uses a 10 ms dequeue timeout | Latency/jitter | Fine for 30 fps; add a bounded send queue and a keyframe request on overflow. |
| Front/back switch requires session recreation | Brief preview gap | Accept and show "reconfiguring"; do not pretend seamless. |
| Foreground service type includes microphone in the current manifest | Unnecessary permission on webcam | Use a webcam manifest with `camera` only; keep microphone for the recorder app. |
| `camera` app's `RecordingService` notification says "Camera active" | Cosmetic | Rename/parameterize for webcam later. |
| Full camera app has no tests | Regressions | Add unit tests for the new protocol/queue; device test matrix. |
| The camera repo's `.gitignore` hides the wrapper and binaries | Fresh clone cannot build | Commit wrapper; document `libs/thirdparty/onnxruntime` only for the full recorder. |

---

## 9. Can we avoid modifying `camera_without_blood`? (post-v1)

This section applies only if the post-v1 track chooses to reuse the recorder.
It does not affect v1, which does not use this project at all.

Short answer: **not for a proper webcam.** The app exposes no public seam for
the webcam profile. `HdrCameraSession` has no public setter for resolution,
codec, bitrate or GOP; `configureEncoder()` is private and hardcodes HEVC
Main10, the largest sensor resolution and a bitrate derived from that
resolution. Its preview is around 480–720 px wide and is delivered only to the
app's own native renderer; its encoded packets are delivered only to its own
`RecordSink`/recorder.

The options, in order of product quality:

| Option | What it means | Verdict |
|---|---|---|
| **A. Small additive config seam + a separate `:webcam` module** | Add a `CameraConfig`/capability API to `HdrCameraSession` (resolution, fps, bitrate, codec, facing, record/webcam mode) with an AVC-720p/1080p branch; add `hdr_set_config`/`hdr_list_capabilities` to `jni_camera`; keep the recorder path unchanged. | **Post-v1 recommended if this track is revived.** The recording behavior is untouched, the change is upstreamable, and a webcam profile becomes possible. |
| **B. Strict no-modification, separate camera path** | Do not touch `camera_without_blood`; write a new Camera2/MediaCodec webcam session in our module. | Works, but discards most of the camera app's value; it is a new camera implementation. |
| **C. Copy the sources into our module** | Vendor an unmodified upstream copy, then modify the copy. Upstream stays clean. | Upstream untouched, but you maintain a fork/copy; not recommended. |
| **D. Unmodified max-quality tap** | Build a native lib from the unmodified Java/native sources and receive `RecordSink` packets; no Java change. | Technically works, but the stream is max-resolution HEVC Main10 at up to ~200 Mbps. Not viable over Wi-Fi and very heavy to decode. |
| **E. Unmodified preview + own encoder** | Use the unmodified preview HWB and feed our own encoder via EGL/GLES. | Preview is ~480–720 px; not a quality webcam. Full-res RAW16 would require reimplementing the ISP. |

Reflection into private fields is technically possible but brittle, version-
sensitive and effectively a hidden modification. Do not do it.

**Post-v1 recommendation:** option A. The diff is small and additive:

- `CameraConfig` + `HdrCameraSession.setConfig(...)`,
  `getActiveConfig()`, `listCapabilities()`, a `pickCamera(facing)` helper and
  an AVC/720p/1080p branch in the encoder configuration.
- `jni_camera.{hh,cc}`: `hdr_set_config(...)` and
  `hdr_list_capabilities(...)`.
- No changes to `Recorder`, `App`, the ISP, audio, muxer, stills or the demo.

If the answer is "no changes at all", choose option B and accept that the
Android camera implementation is no longer "most of the library"; it becomes a
new, smaller webcam session.

---

## 10. What stays from the previous plan

- The wire protocol in `docs/PROTOCOL.md` is unchanged: control JSON, binary
  media framing, H.264, pairing, discovery.
- The desktop app (Linux first) is unchanged: `vk_canvas` + `app_shell` from
  Matrix Player, FFmpeg decode, `v4l2loopback`.
- The transport plan is unchanged: Wi-Fi TCP first, `adb forward` second, AOA
  later.
- The Linux virtual-camera design is unchanged.
- The Windows virtual-camera spike is unchanged.

What changed: v1 Android is **not** an extension of `camera_without_blood`.
It is a self-contained C++ Camera2/MediaCodec app in `android/`. This document
is the post-v1 RAW/high-quality reference, not the current build.

---

## 11. First commands for the next session (v1)

```bash
cd /home/nerio/code/minervarr/camera-phone-desktop

# v1 does not need the camera recorder. Keep it uninitialized for a lean build.
# git submodule update --init libs/camera_without_blood   # optional post-v1 only

# Android v1: create/enter android/, then:
cd android
sh gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-arm64-v8a-debug.apk
adb logcat -s PhoneCam:V AndroidHost:V
```

The camera recorder's Gradle/ONNX/RAW commands are not part of v1. They are
only relevant if the post-v1 track is explicitly started.

