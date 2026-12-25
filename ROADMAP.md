# Roadmap

Status: living document. Last updated: 2026-11-24.
This file is the durable memory for the project direction. Update the "Current
position" block and the phase table whenever work advances, and keep
[`.opencode/status.md`](.opencode/status.md) in sync.

---

## Current position

- **Phase:** 0 — Documentation and handoff (DONE); direct-path decision
  (DONE).
- **Last completed:** The design set was written, the camera recorder was
  analyzed, and the project direction was simplified: **v1 does not depend on
  `camera_without_blood`**. The v1 Android app is a self-contained C++
  `NativeActivity` using Camera2 NDK + MediaCodec NDK. The recorder remains an
  optional post-v1 reference for RAW/high-quality work.
- **Next action:** Phase 1A — create the self-contained Android shell in
  `android/`: Gradle project, NativeActivity, vk_canvas/app_shell, Camera2 NDK
  permission/preview, and an empty streamer. See `docs/TASKS.md` P1A.
- **Blocking decisions:** none for Phase 1A. A real Android phone is needed to
  verify Camera2/encoder behavior. Background/screen-off streaming needs a
  Java foreground service and is deferred; v1 streams in the foreground.
- **Resume phrase:** `continue Phase 1A — self-contained Android shell`.
- **Canonical architecture:** [`ARCHITECTURE.md`](ARCHITECTURE.md).
- **Camera recorder analysis:** [`docs/CAMERA_WITHOUT_BLOOD.md`](docs/CAMERA_WITHOUT_BLOOD.md)
  (optional post-v1, not the v1 path).
- **Canonical wire format:** [`docs/PROTOCOL.md`](docs/PROTOCOL.md).
- **Task checklist:** [`docs/TASKS.md`](docs/TASKS.md).

### How to resume after a context cleanup

```bash
cd /home/nerio/code/minervarr/camera-phone-desktop
cat docs/INDEX.tex
cat .opencode/status.tex
cat .opencode/todo.tex
cat ROADMAP.tex
cat docs/TASKS.tex
```

Then find the first unchecked task in the current phase. Do not start a later
phase while the current phase's acceptance criteria are unmet.

---

## 1. Product definition

PhoneCam makes an Android phone usable as a webcam in any desktop application
that accepts a camera, without `scrcpy`, `adb` scripts or a GTK side panel at
runtime.

### v1.0 scope

- Android: a **self-contained C++ `NativeActivity`** using Camera2 NDK +
  MediaCodec NDK, with H.264 over Wi-Fi or USB. No Java UI; the only JNI is
  runtime camera permission. `camera_without_blood` is not a v1 dependency.
- Linux desktop app that decodes, previews and publishes a `v4l2loopback`
  camera.
- Camera selection (front/back/external), resolution (720p/1080p), frame rate
  (30/60 where supported), bitrate, rotation, mirror and vertical flip, all
  changeable while running.
- Device discovery on the LAN, manual IP fallback, six-digit pairing.
- Reconnect after unplug, app background, Wi-Fi drop or decoder restart.
- Packageable Linux build (Arch package and a self-contained tarball) and a
  signed Android APK.
- English UI; Spanish is a later pass once the UI is stable.

### Explicit non-goals for v1.0

- iOS or macOS.
- Audio capture (phone microphone) or a virtual microphone in the webcam path.
- Cloud relay, account system, telemetry.
- RAW/ISP/DNG recording, HDR stills, FLAC/DeepFilterNet, MKV muxing and the
  `camera_without_blood` recorder stack. Those are a later, separate track.
- Background/screen-off streaming in v1. It needs a Java foreground service;
  v1 streams while the app is foreground and keeps the screen awake.
- Multiple simultaneous phones or multiple desktop viewers.
- X11-only Linux sessions. The framework backend is Wayland; X11 support would
  be a new backend in `vk_canvas`, not an app feature.
- A kernel-mode Windows camera driver. Phase 6 investigates user-mode options
  first.

### Quality bar

The project's own standard is Matrix Player's: native, auditable, measured,
and honest about what each platform cannot do.

1. **No runtime dependency on scrcpy or adb for Wi-Fi mode.** USB mode may use
   `adb forward` in Phase 5 because it is the pragmatic bridge; AOA is the
   long-term self-contained path.
2. **No per-frame allocation in steady state** on the UI thread. The media
   threads may use bounded pools, but the render loop must not allocate.
   The Phase 3 preview using per-frame `create_texture` is an explicit,
   measured exception until the streaming texture API lands (ADR 0005); it
   cannot be the final state of a release.
3. **Latency and frame rate are measured, not claimed.** Every performance
   claim in a phase report names the method and the machine.
4. **Failures are actionable.** Every user-visible error says what failed and
   what to do next; the details expander carries the raw log tail.
5. **One canonical place per fact.** Code holds invariants; rationale lives in
   `docs/decisions/`; this file holds direction.

---

## 2. Phase overview

