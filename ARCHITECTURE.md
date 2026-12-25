# Architecture

Status: canonical, 2026-11-24. This is the map and the rules. Phases, tasks and
acceptance criteria live in [`ROADMAP.md`](ROADMAP.md). The wire format lives in
[`docs/PROTOCOL.md`](docs/PROTOCOL.md).

---

## 1. What this system is

Two programs, one protocol:

- **PhoneCam Android** is a self-contained C++ `NativeActivity`. It owns the
  Camera2 NDK capture session, encodes H.264 with MediaCodec NDK, and sends
  framed media plus control replies. It does not depend on
  `camera_without_blood`.
- **PhoneCam Desktop** is a camera client. It receives, decodes, previews, and
  publishes the frames as a system webcam.

They are separate programs but share the protocol, framing and diagnostic
types. The desktop `core/` is portable C++; the Android app is a native
`android/` module in this repo.

The split is deliberate:

- The protocol can be unit-tested on a desktop with no Vulkan, no camera and
  no virtual camera.
- Both apps are `AppView`s built on the same framework family
  (`vk_canvas` + `app_shell`). Neither owns a platform event loop.
- The media path is not mixed into the UI code. A decoder stall must not
  freeze the window, and a UI redraw must not drop a camera frame.
- The Android app has no Java UI and no Java camera service. The only JNI is
  runtime camera permission, which has no NDK equivalent.

`camera_without_blood` is a separate recorder and a post-v1 reference for
RAW/high-quality work; it is not part of this v1 diagram.

---

## 2. Component map

```text
                         ┌──────────────────────────────┐
                         │      shared/protocol         │
                         │  framing, control messages   │
                         └──────────────┬───────────────┘
                                        │
          ┌─────────────────────────────┴─────────────────────────────┐
          │                                                           │
┌─────────▼──────────────────────┐                 ┌──────────────────▼──────────┐
│ gui/  (desktop executable)     │                 │ android/ (self-contained APK)│
│                                │                 │                              │
│ PhoneCamApp : FrameInputView   │                 │ PhoneCamApp : AppView        │
│   ├─ DesktopHost (app_shell)   │                 │   ├─ AndroidHost (app_shell) │
│   ├─ Renderer (vk_canvas)      │                 │   ├─ Renderer (vk_canvas)    │
│   ├─ DesktopNet (client)       │                 │   ├─ AndroidCamera (Camera2 NDK)
│   ├─ H264Decoder (FFmpeg)      │                 │   ├─ AndroidEncoder (AMediaCodec)
│   ├─ transform_yuv420()        │                 │   ├─ AndroidStreamer (TCP)   │
│   └─ VideoSink                 │                 │   └─ permission JNI (only)   │
│        ├─ NullSink             │                 └──────────────────────────────┘
│        ├─ LinuxV4l2Sink        │
│        └─ WindowsVirtualCam    │
└────────────────────────────────┘
```

### Ownership

| Owner | Owns | Never owns |
|---|---|---|
| `PhoneCamApp` (Android) | host, renderer, UI state, preview | camera device, encoder, socket |
| `AndroidCamera` | `ACameraManager`, `ACameraDevice`, `ACameraCaptureSession`, `AImageReader` | renderer, socket |
| `AndroidEncoder` | `AMediaCodec`, input surface, drain thread | camera session (it is an output of it) |
| `AndroidStreamer` | accepted socket, send queue/thread, control dispatch | camera, encoder |
| `PhoneCamApp` (desktop) | host, renderer, UI state, preview texture | camera device, decoder, sockets |
| `DesktopNet` | socket, receive thread, control state machine | decoder, UI |
| `H264Decoder` | `AVCodecContext`, parser, decoder thread, latest-frame slot | sink, renderer |
| `VideoSink` | output device (`/dev/videoN` or Windows camera) | decode, protocol |
| `Renderer` (framework) | Vulkan device, swapchain, pipelines, atlas | application frames, network, camera |

