# Tasks

Status: granular checklist for the implementation. `ROADMAP.md` owns the phase
gates; this file owns the work items. Check items only when the acceptance
criterion is evidenced (command output, test, screenshot, device log), not
because the file exists.

Legend: `[ ]` pending, `[~]` in progress, `[x]` done, `[!]` blocked.

---

## Phase 0 — Documentation, handoff and Android base analysis

- [x] P0.1 Write `README.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `AGENTS.md`.
- [x] P0.2 Write `docs/PROTOCOL.md` (framing, control, state machine).
- [x] P0.3 Write `docs/PLATFORMS.md`, `docs/TESTING.md`, `docs/REUSE.md`,
      `docs/UI.md`, `docs/BOOTSTRAP.md`, `docs/TASKS.md`.
- [x] P0.4 Write `docs/decisions/` (accepted and open decisions).
- [x] P0.5 Write `.opencode/{status,context,todo}.md`.
- [x] P0.6 Add `LICENSE` (AGPL-3.0) and `.gitignore`.
- [x] P0.7 Add `cmake/PhoneCamSlangc.cmake` + `cmake/PhoneCamFonts.cmake`.
- [x] P0.8 Add build/bootstrap helper scripts.
- [x] P0.9 Analyze `libs/camera_without_blood`; record the post-v1
      RAW/high-quality reference and the v1 direct-path decision.
- [x] P0.10 Keep `libs/camera_without_blood` as an optional submodule at
      `bd1b85b...`; v1 does not initialize/build it.

**Gate:** a new engineer can name the next file, command and acceptance test
without asking a question.

---

## Phase 1A — Self-contained Android shell

### P1A.1 Framework initialization
- [ ] Add `framework/vk_canvas` at `6292ece...` and `assets/fonts` at `0bb1f80...`.
- [ ] Initialize only `framework/vk_canvas` and `assets/fonts` for v1.
- [ ] Vendor `nlohmann/json` 3.11.3; record sha256.
- [ ] Keep `libs/camera_without_blood` optional/uninitialized; do not build it.
- [ ] Confirm no audio/archive/sqlite/soxr/libjpeg/ONNX/ncnn in v1.

### P1A.2 Android Gradle project
- [ ] `android/` project: AGP 9.2.0, Gradle 9.5.0 wrapper, compile/target 36,
      min 26, NDK 29, arm64-v8a.
- [ ] Manifest: `android.app.NativeActivity`, lib `phonecam_android`,
      CAMERA/INTERNET/network state/wake lock; no Java service, no storage, no
      RECORD_AUDIO.
- [ ] `main.cc` defines `android_main`; `AndroidHost(state,nullptr,nullptr,false)`.
- [ ] `-u ANativeActivity_onCreate`; `merge*Assets` depends on `buildCMake*`.

### P1A.3 Native CMake
- [ ] Add `vk_canvas/core` + `app_shell` with `APP_SHELL_NATIVE_APP_GLUE_DIR`.
- [ ] Compile shaders + copy fonts.
- [ ] Sources: main, phonecam_app, android_camera, android_encoder,
      android_streamer, android_platform, native glue, shared protocol.
- [ ] Link `app_shell app_shell_android vk_canvas_core android log vulkan
      camera2ndk mediandk`.
- [ ] No camera_without_blood/ONNX/ncnn/matroska/FLAC/ISP/audio.

### P1A.4 Camera2 NDK preview + permission
- [ ] `ACameraManager` enumerate/open; `AImageReader` private + GPU sampled.
- [ ] Capture session with preview reader.
- [ ] HWB -> `Renderer::update_camera_frame`; release exactly once.
- [ ] Runtime permission JNI + poll; no Java class.
- [ ] Foreground-only lifecycle; keep screen awake.

### P1A.5 Native UI shell
- [ ] Preview + "PhoneCam" + status + IP/port + pairing placeholder +
      Start/Stop server stub.
- [ ] `Host::setKeepAwake` while previewing.
- [ ] Surface lost/recreated handling.

### P1A.6 Build and evidence
- [ ] `scripts/android/build.sh` targets `android/`.
- [ ] APK builds/installs; preview visible; assets present.
- [ ] `readelf`/APK sanity: no camera recorder/ONNX/ncnn/matroska/FLAC.
- [ ] Record commands, APK size, logcat, screenshot.

**Gate 1A:** self-contained APK shows live Camera2 preview; no recorder
dependency.

## Phase 1B — Desktop shell

### P1B.1 Desktop CMake and assets

- [ ] Root `CMakeLists.txt` with C++17, Vulkan, Threads, FFmpeg find.
- [ ] `cmake/PhoneCamSlangc.cmake` resolves `slangc`.
- [ ] `cmake/PhoneCamFonts.cmake` copies the allowlist to `<exe>/fonts`.
- [ ] Compile all shaders (graphics, MSDF, compute).
- [ ] `copy_shader_assets` ALL target copies `<build>/assets` next to the exe
      and depends on all shader targets.
- [ ] Set all `APP_SHELL_*` names before `add_subdirectory(app_shell)`.

### P1B.2 Portable core skeleton

- [ ] `core/CMakeLists.txt` with `phonecam_core`.
- [ ] `log`, `settings` (atomic save), `version`.
- [ ] `settings_test` (plain assert, Debug-only).

### P1B.3 Desktop app shell

- [ ] `gui/src/desktop_main.cc` defines `app_shell_main`.
- [ ] `gui/src/phonecam_app.hh/.cc` derives from `FrameInputView`.
- [ ] `create()`: host, renderer, fonts, MSDF, `UiMetrics`.
- [ ] `run()`: `beginFrame()` -> `pump()` -> draw when dirty; re-test renderer
      after the pump.
- [ ] Empty screen: header, preview placeholder, status, disabled Start.
- [ ] `--version`, `--help`, `--log-level`.
- [ ] Surface lost/recreated/shutdown paths.

### P1B.4 Scripts and evidence

- [ ] `scripts/linux/build.sh` (`--debug`/`--release`, Ninja).
- [ ] `scripts/linux/run.sh`.
- [ ] Update `.opencode/status.md` with exact commands and evidence.
- [ ] Update this task list and `ROADMAP.md` current position.

**Gate 1B:** desktop window opens on Wayland; no dirty framework submodule.

---

## Phase 2 — Protocol and discovery

### P2.1 Shared protocol

- [ ] Create `shared/protocol/` (or a small submodule) with framing, control
      messages, limits and no platform headers.
- [ ] Use it from both desktop `core/` and Android `webcam/`.
- [ ] `protocol_test` round-trips every message and rejects malformed input.
- [ ] Fuzz for 60 seconds without a crash.

### P2.2 Portable network layer

- [ ] `core/src/net/socket.cc` (POSIX; Windows branch prepared).
- [ ] `tcp_server`, `tcp_client`, `udp_socket`.
- [ ] Non-blocking poll loop; bounded read/write queues.
- [ ] `ByteQueue` with explicit drop policy and tests.

### P2.3 Pairing and discovery

- [ ] Six-digit per-run code; regenerate action.
- [ ] UDP discover/offer with 512-byte cap.
- [ ] Manual `host:port` fallback.
- [ ] Rate limit: five failures per 60 s -> `auth.locked`.
- [ ] `discovery_test`.

### P2.4 CLI harness

- [ ] `tools/phonecam_cli --listen` (fake phone).
- [ ] `--connect HOST` (fake desktop).
- [ ] `--echo`, `--send-test-frames N`, `--video FILE`.
- [ ] `--verbose` frame log; `--log-frames` protocol log.

### P2.5 Desktop UI

- [ ] Device list from discovery; last seen; busy state.
- [ ] Manual IP row.
- [ ] Pairing dialog with inline errors and lockout.
- [ ] State machine visible in the status bar.
- [ ] Paired empty preview.
- [ ] UI state unit tests.

### P2.6 Android UI

- [ ] Show device name, Wi-Fi IP, port, code, regenerate.
- [ ] Waiting state and connected client (one).
- [ ] Keep awake while the server runs (existing service).
- [ ] No media yet; the UI says so honestly.

**Gate 2:** desktop discovers and pairs with the phone; CLI and app
interoperate; no media required yet.

---

## Phase 3 — Media vertical slice

### P3.0 Spikes
- [ ] P3.0a Desktop: decode a known H.264 file to raw YUV; compare with
      `ffmpeg -f rawvideo`; measure 1080p decode time.
- [ ] P3.0b Android: AMediaCodec H.264 720p30 dump to `<clip>.h264`; play on
      desktop; log CSD/GOP/bitrate.

### P3.1 Camera2 NDK two outputs
- [ ] Open selected camera; create capture session with encoder input surface
      + preview `AImageReader`.
- [ ] `TEMPLATE_RECORD` while streaming; preview request otherwise.
- [ ] Front/back/external enumeration; recreate session on facing change.
- [ ] Preview HWB -> renderer; release once.
- [ ] Background stops capture and closes the camera; foreground reacquires.

### P3.2 AMediaCodec H.264 encoder
- [ ] `video/avc`, surface input, requested w/h/fps/bitrate.
- [ ] CBR where supported, 1 s GOP, low-latency keys where supported,
      main/baseline, SDR BT.709.
- [ ] CSD -> config packet; keyframe flag; PTS rebase.
- [ ] Bounded output queue; request keyframe; actual values reported.
- [ ] Validate camera/encoder capabilities; closest supported fallback.

### P3.3 Native Android sender
- [ ] One TCP client; framed protocol; control dispatch.
- [ ] `stream.start/update/stop` -> camera/encoder.
- [ ] Bounded queue (3), drop oldest non-key, never key; request keyframe.
- [ ] Heartbeat 2 s / 6 s timeout; no blocking camera/encoder.

### P3.4 Desktop receiver and decoder
- [ ] `h264_decoder`: FFmpeg, parser, low delay.
- [ ] Latest-frame handoff; bounded input queue; keyframe request.
- [ ] `transform_yuv420()` all 8 dihedral ops; tests.
- [ ] `VideoSink` seam with `NullSink`.
- [ ] Decode error -> request keyframe, do not kill connection.

### P3.5 Desktop preview
- [ ] 480x270/640x360 preview, create/destroy texture, `mips=false`.
- [ ] Measure frame time/allocation; add `update_texture` if needed.
- [ ] Decoder never blocks UI; UI never blocks decoder.

### P3.6 Desktop UI stream state
- [ ] Facing/resolution/fps/bitrate/rotation/mirror/flip.
- [ ] Live stats and actual values.
- [ ] Orientation consistent preview/sink.
- [ ] Errors, details, Copy, Retry.
- [ ] Stop on close; release camera.

**Gate 3:** 720p30 live preview 10 min over Wi-Fi, p50 <= 250 ms, orientation
match, decoder recovers from a corrupt packet.

## Phase 4 — Linux virtual camera

### P4.1 V4L2 sink

- [ ] Enumerate `/dev/video*`; find loopback by card label/caps.
- [ ] `S_FMT` YU12, BT.709 limited; fallback NV12/YUYV.
- [ ] `REQBUFS` 4, mmap, QBUF, STREAMON.
- [ ] Poll/DQBUF/copy/QBUF; drop with a counter on timeout.
- [ ] Resolution change: STOP, S_FMT, reallocate, STREAMON.
- [ ] Idempotent stop; `EBUSY`/`ENODEV` specific errors.
- [ ] `v4l2_sink_test` (skip if no loopback).

### P4.2 Setup flow

- [ ] Detect module installed/loaded/device/writable.
- [ ] Distro-specific install commands with Copy.
- [ ] `pkexec` helper for modprobe and modprobe.d/modules-load.d.
- [ ] Polkit action for the packaged app.
- [ ] Never request/store a password in the app.
- [ ] Safe to run twice; never unload a module in use.

### P4.3 End-to-end

- [ ] `NullSink` -> `LinuxV4l2Sink` behind the seam.
- [ ] Start: sink first, then stream; stop reversed.
- [ ] Repeat last frame on decoder stall; count it.
- [ ] Reconnect/reconfigure documented.

### P4.4 Packaging

- [ ] Arch PKGBUILD with correct depends/makedepends.
- [ ] Desktop file, icon, polkit action, setup helper.
- [ ] Self-contained tarball (optional but planned).
- [ ] Install/uninstall instructions in `docs/PLATFORMS.md`.
- [ ] License/notice files installed.

**Gate 4:** OBS/Chrome/Zoom see PhoneCam at 1080p30; setup works without a
terminal; uninstall is clean.

---

## Phase 5 — USB transport

### P5.1 ADB forward

- [ ] Detect adb on PATH and common SDK locations.
- [ ] `adb devices -l`; one authorized device or chooser.
- [ ] `adb forward tcp:27183 tcp:27183`; connect to 127.0.0.1.
- [ ] Remove the forward on stop (best effort).
- [ ] Actionable errors for no device/unauthorized/multiple.
- [ ] Transport selection UI; Wi-Fi default.

### P5.2 AOA investigation

- [ ] Time-boxed prototype: Android accessory + libusb desktop.
- [ ] Measure latency/setup cost on Linux; document Windows driver cost.
- [ ] Go/no-go in `docs/decisions/0002-transport.md`.

### P5.3 Transport abstraction

- [ ] One `Transport` interface; TCP for Wi-Fi/USB.
- [ ] Protocol unchanged.
- [ ] Switching transport idle is safe; streaming is deliberate stop/start.
- [ ] Latency comparison recorded.

**Gate 5:** USB works with one authorized device; every failure names the fix;
AOA decision recorded.

---

## Phase 6 — Windows desktop

### P6.1 Build and host

- [ ] `scripts/windows/build.ps1`; MSVC + Ninja.
- [ ] `app_shell_win32` + `win32_platform.cc`.
- [ ] Windows sockets in `core/net`.
- [ ] FFmpeg LGPL DLLs bundled; license notices.
- [ ] Decoder/protocol tests run on Windows.

### P6.2 Virtual camera spike

- [ ] Media Foundation virtual camera prototype.
- [ ] DirectShow source filter prototype (time-boxed).
- [ ] Test OBS, Windows Camera, Teams/Zoom, Chrome.
- [ ] Write `docs/decisions/0007-windows-virtual-camera.md` with evidence.

### P6.3 Pipeline and packaging

- [ ] `WindowsVirtualCameraSink` behind `VideoSink`.
- [ ] Preview + stats + controls equal to Linux.
- [ ] Inno Setup installer; per-user where possible.
- [ ] Uninstall removes the camera device and filter.
- [ ] Clean-VM install test.

**Gate 6:** Windows 11 app streams and at least two consumers see the camera;
no kernel driver unless the decision record says why.

---

## Phase 7 — v1.0 polish

- [ ] Deferred background streaming (Java foreground service) only if required;
      v1 is foreground-only and has no Java service.
- [ ] Reconnect/resume with explicit consent.
- [ ] Adaptive bitrate from queue depth/RTT; log every change.
- [ ] QR pairing (library + license entry).
- [ ] Settings persistence and profiles.
- [ ] i18n table (English/Spanish).
- [ ] Diagnostics panel and Copy Log.
- [ ] Crash/last-run marker.
- [ ] Security pass: threat model, TLS decision, rate limits.
- [ ] License audit and third-party notices (webcam slim + full recorder).
- [ ] Release artifacts, checksums, release notes.
- [ ] Full acceptance matrix in `docs/TESTING.md`.

**Gate 7:** Definition of Done in `ROADMAP.md` §10.

---

## Phase 8 — Optional RAW/high-quality track (deferred)

- [ ] Add resolution/quality controls to `camera_without_blood` itself.
- [ ] Add a `CameraConfig`/capability seam there (record + webcam modes).
- [ ] Keep RAW/ISP/PQ as opt-in highest quality, not the webcam v1 default.
- [ ] Keep webcam/network code out of the camera APK; keep recorder/ONNX/audio
      out of the webcam APK.
- [ ] Start only after v1 webcam + Linux virtual camera are green.

**Gate 8:** recorder has resolution/quality controls; RAW remains
device-verified; v1 webcam still builds independently.

---

## First-session order (strict)

1. P1A.1 framework init; keep camera_without_blood optional/unbuilt.
2. P1A.2 Android Gradle project + manifest in `android/`.
3. P1A.3 native CMake with vk_canvas/app_shell + native glue.
4. P1A.4 Camera2 NDK preview + permission JNI.
5. P1A.5 UI shell; build/install; show preview.
6. P1B desktop shell.
7. Stop and report. Do not begin Phase 2 until both shells are green.