| Phase | Deliverable | Status | Gate to leave the phase |
|---|---|---|---|
| 0 | Documentation + handoff + direct-path decision | **DONE** | Docs reviewed; v1 path unambiguous. |
| 1A | Self-contained Android shell builds and runs | planned | NativeActivity APK with Vulkan UI + Camera2 preview; no camera_without_blood, no ONNX. |
| 1B | Desktop shell builds and runs | planned | Desktop window + empty PhoneCam screen on Wayland. |
| 2 | Protocol + discovery | planned | Desktop discovers and controls a phone with no media yet. |
| 3 | Media vertical slice | planned | Live 720p30 preview on desktop over Wi-Fi, controlled from desktop, using native Camera2 + MediaCodec. |
| 4 | Linux virtual camera | planned | OBS/Chrome/Zoom see PhoneCam at 1080p30; package installs and uninstalls cleanly. |
| 5 | USB transport | planned | One-click USB mode via `adb forward`; AOA decision recorded. |
| 6 | Windows desktop | planned | Windows 11 app decodes, previews and exposes a virtual camera; packaged. |
| 7 | v1.0 polish | planned | Acceptance matrix green, docs updated, license audit complete. |
| 8 | Optional RAW/high-quality track | deferred | `camera_without_blood` resolution/quality controls and RAW path, only if v1 is stable. |

Phases are sequential for the vertical slice. Phase 6 hardware work can start
in parallel only after Phase 4 freezes the media core.

---

## 3. Phase 0 — Documentation and handoff (DONE)

**Goal:** make the next agent productive without re-investigating the
prototype or Matrix Player.

Deliverables:

- [x] `README.md` — product, status, architecture at a glance, doc index.
- [x] `ROADMAP.md` — this file.
- [x] `ARCHITECTURE.md` — components, data flow, threading, build topology.
- [x] `AGENTS.md` — rules, commands, boundaries, first task.
- [x] `docs/PROTOCOL.md` — complete v1 wire format.
- [x] `docs/PLATFORMS.md` — Linux, Android, Windows setup.
- [x] `docs/TESTING.md` — unit, integration, manual, performance.
- [x] `docs/REUSE.md` — what to reuse and what to leave behind.
- [x] `docs/UI.md` — screens and states.
- [x] `docs/TASKS.md` — granular checklist.
- [x] `docs/BOOTSTRAP.md` — exact repository initialization commands.
- [x] `docs/CAMERA_WITHOUT_BLOOD.md` — optional post-v1 recorder analysis and
      RAW/high-quality reference (not the v1 path).
- [x] `docs/decisions/` — accepted and open decisions.
- [x] `.opencode/{status,context,todo}.md` — live handoff state.
- [x] `scripts/bootstrap.sh` and `scripts/check-pins.sh` — idempotent
      submodule/vendor setup and verification.
- [x] `LICENSE` — AGPL-3.0.
- [x] `.gitignore`.

Acceptance: a new engineer can name the next file to create, the next command
to run, and the acceptance test for Phase 1A/1B without asking a question.

---

## 4. Phase 1 — Self-contained Android and desktop shells

**Goal:** prove both targets before writing any media code. On Android, a
self-contained C++ `NativeActivity` in `android/` must build, install and show
the live Camera2 preview. On the desktop, an empty PhoneCam window must open on
Wayland. No `camera_without_blood` and no ONNX/ncnn/muxer/FLAC in v1.

The earlier plan considered reusing `camera_without_blood`; that is superseded
for v1. The recorder remains a post-v1 reference. See
[`docs/decisions/0009-direct-camera-path.md`](docs/decisions/0009-direct-camera-path.md).

### Phase 1A — Self-contained Android shell

**Goal:** prove the direct path before media. A native `NativeActivity` APK
with the Vulkan shell and a live Camera2 NDK preview, built from `android/` in
this repo, with no `camera_without_blood`, no ONNX/ncnn/matroska/FLAC/ISP and
no Java UI.

The camera recorder submodule is optional and not required for this phase.

#### P1A.1 Framework initialization

- Add `framework/vk_canvas` at Matrix Player's pin
  (`6292ecef6263207e87a5cdabb8f3f52e41c69e7c`) and `assets/fonts` at
  `0bb1f804edfad37594de5cab2de0d36a7c85f8ef`.
- `git submodule update --init --recursive framework/vk_canvas assets/fonts`.
- Vendor `nlohmann/json` 3.11.3 in `third_party/nlohmann/json.hpp`.
- `libs/camera_without_blood` may stay as an optional reference submodule, but
  v1 must not build or link it. Do not initialize it for a lean v1 build.
- Do **not** add `audio_engine`, `archive_engine`, `sqlite3`, `soxr`,
  `libjpeg-turbo`, ONNX Runtime or ncnn to v1.

#### P1A.2 Android Gradle project (`android/`)

- New Gradle project in this repo: `android/build.gradle`,
  `settings.gradle`, wrapper 9.5.0, `app/build.gradle`.
- `applicationId io.nerio.phonecam`, `namespace io.nava.phonecam`,
  `compileSdk 36`/`targetSdk 36`, `minSdk 26`, NDK `29.0.14206865`,
  `arm64-v8a` for v1.
- `android/app/src/main/AndroidManifest.xml`:
  `android.app.NativeActivity`, `android.app.lib_name = phonecam_android`,
  `CAMERA`, `INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`,
  `WAKE_LOCK`; no Java service, no storage permission, no `RECORD_AUDIO`.
- `android/src/main.cc` defines `android_main`, constructs
  `AndroidHost(state, nullptr, nullptr, /*requestAllFilesAccess=*/false)` and
  `PhoneCamApp`.
- Native library `libphonecam_android.so`; `-u ANativeActivity_onCreate`.
- Gradle `merge*Assets` depends on `buildCMake*`.

#### P1A.3 Native CMake target

- Add `${REPO_ROOT}/framework/vk_canvas/core` and
  `${REPO_ROOT}/framework/vk_canvas/app_shell` (with
  `APP_SHELL_NATIVE_APP_GLUE_DIR`).