Ownership is single-writer. A component that hands data across a thread
boundary hands over an owned buffer or a reference-counted handle, or posts a
small event. No two threads call `Renderer` methods except the two documented
exceptions:

- `Renderer::update_camera_frame()` may be called from the Android camera
  thread (the framework guards it).
- `FrameWaker::wake()` may be called from any thread.

Preview texture creation/update and `draw()` stay on the UI thread.

## 3. End-to-end data flow

### 3.1 Start

```text
Desktop                              Phone
  │                                    │
  │  UDP DISCOVER (or manual IP)       │
  │───────────────────────────────────►│
  │◄───────────────────────────────────│  OFFER {name, ip, port}
  │                                    │
  │  TCP connect                       │
  │───────────────────────────────────►│
  │  hello {proto, token, app}         │
  │───────────────────────────────────►│
  │◄───────────────────────────────────│  welcome {device, cameras, codecs}
  │                                    │
  │  stream.start {camera, w, h, fps,  │
  │                bitrate, rotation,  │
  │                mirror, flip}       │
  │───────────────────────────────────►│
  │                                    │  open Camera2 + MediaCodec
  │◄───────────────────────────────────│  stream.started {actual params}
  │                                    │
  │◄═══════════════════════════════════│  config (SPS/PPS)
  │◄═══════════════════════════════════│  video frames (Annex B)
  │                                    │
  │  decode -> transform -> preview    │
  │                    └──► V4L2 sink  │
```

### 3.2 Steady state

- The phone's camera callback delivers frames at the camera cadence.
- The encoder consumes the camera surface and produces H.264 access units.
- The sender writes one framed packet per access unit to the socket.
- The desktop's receive thread validates the frame header, copies the payload
  into the decoder input queue, and updates stats.
- The decoder thread produces `AVFrame`s. The latest decoded frame replaces
  the previous one in a one-slot handoff.
- The writer thread (or the decoder thread, if the sink is cheap and
  non-blocking) transforms the frame to the output orientation, writes it to
  the sink, and publishes a downscaled RGBA copy for the preview.
- The UI thread wakes on a posted event, uploads the preview texture if a new
  frame is available, and draws. It never waits for the network or the
  decoder.

### 3.3 Stop

- Desktop sends `stream.stop`; phone stops the encoder, closes the camera
  session, closes the device, and replies `stream.stopped`.
- Desktop stops the sink, clears the preview, and returns to Paired.
- Heartbeat timeout is a stop: both sides release the camera and the sink.
- Closing the desktop window sends `stream.stop` best-effort and closes the
  socket; the phone's heartbeat timeout finishes the job if the message is
  lost.

---

## 4. Threading model

### Desktop

| Thread | Responsibility | May block on |
|---|---|---|
| UI (main) | `app_shell` pump, `Renderer::draw`, texture upload, UI state | nothing long; never network/decoder |
| Net receive | `poll`/`read`, frame validation, enqueue to decoder | socket only |
| Decoder | `avcodec_send_packet`/`receive_frame`, transform, sink write, preview publish | decoder + sink write |
| Sink (optional) | V4L2 is fast enough to stay on the decoder thread; a separate writer is justified only if measured | `DQBUF`/`poll` timeout |
| Watchdog | heartbeat and reconnect timers | sleep/poll |

There is exactly **one** decoder thread and **one** receive thread. The UI
thread is never the receiver and never the decoder. The latest-frame handoff
is a mutex plus two buffers (decode buffer and preview buffer); the writer
overwrites an unconsumed frame, so a slow UI never backpressures the camera.

The sink write must not hold the preview mutex. Order:

1. Transform into the sink's buffer.
2. Write to the sink.
3. Downscale/copy into the preview slot and signal the UI.

### Android