- Compile shaders into `android/app/src/main/assets/shaders`; copy fonts into
  `android/app/src/main/assets/fonts`.
- Sources: `main.cc`, `phonecam_app.cc`, `android_camera.cc`,
  `android_encoder.cc`, `android_streamer.cc`, `android_platform.cc`,
  `android_native_app_glue.c`.
- Link `app_shell`, `app_shell_android`, `vk_canvas_core`, `android`, `log`,
  `vulkan`, `camera2ndk`, `mediandk`, `jnigraphics` if needed.
- No Java classes. Runtime camera permission is the one JNI exception.

#### P1A.4 Camera2 NDK preview

- `ACameraManager` enumerate cameras; open the requested facing.
- `AImageReader` with `AIMAGE_FORMAT_PRIVATE` +
  `AHARDWARE_BUFFER_USAGE_GPU_SAMPLED_IMAGE`.
- `ACameraDevice_createCaptureSession` with the preview reader.
- `AImageReader_acquireLatestImage` -> `AImage_getHardwareBuffer` ->
  `Renderer::update_camera_frame(hwb, release)`; release exactly once.
- Runtime permission via JNI `checkSelfPermission`/`requestPermissions` and a
  polled grant; no Java class.
- No encoder yet. No raw/still streams.

#### P1A.5 Native UI shell

- `PhoneCamApp : FrameInputView` on Android can use raw `AppView` callbacks;
  the vk_canvas pin has `ui/`, so the desktop-style `ui::Context` is available,
  but the camera UI can be direct `Canvas` for the preview overlay.
- Draw: preview, "PhoneCam", status ("Camera ready / no desktop"), IP/port,
  pairing code placeholder, Start/Stop server (stub).
- `--help` is desktop-only; Android starts directly.
- Keep the screen awake while previewing (`Host::setKeepAwake`).

#### P1A.6 Build and evidence

- `scripts/android/build.sh` targets `android/`.
- Record APK size, assets (`unzip -l`), logcat, and preview screenshot/video.
- Verify no `camera_without_blood`, ONNX, ncnn, matroska, FLAC or ISP symbols
  are linked (`readelf -d`/APK size sanity).

### Phase 1B — Desktop shell

#### P1B.1 Desktop CMake and assets

- Root `CMakeLists.txt`: C++17, `Vulkan`, `Threads`, `pkg-config` for FFmpeg
  (find only in Phase 1; link in Phase 3).
- Keep the existing `cmake/PhoneCamSlangc.cmake` and
  `cmake/PhoneCamFonts.cmake`.
- Compile the full shader list: `composite_vert/frag`, `msdf_vert/frag`,
  `glyph_area`, `glyph_resolve`, compute `tiling`/`coverage`, and
  `overlay_vert/frag`, `image_vert/frag`, `shape_vert/frag`.
- Set the `app_shell` names before `add_subdirectory`:
  `APP_SHELL_APP_NAME=phonecam`, `APP_SHELL_WIN_CLASS=PhoneCamMain`,
  `APP_SHELL_WINDOW_TITLE=PhoneCam`,
  `APP_SHELL_APP_ID=io.nerio.phonecam`,
  `APP_SHELL_STATE_HOME=.phonecam`.
- Add `core/` (portable) and `gui/` (desktop executable) targets.

#### P1B.2 Portable core skeleton

- `core/include/phonecam/log.hh` — file + stderr; Android has its own native
  logger in `android/`.
- `core/include/phonecam/settings.hh` — typed settings and JSON persistence.
- `core/include/phonecam/version.hh` — one version string.
- No sockets, no FFmpeg, no Vulkan in these headers.
- Add a Debug-only `settings_test` using plain `assert()`.

#### P1B.3 Desktop app shell

- `gui/src/desktop_main.cc` defines `app_shell_main`.
- `gui/src/desktop_app.hh/.cc` derives from `app_shell::FrameInputView`.
- `create()` builds the host, initializes the `Renderer`, loads fonts, computes
  `UiMetrics`; `run()` is the app's dirty-flag loop.
- Draw one real screen: header, empty preview area, "No phone connected",
  disabled Start, Settings placeholder. Use `ui::Context`, `ui::Theme`,
  `ui::TypeScale`.
- Add `--version`, `--help`, `--log-level`.

#### P1B.4 Build scripts and sanity checks

- `scripts/linux/build.sh --debug|--release` (Ninja, `slangc` resolution).
- `scripts/android/build.sh` wraps the `android/` Gradle build.
- `scripts/linux/run.sh` and `--help` smoke test.
- Record exact commands and evidence in `.opencode/status.md`.

### Acceptance criteria

- `android/app/build/outputs/apk/debug/app-arm64-v8a-debug.apk` builds without
  `camera_without_blood`, ONNX Runtime, ncnn, matroska, FLAC or ISP sources.
- The APK installs on a real arm64 phone and shows a live Camera2 preview plus
  the status screen.
- No Java UI, Java camera session or Java service; only the runtime-permission
  JNI.
- Desktop window opens on Wayland, draws text/shapes, responds to pointer
  input, and exits cleanly.
- `git -C libs/camera_without_blood status --short` is clean; v1 does not build
  it.
- `.opencode/status.md` records the build commands, the APK evidence and any
  Camera2 workaround.

### Risks

- Camera2 NDK runtime permission has no NDK API; JNI is mandatory for that one
  call. Do not turn it into a Java UI.
- A `NativeActivity` has no foreground service; v1 streams only while
  foreground and keeps the screen awake. Background streaming is a later Java
  service if it becomes required.
- Camera2 output combinations vary; start with preview-only, then add the
  encoder surface. Fall back on resolution/fps, not on a second Java path.
- The vk_canvas Android pin must include the HWB camera import; verify
  `Renderer::update_camera_frame` in the pinned tree.
- Do not add the camera recorder "for convenience"; it pulls ORT/AI/audio/ISP
  and defeats the no-bloat goal.
- `arm64-v8a` only for v1. An x86_64 emulator build is a later investigation;
  MediaCodec support varies.

## 5. Phase 2 — Protocol and discovery

**Goal:** the two apps can find each other, pair, exchange control messages
and survive a disconnect, with no camera or media yet.

### Tasks

#### P2.1 Portable network layer

- `core/src/net/socket.cc` — POSIX sockets; a `#ifdef _WIN32` branch is
  prepared but not exercised until Phase 6.
- `core/src/net/tcp_server.cc`, `tcp_client.cc`, `udp_socket.cc`.
- Non-blocking accept/read with `poll()` on POSIX; `select()`/`WSAPoll` on
  Windows later.
- A bounded `ByteQueue` with explicit "drop oldest" policy for media.

#### P2.2 Protocol codec

- Implement the framing and control messages in
  [`docs/PROTOCOL.md`](docs/PROTOCOL.md).
- `core/include/phonecam/protocol.hh` — frame header, message types, limits.
- `core/src/protocol.cc` — encode/decode, validation, no exceptions on
  malformed input.
- JSON control messages through `nlohmann/json`; unknown fields are ignored
  for forward compatibility.
- Tests: round-trip every message, reject oversized frames, fuzz random bytes
  for 60 seconds without crashing.

#### P2.3 Pairing and discovery

- Phone shows a six-digit code and its IP/port.
- Desktop discovers via UDP broadcast (`PHONECAM/1 DISCOVER` ->
  `PHONECAM/1 OFFER`), with manual IP entry as the fallback.
- Pairing: desktop sends the code in `hello`; phone compares it to the current
  code and responds `welcome` or `error`.
- Token is per-run, not stored in plain text on disk.
- No auto-start of media on pairing; the user presses Start.

#### P2.4 CLI harness

- `tools/phonecam_cli` (desktop-only, Debug and Release):
  - `--listen` acts as a fake phone, prints handshakes and control messages.
  - `--connect HOST` acts as a fake desktop.
  - `--echo` returns every control message.
  - `--send-test-frames N` sends synthetic framed packets (no real H.264).
- This tool is how the protocol is tested without a phone.

#### P2.5 Desktop UI: device list and pairing

- Discovery list with device name, IP, state and last seen.
- Manual "Add by IP" row (text input is desktop-only; no Android IME needed).
- Pairing dialog with six boxes or a single text field; errors inline.
- Status goes `Idle -> Discovering -> Connecting -> Paired`, with a real
  Cancel.
- The preview area stays empty with "Paired — no stream yet".

#### P2.6 Android UI: server status

- Show the device name, Wi-Fi IP, port and six-digit code.
- Show "Waiting for desktop" and a list of connected clients (v1: one).
- Allow "Regenerate code".
- Keep the screen awake while the server is running.

### Acceptance criteria

- Desktop finds the phone over Wi-Fi on the same subnet within 3 seconds.
- Manual IP works when broadcast is blocked.
- Wrong code is rejected with a readable error; correct code pairs.
- `phonecam_cli --listen` and the real desktop app interoperate; the wire
  capture matches `docs/PROTOCOL.md`.
- Kill the phone app: desktop shows "Disconnected" and retries without
  freezing. Restart: reconnects.
- `protocol_test` and the fuzzer pass on Linux.
- No media code exists yet; the phase is honest about that.

### Risks

- Android may filter global broadcast packets on some vendors. The manual IP
  path is not optional; keep it.
- JSON control messages must never be able to allocate unbounded memory.
  Enforce a 64 KiB message limit before parsing.
- Do not invent a second protocol for USB. USB is a transport, not a dialect.

---

## 6. Phase 3 — Media vertical slice

**Goal:** live video from the self-contained Android app to the desktop preview,
controlled from the desktop, over Wi-Fi. Use Camera2 NDK + MediaCodec NDK; no
Java UI and no `camera_without_blood`.

### Spike 3A — Desktop decode to a file

- Take a known H.264 Annex B file (generate with FFmpeg `testsrc2`, baseline,
  yuv420p).
- Feed it through `libavcodec`, write decoded frames as raw YUV420 to a file.
- Compare dimensions, frame count and a checksum against `ffmpeg -f rawvideo`.
- Measure decode time per 1080p frame on the reference machine.
- No network, no V4L2. This isolates the decoder.

### Spike 3B — Android AMediaCodec encode to a file

- Add a debug "dump encoded packets to `<clip>.h264`" sink to the Android
  streamer.
- Configure `AMediaCodec` H.264 surface input at 720p30, CBR ~3 Mbps, 1 s GOP;
  feed the camera surface; write Annex B to a file.
- Pull it and play it on desktop; log SPS/PPS, keyframe interval, average
  bitrate and the actual encoder config.
- Measure capture-to-sink latency and thermal behavior for 5 minutes.
- No network, no desktop app. This isolates the encoder.

### Tasks

#### P3.1 Camera2 NDK capture (two outputs)