| Thread | Responsibility | May block on |
|---|---|---|
| UI (main / `android_main`) | `app_shell` pump, `Renderer::draw`, UI state | nothing long |
| Camera callback (NDK looper) | `AImageReader` acquire, HWB -> renderer, release | renderer HWB queue only |
| Encoder drain | `AMediaCodec_dequeueOutputBuffer`, copy payload, enqueue to sender | codec output only |
| Native sender | socket write, control replies, heartbeat | socket only |
| Network accept | accept clients, handshake | socket only |

The camera callback must not perform network I/O or JSON parsing. It hands the
`AHardwareBuffer` to the renderer and releases the `AImage` exactly once, via
the callback. The encoder drain thread owns the encoded copy; the native sender
owns the socket write.

v1 streams in the **foreground only**. On `onAppBackgrounded`:

1. Send `stream.stopping` if a client is connected (best effort).
2. Stop the encoder drain, stop the capture session, close the camera.
3. Close the preview `AImageReader`.
4. Stop the TCP listener or keep it for reconnect; do not pretend the camera
   is still available.

On `onAppForegrounded`: re-read the camera permission, re-acquire the camera,
and let the user start again. Background/screen-off streaming needs a Java
foreground service and is deferred; v1 keeps the screen awake while the app is
visible.

On `onSurfaceLost`: destroy only the renderer/UI state. On
`onSurfaceRecreated`: rebuild the renderer and re-point the preview sink. The
camera session can survive a surface loss, but v1 may stop it if the device
does not tolerate the change; report which happened.

---

## 5. Android capture and encode

### Camera2 NDK

- `ACameraManager_openCamera` with a device id from the camera list.
- `ACameraDevice_createCaptureSession` with two outputs:
  - `AMediaCodec_createInputSurface(codec)` (the encoder);
  - `AImageReader` (the preview).
- `ACameraCaptureSession_setRepeatingRequest` with `TEMPLATE_RECORD` while
  streaming, `TEMPLATE_PREVIEW` when idle.
- Runtime permission is the one Java/JNI exception:
  `Activity.checkSelfPermission` / `requestPermissions`, then poll the grant.
  No Java class, no Java UI.

### Preview

- `AImageReader_newWithUsage(width, height, AIMAGE_FORMAT_PRIVATE,
  AHARDWARE_BUFFER_USAGE_GPU_SAMPLED_IMAGE, maxImages, &reader)`.
- On image available, `AImageReader_acquireLatestImage`, get the
  `AHardwareBuffer`, call
  `renderer->update_camera_frame(hwb, [image]{ AImage_delete(image); })`.
  The framework acquires the buffer and calls the release callback.
- Preview resolution may be lower than the encoded resolution (for example
  640x360 for a 1080p stream). The renderer scales it.
- Set `renderer->set_external_rotation()` from sensor orientation and display
  rotation. This affects preview only; the encoded stream is rotated on the
  desktop from `stream.started`.

### Encoder (MediaCodec NDK)

- `AMediaCodec_createEncoderByType("video/avc")`.
- Format:
  - width/height/fps from the requested profile, validated against camera and
    encoder capabilities;
  - `AMEDIAFORMAT_KEY_COLOR_FORMAT = 0x7F000789` (surface);
  - `AMEDIAFORMAT_KEY_BIT_RATE` (6 Mbps at 1080p, 3 Mbps at 720p);
  - `AMEDIAFORMAT_KEY_I_FRAME_INTERVAL = 1`;
  - `"bitrate-mode" = 2` CBR where supported;
  - `"low-latency" = 1` where supported; failure is non-fatal;
  - main/baseline profile, SDR BT.709 limited.
- `AMediaCodec_createInputSurface` before `start`.
- Drain loop:
  - `AMEDIACODEC_INFO_OUTPUT_FORMAT_CHANGED`: read `csd-0`/`csd-1`, send a
    config packet;
  - `AMEDIACODEC_BUFFER_FLAG_CODEC_CONFIG`: config, not video;
  - keyframe flag from `AMEDIACODEC_BUFFER_FLAG_KEY_FRAME`;
  - PTS from `info.presentationTimeUs`, rebased to the first frame.