- `ACameraManager_openCamera` with the selected camera id.
- `ACameraDevice_createCaptureSession` with:
  - `AMediaCodec_createInputSurface(codec)` (encoder);
  - `AImageReader` (preview).
- `ACameraCaptureSession_setRepeatingRequest` with `TEMPLATE_RECORD` while
  streaming, `TEMPLATE_PREVIEW` when idle.
- Preview path: `AImageReader_acquireLatestImage` ->
  `AImage_getHardwareBuffer` -> `Renderer::update_camera_frame`; release
  exactly once.
- Camera facing: enumerate `ACAMERA_LENS_FACING`; front/back/external.
- Orientation: set `Renderer::set_external_rotation` for preview; send the
  requested rotation in `stream.started` for the desktop transform.
- On app background: stop capture, close the session, release the camera;
  reacquire on foreground. v1 does not keep the camera in the background.
- Runtime permission: JNI `checkSelfPermission`/`requestPermissions` + poll;
  no Java UI.

#### P3.2 AMediaCodec H.264 encoder

- `AMediaCodec_createEncoderByType("video/avc")`.
- Format: requested width/height/fps, `AMEDIAFORMAT_KEY_COLOR_FORMAT =
  0x7F000789` (surface), `AMEDIAFORMAT_KEY_I_FRAME_INTERVAL = 1`,
  `AMEDIAFORMAT_KEY_BIT_RATE` (e.g. 6 Mbps at 1080p, 3 Mbps at 720p),
  `"bitrate-mode" = 2` CBR where supported; `"low-latency" = 1` where
  supported; main/baseline profile; SDR BT.709 limited.
- `AMediaCodec_createInputSurface` before `start`.
- Output loop on a dedicated thread:
  - `AMEDIACODEC_INFO_OUTPUT_FORMAT_CHANGED` -> read `csd-0`/`csd-1`; send a
    config packet;
  - `AMEDIACODEC_BUFFER_FLAG_CODEC_CONFIG` -> config, not video;
  - keyframe flag from `AMEDIACODEC_BUFFER_FLAG_KEY_FRAME`;
  - PTS from `info.presentationTimeUs`, rebased to the first frame.
- Detect Annex B vs AVCC; declare it in the config packet.
- Request a keyframe on control; if `AMediaCodec_setParameters` cannot, restart
  the encoder as a documented fallback.
- Validate requested resolution/fps against camera + encoder capabilities;
  report the actual values in `stream.started`.

#### P3.3 Native Android sender

- `android_streamer.{hh,cc}`: one TCP client, framed protocol, control
  dispatch.
- `stream.start/update/stop` -> camera/encoder configure/start/stop.
- Bounded send queue (3 access units); drop oldest non-key, never drop a
  keyframe; request a keyframe on overflow.
- Heartbeat 2 s; disconnect after 6 s.
- Never block the camera callback or encoder drain thread on the socket.

#### P3.4 Desktop receiver and decoder

- `core/src/media/h264_decoder.{hh,cc}`:
  - `libavcodec` H.264 decoder, `AVCodecParserContext` for Annex B access
    units.
  - Low-delay flags, one decode thread or slice threading (measure both).
  - Latest-frame handoff: a mutex-protected `AVFrame` slot; the writer thread
    overwrites an unconsumed frame rather than queueing.
  - Convert to YUV420P with `libswscale` only when the decoder output differs.
  - Apply crop, rotation and mirror in a `transform_yuv420()` helper with
    unit tests.
- `core/src/media/video_sink.hh` — the seam:
  - `LinuxV4l2Sink` (Phase 4);
  - `NullSink` for Phase 3 and tests.
- The desktop preview consumes the same transformed frame, so the preview and
  the virtual camera cannot disagree.

#### P3.5 Desktop preview texture

- First implementation: `Renderer::create_texture` + `destroy_texture` per
  frame, `mips=false`, preview at 640x360 or 480x270. The framework explicitly
  documents this as not for video-rate uploads, so measure it.
- If the probe shows > 5% of frame time or descriptor/memory churn:
  add a streaming texture path. Preferred shape:
  `Renderer::create_streaming_texture(w, h)` and
  `Renderer::update_texture(handle, rgba, w, h)` using a persistent staging
  ring and one cached command buffer. This is a framework change; carry it as
  a patch or upstream it to `Vk_Canvas_Lb_LAW` and pin the new commit.
  Do not fork `vk_canvas` in place.
- Preview must never block the decoder: the UI thread copies the latest RGBA
  buffer it was handed and skips a frame if it is still busy.

#### P3.6 Desktop UI: stream state

- Controls: camera facing, resolution, fps, bitrate, rotation, mirror,
  vertical flip, Start/Stop.
- Live stats: resolution, fps, bitrate, dropped frames, decode time, queue
  depth.
- Changing a setting while streaming sends `stream.update`; the phone
  reconfigures and replies with the actual values. A keyframe is requested.
- Errors carry a code and an actionable message; the details expander shows
  the last 200 log lines.

### Acceptance criteria

- 720p30 H.264 over Wi-Fi for 10 minutes with no crash, no leak and no
  unbounded queue growth.
- Glass-to-glass latency measured and reported: target p50 <= 250 ms over
  Wi-Fi on the reference machine.
- Changing camera, resolution and rotation while streaming works; the preview
  and the encoded frames agree on orientation.
- Phone background/foreground stops and restarts the camera cleanly; v1 does
  not pretend to stream in the background.
- The decoder survives a corrupted packet and recovers on the next keyframe.
- At least one hardware phone and one emulator are tested; the emulator may
  use a synthetic camera.

### Risks

- Three camera outputs are not used in v1: preview + encoder only. If the
  device rejects that combination, lower resolution/preview first.
- Some encoders ignore CBR/low-latency keys; probe capabilities and report the
  actual behavior.
- Runtime permission is JNI-only; if it fails, show a Settings link rather
  than silently retrying.
- Do not add `camera_without_blood` as a shortcut. It brings Java/HDR/RAW/AI
  and defeats the no-bloat goal.

## 7. Phase 4 — Linux virtual camera

**Goal:** the app replaces the prototype completely: OBS, Chrome, Zoom and
anything else that opens a V4L2 camera sees PhoneCam.

### Tasks

#### P4.1 V4L2 output

- `core/src/os/linux_v4l2_sink.{hh,cc}`:
  - Enumerate `/dev/video0..63`; find a `v4l2 loopback` device whose card label
    is `PhoneCam` or whose output caps match.
  - `VIDIOC_S_FMT` with `V4L2_PIX_FMT_YUV420` (YU12), width/height, `field=NONE`,
    `colorspace=REC709`, `ycbcr_enc=709`, `quantization=LIMITED_RANGE`.
  - `VIDIOC_REQBUFS` (4 buffers), `mmap`, `QBUF`, `STREAMON`.
  - Per frame: `poll()` + `DQBUF` with a timeout, copy planes, `QBUF`.
  - `STREAMOFF`, `munmap`, `close` on stop; idempotent.
  - Handle `EBUSY`, `ENODEV`, `EINVAL` with specific errors.
- Verify YU12 is advertised by the installed v4l2loopback (0.15.4 lists it);
  if a distro build lacks it, fall back to NV12 or YUYV with a conversion and
  log the fallback.
- Keep the output format in one place so preview and sink share the transform.

#### P4.2 Module setup flow

- Detect `v4l2loopback` installed (`modinfo`) and loaded
  (`/sys/module/v4l2loopback`).
- If missing, show the distro command (`pacman -S v4l2loopback-dkms`,
  `apt install v4l2loopback-dkms`, etc.) and a Copy button.
- If installed but not loaded, run a privileged helper:
  - Development: `pkexec modprobe v4l2loopback video_nr=10
    card_label=PhoneCam exclusive_caps=1`.
  - Package: install `/usr/lib/phonecam/phonecam-setup` and a polkit action;
    the GUI calls it through `pkexec`. Write
    `/etc/modprobe.d/phonecam.conf` and `/etc/modules-load.d/phonecam.conf`
    for persistence.
- Check the user is in the `video` group; if not, show the `usermod` command
  and the need to sign in again.
- Never store or request the password in the app; use polkit/pkexec.
- The setup action must be safe to run twice and must not unload a module in
  use by another app.

#### P4.3 End-to-end pipeline

- Connect `NullSink` -> `LinuxV4l2Sink` behind the seam.
- Start order: open V4L2 first, then request the stream; if the phone fails,
  close V4L2 and report.
- Stop order: stop the phone, stop the sink, release V4L2.
- On resolution change, stop and renegotiate V4L2 (loopback requires S_FMT
  while stopped).
- Repeat the last frame at the target cadence if the decoder stalls, so
  consumers do not time out. A repeated frame is marked in stats, not hidden.

#### P4.4 Packaging

- `packaging/arch/PKGBUILD`:
  - `depends`: `vulkan-icd-loader`, `wayland`, `libxkbcommon`, `ffmpeg`,
    `v4l2loopback-dkms` (or `v4l2loopback-utils`), `gcc-libs`.
  - `makedepends`: `cmake`, `ninja`, `vulkan-headers`, `wayland-protocols`,
    `shader-slang-bin` or `shader-slang`, `git`.
  - Install the desktop file, icon, polkit action and setup helper.
  - Build only the shipped binary; no tests or capture tools in Release.
- `packaging/arch/phonecam.desktop`:
  `Exec=phonecam-desktop`, `Icon=phonecam`,
  `Categories=AudioVideo;Video;`, `Keywords=webcam;camera;phone;virtual;`.
- A self-contained tarball path under `scripts/linux/build.sh --share`
  (optional for v1.0, but the structure is already in Matrix Player).
- `docs/PLATFORMS.md` gets the exact install and uninstall commands.

### Acceptance criteria

- `v4l2-ctl -d /dev/video10 --list-formats-out` shows YU12.
- OBS, Chrome (`chrome://settings/content/camera`) and a native V4L2 test app
  can open PhoneCam and see live 1080p30.
- Rotation/mirror/flip in the preview exactly match what the consumer sees.
- Unplug the phone: the consumer sees the last frame or a clean stop, and the
  app reports it; replug: stream restarts only after the user presses Start
  (no surprise camera activation).
- Setup works on a fresh machine without opening a terminal; failure messages
  name the missing package and the exact command.
- `pacman -R` removes the app, desktop file and polkit files; it does not
  remove `v4l2loopback` because another app may use it.

### Risks

- `v4l2loopback` format support varies by version/distro build. Probe at
  runtime and keep a documented fallback.
- Some consumers open the device with `exclusive_caps=1` expectations; match
  the prototype's module options.
- A module reload can fail if another application is using it. Never force.
- Packaging `v4l2loopback-dkms` pulls kernel headers; document the build
  prerequisite.

---

## 8. Phase 5 — USB transport