- Detect Annex B vs AVCC; declare it in the config packet.
- Request a keyframe on control. If `AMediaCodec_setParameters` cannot, restart
  the encoder as a documented fallback.
- Report the actual width/height/fps/bitrate/profile in `stream.started`.

### Camera parameters that matter

- Facing: front/back/external from `ACAMERA_LENS_FACING`; changing it recreates
  the session (a visible gap is acceptable).
- Sensor orientation: report it in `welcome` so the desktop can choose a
  default rotation.
- Supported sizes/fps: query `ACAMERA_SCALER_AVAILABLE_STREAM_CONFIGURATIONS`
  and `AMediaCodecInfo`/`AMediaFormat` capabilities; only advertise what the
  encoder can do.
- Resolution: choose the closest advertised size; do not invent.
- Torch/zoom/focus are not in v1. Leave the camera in its default mode.

---

## 6. Desktop decode and publish

### Decoder

- `avcodec_find_decoder(AV_CODEC_ID_H264)`.
- `AVCodecContext` with:
  - `flags |= AV_CODEC_FLAG_LOW_DELAY`
  - `thread_count = 1` initially; measure slice threading as an alternative.
    Frame threading adds a frame of latency and is not appropriate for a
    webcam.
  - `err_recognition` left at defaults; a corrupt packet must not abort the
    stream.
- `AVCodecParserContext` for H.264 Annex B. MediaCodec may emit one access
  unit per output buffer; the parser makes no assumption.
- On `config` packet: store SPS/PPS. If the decoder needs them in-band,
  prepend them to the next keyframe. FFmpeg's H.264 decoder accepts an Annex B
  packet with SPS/PPS/IDR.
- On decode error: log, request a keyframe (`stream.request_keyframe`), and
  continue. Do not tear down the socket for one bad frame.

### Transform

Canonical frame: **YUV420P, tightly packed, BT.709 limited range**, dimensions
as reported by `stream.started`, with crop applied.

`transform_yuv420()` supports:

- rotation 0/90/180/270 (clockwise, as seen by the viewer)
- horizontal mirror
- vertical flip

The combination is normalized to one of the eight dihedral operations. Apply
it in the YUV domain to avoid a round trip through RGB. For 90/270, allocate a
destination frame with swapped dimensions; reuse a frame pool keyed by
(source size, op).

Tests: a synthetic 4x2 (or 8x4) luma plane with distinct values, transformed
and compared to an independently written reference. This is pure CPU code and
must run on every build.

### Virtual camera sink (Linux)

- `V4L2_PIX_FMT_YUV420` (YU12), dimensions after rotation.
- Set `bytesperline = width`, `sizeimage = width*height*3/2`.
- Request 4 MMAP buffers, queue them, stream on.
- Per frame: dequeue a buffer with `poll()` and a bounded timeout, copy Y, U
  and V planes, queue it back. Never sleep in the loop; if no buffer is
  available, log a drop and move on.
- On resolution/orientation change: stop the stream, `S_FMT`, reallocate
  buffers, stream on. This is a deliberate visible glitch; the desktop should
  not pretend it is seamless.
- On stop: `STREAMOFF`, unmap, close. Idempotent.

### Preview

- Decode gives YUV420P. Convert only the preview copy to RGBA with
  `libswscale` at a small size (480x270 or 640x360). This is cheap and keeps
  the full-resolution frame out of the GPU upload path.
- MVP: `Renderer::create_texture` + `destroy_texture` per preview frame. The
  framework documents `create_texture` as not for video-rate uploads, so this
  is a measured compromise, not an oversight. If the measurement is bad,
  implement the streaming texture path described in
  [`docs/decisions/0005-preview-and-threading.md`](docs/decisions/0005-preview-and-threading.md).
- The preview and the V4L2 sink must use the same transformed frame. If they
  disagree, the user cannot trust the preview.

---

## 7. Protocol and state

The full wire format is in [`docs/PROTOCOL.md`](docs/PROTOCOL.md). The
architectural rules:

- **One protocol over two transports.** Wi-Fi TCP and USB-ADB TCP carry the
  same bytes. Transport code does not know about media.
- **Control is JSON, media is binary.** Control is low-rate and must be
  inspectable; media must not pay JSON overhead per frame.
- **Every message is length-prefixed and bounded.** A 64 KiB control limit and
  an 8 MiB media limit before allocation.
- **Version in the handshake, not in every packet.** The frame header carries a
  version byte for diagnostics; the handshake decides compatibility.
- **Unknown JSON fields are ignored.** Unknown message types are an error for
  the current connection, not a crash.
- **The phone is the server.** It displays its IP and code; the desktop
  connects. This works for Wi-Fi and for `adb forward`.
- **One client in v1.** The protocol has room for a client id; the server
  rejects a second client with `error busy` rather than silently sharing the
  camera.

State machine (desktop):

```text
Idle -> Discovering -> Connecting -> Pairing -> Paired -> Starting -> Streaming
  ^         |              |            |          |          |          |
  └─────────┴──────────────┴────────────┴──────────┴──────────┴──────────┘
                              error / disconnect
```

The phone has the mirror states around `Waiting` and `Streaming`. Both sides
must show the state, not a generic spinner.

---

## 8. Framework usage

### What `app_shell` gives us

- `Host` / `AppView`: the window and event loop are the platform's, the app
  owns `create()`/`run()`.
- Desktop bootstraps: `main()` on Wayland, `WinMain()` on Windows, DPI, crash
  handling, log redirection.
- Android: `AndroidHost`, the surface/asset seams, lifecycle callbacks,
  `safeInsets()`, `postAppEvent()`, `startTimer()`, `setKeepAwake()`.
- `FrameInputView`: callbacks -> `FrameInput` for immediate-mode UI. Both v1
  apps can use it; the Android app may also use raw `AppView` callbacks for a
  direct-Canvas preview overlay.
- `app_paths`: read-only assets are exe-relative; writable state goes to
  `stateDir()`.
- `ui_metrics` / `type_scale`: one scale factor and type roles.

### What `vk_canvas` gives us

- Both targets use Matrix Player's `6292ece` pin: `Renderer`, `Canvas`,
  `ui::Context`, `ui::StateStore`, widgets, MSDF text, Linux/Win32/Android
  backends.
- Android HWB import: `update_camera_frame()` and the YCbCr conversion path.

### What it does not give us

- A video decoder. Use FFmpeg on desktop.
- A camera capture API. Use **Camera2 NDK** in `android/`.
- A virtual camera. Use V4L2 on Linux; Windows is a spike.
- A streaming texture API on desktop. Measure per-frame `create_texture`
  first; add the framework API only if the numbers justify it.
- A network stack. Use POSIX/WinSock directly; no dependency for TCP/UDP.

### Boundaries

| Layer | May depend on | Must never depend on |
|---|---|---|
| `core/base` | C++ stdlib | Vulkan, platform SDKs, app UI |
| `core/net` | base, POSIX/WinSock | UI, Vulkan, camera |
| `core/media` | base, FFmpeg types in a private header | UI, sockets |
| `shared/protocol` | C++ stdlib | UI, OS, Vulkan |
| `gui/` | core, vk_canvas, app_shell | Android SDK |
| `android/` | shared protocol, vk_canvas, app_shell, Android NDK | desktop headers, `camera_without_blood` |

The desktop `core/` must compile with only a C++17 compiler (except the
platform files under `core/src/os/`, which are selected by CMake). The shared
protocol must compile on both sides.

---

## 9. Memory, backpressure and latency

### Budgets (v1 targets)