**Goal:** remove Wi-Fi from the latency path and make USB setup as close to
one click as the platform allows.

### Tasks

#### P5.1 ADB forward mode (recommended first)

- Detect `adb` on `PATH` (and common SDK locations).
- `adb devices -l` -> pick the single authorized device, or show a chooser.
- `adb forward tcp:27183 tcp:27183` -> connect the desktop client to
  `127.0.0.1:27183`. The phone listens on localhost in this mode.
- Remove the forward on stop (`adb forward --remove tcp:27183`), best effort.
- UI: "USB (ADB)" transport, with the exact error when USB debugging is off,
  the device is unauthorized, or multiple devices are attached.
- Do not require `adb` for Wi-Fi mode; do not bundle an adb server.

#### P5.2 AOA investigation (optional, time-boxed)

- Android Open Accessory: the phone is the accessory, the desktop is the USB
  host. Bulk endpoints carry the same framed TCP-like stream.
- Android side: `UsbManager`/`UsbAccessory` (Java or JNI), file descriptor
  from `UsbManager.openAccessory`.
- Desktop side: libusb, claim interface, read/write bulk.
- Windows needs a driver (WinUSB/libusbK) and an INF; that is a real
  distribution cost. Linux needs udev rules.
- Decision record: go/no-go, with measured latency and setup cost. If no-go,
  ADB remains the documented USB path and AOA is dropped from v1.0.

#### P5.3 Transport selection

- One `Transport` interface; Wi-Fi TCP and USB-ADB TCP are two
  implementations that produce the same byte stream.
- The protocol does not know which transport it is on.
- The UI shows the active transport and lets the user prefer USB when both are
  available.

### Acceptance criteria

- USB mode works with one authorized device after enabling USB debugging;
  the error paths name the exact fix.
- p50 latency over USB is lower than Wi-Fi on the same phone and is measured.
- Switching transport while idle is safe; switching while streaming stops and
  restarts the stream deliberately.
- The AOA decision is written in `docs/decisions/0002-transport.md` with
  evidence, not left vague.

### Risks

- `adb` is a developer tool and may not be installed for an end user. This is
  why Wi-Fi is the default and AOA is investigated, not assumed.
- Multiple devices and stale forwards are common; make the state visible.
- Windows driver installation for AOA can be more work than the feature is
  worth. Measure before committing.

---

## 9. Phase 6 — Windows desktop

**Goal:** the same desktop app on Windows 11, with a virtual camera that
OBS/Teams/Zoom can open.

### Tasks

#### P6.1 Build and host

- Use `app_shell_win32` and `vk_canvas`'s Win32 platform source, exactly as
  Matrix Player does (`framework/vk_canvas/platform/windows/win32_platform.cc`
  compiled directly into the app).
- CMake/MSVC and MSYS2 Clang paths; prefer MSVC for the shipped build.
- FFmpeg: use a prebuilt LGPL shared build (or build a static LGPL one) and
  bundle the DLLs; never depend on a system FFmpeg.
- Add Windows sockets to `core/net` (`WSAStartup`, `WSAPoll`, `closesocket`).
- `scripts/windows/build.ps1`.

#### P6.2 Virtual camera spike (decision gate)

Compare, on a real Windows 11 machine:

1. **Media Foundation virtual camera** (`MFCreateVirtualCamera`): user-mode,
   modern, but Windows 11 only; check whether the app needs packaging identity
   and which consumers see it.
2. **DirectShow source filter**: user-mode COM, works on Windows 10, but only
   apps using DirectShow see it; registration needs admin or per-user COM
   registration.
3. **OBS Virtual Camera**: requires OBS; not acceptable as the primary path,
   but a useful compatibility fallback.

Write `docs/decisions/0007-windows-virtual-camera.md` with the measured
result. Do not write a kernel driver unless both user-mode paths fail and the
project explicitly accepts the signing cost.

#### P6.3 Windows pipeline

- Reuse `core/media` and `shared/protocol` unchanged.
- Implement `WindowsVirtualCameraSink` behind the same `VideoSink` seam.
- Preview through the same preview path as Linux (streaming texture if it
  exists by then).
- Packaging: Inno Setup installer, per-user install where possible, bundled
  VC runtime, FFmpeg DLLs and licenses.

### Acceptance criteria

- Windows 11 app builds, launches and previews a phone stream.
- At least two of OBS, Teams, Zoom or the Windows Camera app see the virtual
  camera; the tested list is in the docs.
- No kernel driver is required for the chosen path, or the decision record
  says why one is.
- Installer/uninstaller leaves no camera device behind.
- The decoder and protocol tests run on Windows.

### Risks

- Virtual camera support is the hardest platform problem in this project.
  Time-box the spike; do not let it block Linux v1.0.
- Codec/DLL licensing and redistribution need an audit before shipping.
- Windows 10 may not be supportable with the modern API; state the supported
  version honestly.

---

## 10. Phase 7 — v1.0 polish

**Goal:** a release that a non-developer can install and use.

### Tasks

- **Android background streaming (deferred):** v1 is foreground-only. True
  screen-off/background streaming needs a Java `Service` with
  `foregroundServiceType="camera"`; add it only if required, and keep it out of
  the camera recorder app. Do not let this block v1.0.
- **Reconnect and resume:** exponential backoff, "resume last stream" only
  with explicit user consent.
- **Adaptive bitrate:** use queue depth and RTT to lower bitrate before
  dropping frames; log every change.
- **QR pairing:** desktop shows a QR code with IP/port/token; Android scans it
  (or vice versa). Requires a small QR library; add it to the license matrix.
- **Settings persistence and profiles:** last camera, resolution, fps,
  bitrate, orientation, transport, virtual-camera device.
- **i18n:** Spanish and English; all user-visible strings in one table.
- **Diagnostics panel:** versions, device, transport, codec, resolution, fps,
  bitrate, dropped frames, decode time, last error; Copy Log button.
- **Crash handling:** app_shell already provides desktop crash handling; add a
  last-run marker and a "previous run ended unexpectedly" note.
- **Security pass:** document the plain-TCP threat model; add TLS 1.3 with
  certificate pinning if the acceptance criteria require it. At minimum,
  bind to the LAN, never expose UPnP, and make the token per-run.
- **License audit:** every dependency, its license, whether it is static or
  dynamic, and what the shipped artifact contains.
- **Release artifacts:** Arch package, tarball, APK, Windows installer,
  checksums, release notes, upgrade/uninstall instructions.
- **Acceptance matrix:** [`docs/TESTING.md`](docs/TESTING.md) fully green on at
  least two phones and two desktop machines.

### Definition of Done for v1.0

1. A user can install the Android APK and the Linux package, pair over Wi-Fi,
   press Start, and select PhoneCam in OBS/Chrome without a terminal.
2. 1080p30 runs for 60 minutes with no leak, no crash and bounded queues.
3. USB mode works on a machine with `adb` installed, with actionable errors.
4. Rotation, mirror and flip behave identically in preview and consumer.
5. Every error message is actionable and every failure is logged.
6. The repo builds from a clean clone with documented prerequisites.
7. All tests in `docs/TESTING.md` pass; performance numbers are recorded with
   method and machine.
8. License audit and third-party notices are complete.
9. The prototype is still present and the docs explain the relationship.
10. `.opencode/status.md` says "v1.0 released" and lists the artifacts.

---

## 11. Phase 8 — Optional RAW/high-quality track (deferred)

**Goal:** only after v1 is stable. This is the `camera_without_blood` track,
not the webcam v1 path.

- Add resolution/quality controls to the recorder app itself (the user wants
  even the original camera app to expose resolution and quality).
- Add the `CameraConfig`/capability seam there so record and webcam modes share
  one configuration path.
- Keep the RAW/ISP/PQ pipeline as the highest-quality option; make it opt-in,
  not the default webcam path.
- Keep webcam/network code out of the `camera` APK; if shared code is needed,
  extract a small library rather than linking the recorder.
- Do not start this until v1 webcam + Linux virtual camera are green.

### Gate

The recorder app has resolution/quality controls and the RAW path remains
device-verified; the webcam app still builds independently with no camera
recorder dependency.

---

## 12. First sprint (what the next agent should do now)

Do not start with media. Start with the self-contained Android shell and the
desktop shell.

1. Read `docs/INDEX.tex`, `AGENTS.md`, `docs/TASKS.md`.
2. Keep `libs/camera_without_blood` unbuilt/optional. Do not initialize it for
   a lean v1 build, and do not add its dependencies.
3. Create `android/` in this repo: Gradle project, NativeActivity, native
   CMake target, vk_canvas/app_shell, Camera2 NDK preview.
4. Build/install the APK; show the live preview + status screen (P1A).
5. Build the desktop empty shell (P1B).
6. Record exact commands and evidence in `.opencode/status.md`.
7. Only then start Phase 2 (protocol).

If a framework change is needed, stop and write it down in
`docs/decisions/` first. Do not edit either framework checkout in place, and
do not make the webcam depend on the recorder.

---

## 13. Open decisions

| Decision | Current choice | Where it is recorded |
|---|---|---|
| v1 Android base | self-contained C++ NativeActivity, Camera2 NDK + MediaCodec NDK | `docs/decisions/0009-direct-camera-path.md` |
| `camera_without_blood` | optional post-v1 RAW/high-quality reference; not built in v1 | `docs/decisions/0008-android-base.md`, `docs/CAMERA_WITHOUT_BLOOD.md` |
| Framework reuse | both apps use Matrix Player's `vk_canvas`+`app_shell`; shared protocol | `docs/decisions/0001-framework-reuse.md` |
| Transport order | Wi-Fi TCP -> USB ADB -> AOA investigation | `docs/decisions/0002-transport.md` |
| Codec | Webcam H.264 via AMediaCodec NDK, no B-frames | `docs/decisions/0003-codec-and-decode.md` |
| Linux virtual camera | `v4l2loopback`, YUV420 (YU12) | `docs/decisions/0004-linux-virtual-camera.md` |
| Preview texture | per-frame create for MVP; streaming API if measured | `docs/decisions/0005-preview-and-threading.md` |
| Windows virtual camera | Media Foundation vs DirectShow spike | `docs/decisions/0007-windows-virtual-camera.md` (open) |
| Security | plain TCP + per-run token in v1; TLS later | `docs/decisions/0002-transport.md` |
| Desktop OS order | Linux/Wayland first, Windows second | `docs/decisions/0001-framework-reuse.md` |
| Java on Android | none for UI/camera; JNI only for runtime camera permission | `docs/decisions/0009-direct-camera-path.md` |
| Background streaming | deferred; needs a Java foreground service, not in v1 | `ROADMAP.md` §10 |
| Branding | PhoneCam, `io.nerio.phonecam` | this file, `README.md` |

Change a decision by editing its record with the reason and the evidence. Do
not silently diverge in code.