| Metric | Target | Measured on |
|---|---|---|
| Glass-to-glass, USB/ADB | p50 <= 150 ms | reference phone + desktop |
| Glass-to-glass, Wi-Fi | p50 <= 250 ms | same subnet, 5 GHz |
| Desktop decode, 1080p30 | <= 8 ms/frame on one core | i7-11800H, software decode |
| Desktop UI | no per-frame heap allocation in steady state (Phase 3's per-frame preview upload is a measured exception until the streaming texture API lands) | allocation counter |
| Android encoder | hardware path; no software fallback in v1 | device |
| Desktop RSS | <= 300 MB with a 1080p stream | `/proc/<pid>/status` |
| Android RSS | <= 200 MB | `dumpsys meminfo` |
| Recovery | reconnect within 5 s after a transient drop | manual test |

### Backpressure rules

- **Phone -> desktop:** a bounded send queue (3 access units). If full, drop
  the oldest non-key unit. A keyframe is never dropped; if the queue is full
  of keyframes, drop the oldest frame and request a keyframe again.
- **Decoder:** a bounded input queue (8 packets). If full, drop non-key
  packets and request a keyframe. The decoder does not block the receiver.
- **Preview:** one slot. The writer overwrites an unconsumed preview frame.
  The UI never blocks the media thread.
- **Sink:** V4L2 backpressure is a dropped frame with a counter, not a sleep.
- **Control:** a separate small queue; control messages are never dropped
  behind video.

### Latency sources, in order

1. Camera exposure and sensor readout (device-dependent; not controllable in
   v1).
2. MediaCodec pipeline (device-dependent; low-latency mode helps).
3. Network queueing (keep the send queue short; Wi-Fi jitter dominates).
4. Decoder frame threading (avoid; use one thread or slice threading).
5. Sink buffering (`v4l2loopback` `max_buffers=2` by default; do not add a
   long queue).
6. UI preview (irrelevant to the consumer's latency; the V4L2 path is what
   matters).

Measure with a phone clock displayed in the preview and a desktop capture of
the same clock through the virtual camera. Report p50/p95, not a single best
case.

---

## 10. Error handling and lifecycle

### Error policy

- Network and media functions return a status (`bool` + `std::string` or a
  small enum) and never throw across a thread boundary.
- A thread entry catches `std::exception` and reports it through
  `Host::postAppEvent`; an uncaught exception in a worker is a bug and must be
  visible.
- A single bad media packet is logged and skipped. A protocol violation closes
  the connection. A device loss tears down the media pipeline and returns to
  Paired.
- UI errors are actionable: a short message, a "Details" expander with the log
  tail, and a Copy button.

### Desktop lifecycle

```text
create()
  make_host()
  host->init(this)          // window, surface
  Renderer(...)             // Vulkan
  load fonts, init MSDF
  load settings
  net.start()               // listener/discovery
run()
  beginFrame()
  host->pump(haveWork)
  if (dirty) draw()
shutdown()
  net.stop()
  sink.stop()
  decoder.stop()
  renderer cleanup (automatic)
```

`pump()` is where a surface can disappear. Re-test `renderer_` after the pump,
never before. This is the Android `onSurfaceLost` rule; it costs nothing on
desktop and prevents a class of crash.

### Android lifecycle

- `onHostReady`/first foreground: one-time init (settings, server, permission
  prompt). The camera preview opens when the app is foreground.
- `onAppForegrounded`: re-read permissions, re-acquire the camera, repaint.
- `onAppBackgrounded`: **stop capture and streaming**; close the camera and
  preview reader. v1 has no Java foreground service, so it does not pretend to
  stream in the background. If background streaming becomes required, add a
  Java `Service` as a separate, documented change.
- `onSurfaceLost` / `onSurfaceRecreated`: renderer surface only; re-point the
  preview sink after the renderer is rebuilt. The camera may be stopped if the
  device does not tolerate the transition; report which happened.
- `onHostFocusLost`: UI state only; if the camera grant is lost, stop and
  report.

---

## 11. Security and privacy

v1 is a LAN tool, not a cloud service.

- Bind the server to the LAN interface (or localhost for ADB). Never bind to a
  public interface deliberately.
- The six-digit code is per-run and is required in `hello`. It prevents a
  random device on the LAN from opening the camera, not a network attacker
  who can observe traffic.
- State the plain-TCP threat model in the UI and docs. Do not claim
  "encrypted".
- TLS 1.3 with certificate pinning is the documented upgrade path. It needs a
  certificate story (self-signed, pinned via pairing) and a library decision;
  do it in Phase 7 or a dedicated security phase.
- No telemetry, no analytics, no remote logging.
- The camera preview may be open while the app is foreground (the camera app's
  behavior); **streaming** starts only after an explicit user action and a
  visible "Streaming" indicator. The phone UI always shows when a client is
  receiving frames.
- On Android, the camera permission is requested at the moment it is needed,
  not at install.
- The desktop app never records frames to disk unless a debug flag is set.

---

## 12. Build topology

### Desktop

```text
CMakeLists.txt
  add_subdirectory(framework/vk_canvas/core ...)
  add_subdirectory(framework/vk_canvas/app_shell ...)
  add_subdirectory(framework/vk_canvas/platform/linux ...)   # Wayland
  # Windows: compile win32_platform.cc into the app, like Matrix Player
  compile shaders with PhoneCamSlangc + VceShaders
  add_subdirectory(core)
  add_subdirectory(gui)
```

`app_shell` names are set **before** `add_subdirectory`:
`APP_SHELL_APP_NAME`, `APP_SHELL_WIN_CLASS`, `APP_SHELL_WINDOW_TITLE`,
`APP_SHELL_APP_ID`, `APP_SHELL_STATE_HOME`.

Assets are read from `<exe dir>/assets/shaders/` and `<exe dir>/fonts/`.
Writable state is `stateDir()` (`$HOME/.phonecam` when
`APP_SHELL_STATE_HOME=.phonecam`).

### Android (self-contained `android/`)

```text
android/src/main/cpp/CMakeLists.txt
  add_subdirectory(${REPO_ROOT}/framework/vk_canvas/core)
  add_subdirectory(${REPO_ROOT}/framework/vk_canvas/app_shell
                   APP_SHELL_NATIVE_APP_GLUE_DIR=...)
  compile shaders into android/app/src/main/assets/shaders
  copy fonts into android/app/src/main/assets/fonts
  add_library(phonecam_android SHARED
      main.cc
      phonecam_app.cc
      android_camera.cc
      android_encoder.cc
      android_streamer.cc
      ${VK_CANVAS_ANDROID}/android_platform.cc
      ${NATIVE_APP_GLUE}/android_native_app_glue.c
      ${PHONECAM_PROTOCOL_DIR}/protocol.cc)
  target_link_libraries(phonecam_android
      app_shell app_shell_android vk_canvas_core
      android log vulkan camera2ndk mediandk)
  target_link_options(... -u ANativeActivity_onCreate)
```

Do **not** add `camera_without_blood`, `ncnn`, `onnxruntime`, `FLAC`,
`libebml`, `libmatroska`, `soxr`, `kiss_fft`, `usb1`, `aaudio`, or the
recorder's `isp/`/`audio/`/`muxer/` sources.

Gradle must make `merge*Assets` depend on `buildCMake*`; otherwise shaders and
fonts are missing from the first APK.

### Framework pins (one stack)

| Consumer | `vk_canvas` / `app_shell` | UI style |
|---|---|---|
| Desktop | Matrix Player `6292ece...` (app_shell folded in) | `ui::Context` + widgets |
| Android v1 | same pin, Android backend | `ui::Context` or direct `Canvas` |

`camera_without_blood` has its own older pins, but it is not built in v1. If
the post-v1 RAW track is revived, treat that as a separate build with its own
pins; do not mix them into the webcam app.

### Shared protocol

The protocol source lives in `shared/protocol/` at the parent repo (or a small
submodule). Pass its directory to the Android CMake as
`PHONECAM_PROTOCOL_DIR`. The desktop `core/` compiles the same source. Do not
copy-paste the framing code.

### Dependency policy

- Prefer the standard library and the platform SDK.
- Every added dependency needs a license entry, a version pin and a reason in
  `docs/REUSE.md`.
- No dependency for something a few hundred lines can do correctly (sockets,
  framing, YUV rotate).
- FFmpeg is the one large dependency; it is justified by decoding, and its
  license/build mode is recorded.

---

## 13. Why not X

| Alternative | Why not |
|---|---|
| Build v1 on `camera_without_blood` | Heavy recorder, Java camera session, ONNX/audio/ISP/muxer, and its encoder is not a webcam profile. Deferred to post-v1. |
| Write a Java camera app | Violates the native-first requirement and adds a second UI/media path. |
| Keep scrcpy | It owns the media path, requires adb, and is not a library we can shape. |
| GTK/Qt UI | Duplicates the toolkit Matrix Player already maintains; no Android story. |
| GStreamer | Heavy, plugin-dependent, hard to ship consistently on Android; FFmpeg is smaller for one codec. |
| WebRTC | Great for NAT traversal, overkill for a LAN/USB webcam; adds a large stack and a signalling model. |
| RTP/RTSP | Standard interop is not a requirement; a custom framed stream is simpler and testable on both ends. |
| MJPEG | Larger bandwidth and worse quality per bit at 1080p; H.264 is hardware-encoded on every modern phone. |
| HEVC for v1 webcam | Encoder/decoder support and licensing are less uniform; H.264 is the compatibility baseline. RAW/HEVC is post-v1. |
| A kernel-mode Windows camera | Driver signing and maintenance cost; user-mode first. |
| sqlite/archive_engine | A settings file does not need a database. |
| audio_engine in webcam | This is a camera, not a music player. Audio is post-1.0. |

---

## 14. Open architectural questions

1. **Protocol sharing**: `shared/protocol/` in the parent vs a small
   `phonecam_protocol` submodule. Choose before Phase 2; do not duplicate.
2. **Windows virtual camera**: Media Foundation vs DirectShow. Spike in Phase 6;
   do not design around one before measuring.
3. **USB without adb**: AOA is the candidate; the Windows driver cost is the
   deciding factor. Time-box it.
4. **TLS**: when the plain-TCP threat model stops being acceptable, choose
   between OpenSSL, mbedTLS and a pinned self-signed certificate. Do not
   hand-roll crypto.
5. **Streaming texture API**: whether to upstream `update_texture` to
   `Vk_Canvas_Lb_LAW` or carry a patch. Prefer upstream.
6. **Android background streaming**: deferred. It needs a Java foreground
   service; add only if v1 foreground streaming is insufficient. Do not bring
   the recorder app in for it.
7. **RAW/high-quality track**: `camera_without_blood` is the reference, but the
   recorder's encoder/ISP is not a webcam profile. Start it only after v1, and
   keep it a separate build.
8. **Multi-client**: not in v1. The protocol has a client id; the server must
   reject a second client explicitly.
9. **Audio**: not in webcam v1. The recorder's USB/FLAC/DeepFilterNet path is
   separate; do not bolt it onto the video path without a design.

---

## 15. What "done" looks like for the architecture

- A new engineer can point at any feature and name its file, its owner, its
  thread and its test.
- The desktop `core/` compiles and tests without Vulkan, Android or a camera.
- The shared protocol compiles on both targets with no platform headers.
- The UI never blocks on the network, the decoder or the sink.
- The protocol is documented and has a CLI harness that exercises it without
  a phone.
- Android platform code is confined to `android/`; desktop platform code is
  confined to `core/src/os/` and `gui/src/os/`. The shared app logic has no
  `#ifdef __ANDROID__` except where a platform capability genuinely differs,
  and that difference is named in a comment.
- The Android app has no Java UI or Java camera service; the permission JNI is
  the only Java boundary and is isolated.
- `camera_without_blood` is not required to build or run v1.
- Every decision with a real alternative is recorded in `docs/decisions/`.
