# Context — PhoneCam

Facts that took work to learn. Keep this file short; the canonical design is
`ARCHITECTURE.md`.

## Paths

- Project: `/home/nerio/code/minervarr/camera-phone-desktop`
- Donor desktop project: `/home/nerio/code/minervarr/matrix_player`
- Donor framework: `/home/nerio/code/minervarr/matrix_player/framework/vk_canvas`
- Android v1: `android/` in this repo (self-contained C++ NativeActivity)
- Android framework: Matrix Player `vk_canvas` (includes `app_shell`)
- Optional post-v1 reference: `libs/camera_without_blood` (submodule, `bd1b85b...`)
- Camera recorder docs (post-v1 only):
  - `libs/camera_without_blood/CLAUDE.md` (authoritative over GUIDE.md)
  - `libs/camera_without_blood/camera/README.md`
  - `libs/camera_without_blood/camera/src/main/java/io/nava/camera/HdrCameraSession.java`
  - `libs/camera_without_blood/camera/src/main/cpp/jni/jni_camera.{hh,cc}`
- Donor docs used:
  - `framework/vk_canvas/docs/ARCHITECTURE.md`
  - `framework/vk_canvas/docs/MODULES.md`
  - `framework/vk_canvas/app_shell/CLAUDE.md`
  - `framework/vk_canvas/app_shell/host.hh`
  - `framework/vk_canvas/app_shell/app_view.hh`
  - `framework/vk_canvas/app_shell/frame_input_view.hh`
  - `framework/vk_canvas/core/gpu/renderer.hh`
  - `framework/vk_canvas/core/gpu/renderer_camera.cc`
  - `docs/android-platform-reuse.md` (Matrix Player)
- Prototype: `prototype/phone-cam` (Bash), `prototype/phone-cam-gui` (Python
  GTK4), `prototype/io.nerio.PhoneCam.desktop`.
- The prototype's behavior is the requirements baseline: front/back/external,
  rotation, mirror, vertical flip, resolution, fps, virtual-camera setup,
  friendly errors, details log.

## Reference environment (2026-11-24)

| Item | Value |
|---|---|
| OS | Arch Linux, kernel 7.3.4 |
| Session | Wayland (`XDG_SESSION_TYPE=wayland`, `WAYLAND_DISPLAY=wayland-1`) |
| CPU | Intel i7-11800H |
| GPU | Intel UHD (Tiger Lake), Vulkan 1.4.354 |
| Vulkan loader | 1.4.363; validation layer installed |
| CMake | 4.5.0 |
| Compiler | GCC 16 |
| FFmpeg | 9.0.2; libavcodec 63.1.102, libavformat 63.1.102, libavutil 61.1.102, libswscale 10.1.102 |
| v4l2loopback | 0.15.4, loaded, `/dev/video10`, card `scrcpy`, `exclusive_caps=Y` |
| slangc | `/usr/bin/slangc` |
| Android SDK | `$HOME/Android/Sdk`, platforms 36/37, build-tools 36/37 |
| NDK | `29.0.14206865` and `30.0.16248370` |
| adb | 37.0.0; no devices attached at the time |
| Java | OpenJDK 17 |

`v4l2loopback` output formats include `YU12`, `NV12`, `YUYV`, `RGB24`,
`MJPG`, `H264`, `HEVC`.

## Pins

| Repo | Pin |
|---|---|
| `Vk_Canvas_Lb_LAW` (desktop) | `6292ecef6263207e87a5cdabb8f3f52e41c69e7c` |
| `fonts` | `0bb1f804edfad37594de5cab2de0d36a7c85f8ef` |
| `camera_without_blood` | `bd1b85b957512685a85780f8464219d65e93ad63` |
| `Vk_Canvas_Lb_LAW` (camera) | `234295950ddca870602bb160f4c4963e382448ed` |
| `app_shell` (camera) | `ec4d8fa5cd0b2e70f07c2c5c538f8be08a254cfb` |
| `vulkan_font_engine` (desktop nested) | `a792af80697fb2274c5529dd3bc7221709f0ac53` |
| `vulkan_font_engine` (camera nested) | `4dbaf84afc2eaf6e0475bc43321d709b8ac8f0a3` |
| `nlohmann/json` | `v3.11.3` (MIT, single header) |

## Android camera app facts (2026-11-24)

- It is a **recorder**, not a streamer: no network/streaming code.
- `:camera` is an AAR library; `:demo` is the installable app; `:engine-audio`
  is audio Java.
- Live Camera2 + MediaCodec are **Java** (`HdrCameraSession`); the UI is native
  Vulkan via direct `Canvas` (this `Vk_Canvas` pin has no `ui/` toolkit).
- Preview HWB path: Java `ImageReader(PRIVATE)` -> `nativeOnPreviewBuffer` ->
  `Renderer::update_camera_frame`.
- Encoded packets already reach native via `nativeOnVideoFormat` /
  `nativeOnVideoPacket` (`jni::RecordSink`); this is the webcam tap.
- `RecordingService` is a foreground service + partial wake lock; reuse it.
- Full `:camera:assembleDebug` fails on missing
  `libs/thirdparty/onnxruntime/lib/arm64-v8a/libonnxruntime.so`; ORT build is
  30–99 min. Use a slim `:webcam` target without audio/ISP/muxer/ONNX/ncnn.
- `camera/build.gradle`: compileSdk 37, minSdk 26, NDK 29, arm64-v8a only.
- No committed Gradle wrapper; `.gitignore` excludes `gradlew`/`gradle/`.
- `demo/build.gradle` has a hardcoded keystore password; `bruno.jks` is absent.
- `camera/src/main/cpp/compile_commands.json` is committed with Windows paths.
- Camera framework pins are older than Matrix Player's; do not mix them.

## Framework API facts

- `app_shell` names must be set before `add_subdirectory`:
  `APP_SHELL_APP_NAME`, `APP_SHELL_WIN_CLASS`, `APP_SHELL_WINDOW_TITLE`,
  `APP_SHELL_APP_ID`, `APP_SHELL_STATE_HOME`.
- Desktop: `app_shell` owns `main()`/`WinMain()` and calls the app's
  `app_shell_main(argc, argv)`. The app owns `create()`/`run()`.
- `FrameInputView` converts `Host` callbacks into `FrameInput`; use it for
  `ui::Context` widgets. Call `beginFrame()` before `pump()`.
- Re-test the renderer after `pump()` (surface loss).
- `Host::assetReader()` is `<exe>/assets/` (shaders).
- `Host::dataReader()` opens the app's shipped files by exact path. On desktop,
  copy fonts to `<exe>/fonts/` and prefix with `host_->exeDir()`. On Android,
  `exeDir()` is `""` and the name is an APK asset.
- `APP_SHELL_STATE_HOME=.phonecam` makes `stateDir()` = `$HOME/.phonecam`.
- `ui_metrics.hh` no longer needs `ui_min_text_size.gen.h`;
  `computeUiMetrics(shortSide, minReadablePx)` takes the font floor as an
  argument. Do not copy Matrix Player's old generated-header step.
- `Renderer::update_camera_frame(AHardwareBuffer*, release_cb)` exists on
  Android and handles YCbCr/rotation. `update_external_frame(void*)` is a
  no-op on desktop (it releases the handle).
- `Renderer::create_texture` is documented as not for video-rate uploads. The
  MVP uses it for a small preview and measures; see ADR 0005.
- `vk_canvas` has no root `CMakeLists.txt`. Consumers add `core/`, exactly one
  platform backend, and `app_shell/`.
- Shader lists:
  - shared: `composite_vert/frag`, `msdf_vert/frag`, `glyph_area`,
    `glyph_resolve`; compute `tiling`, `coverage`.
  - vk_canvas: `overlay_vert/frag`, `image_vert/frag`, `shape_vert/frag`.
- Android traps: AGP merges assets before CMake; `CMAKE_SOURCE_DIR` is the
  Gradle project dir; `-u ANativeActivity_onCreate`; libc++ `optional::value_or({})`;
  `slangc` hardcoded fallback; LTO off under NDK; `merge*Assets` dependency.
- Android runtime permission: recent NDKs have no native permission API; use
  JNI `Activity.checkSelfPermission`/`requestPermissions` and poll. This is the
  only Java boundary in v1; implement it inline in `android/`.

## Product decisions (short)

- v1 Android is self-contained: `android/`, Camera2 NDK + MediaCodec NDK,
  native `NativeActivity`, Matrix Player `vk_canvas` + `app_shell`.
- Java only for runtime camera permission JNI; no Java UI/camera session/service.
- `camera_without_blood` is optional post-v1 (RAW/high-quality), not built.
- Wi-Fi TCP first; USB via `adb forward` second; AOA later.
- Webcam H.264 via AMediaCodec NDK; FFmpeg decode; no B-frames.
- Linux `v4l2loopback` YU12; Windows virtual camera is an open spike.
- One protocol, two transports; phone is the server; desktop is the client.
- Plain TCP + per-run six-digit code; TLS later; state the threat model.
- v1 foreground-only; background streaming needs a Java service and is deferred.
- No audio/muxer/ISP/ONNX/ncnn in v1.

## Commands that will matter

```bash
# Submodules (v1 only; camera recorder is optional/post-v1)
git submodule update --init --recursive framework/vk_canvas assets/fonts

# Desktop
./scripts/linux/build.sh --debug
./build/linux_debug/gui/phonecam-desktop --version

# Android v1 (self-contained; no ONNX/camera recorder)
cd android
sh gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-arm64-v8a-debug.apk
adb logcat -s PhoneCam:V AndroidHost:V

# v4l2loopback
sudo modprobe v4l2loopback video_nr=10 card_label=PhoneCam exclusive_caps=1
v4l2-ctl -d /dev/video10 --list-formats-out

# USB transport
adb forward tcp:27183 tcp:27183
```

## Open questions

- Windows virtual camera: Media Foundation vs DirectShow (Phase 6).
- AOA go/no-go (Phase 5).
- TLS timing (Phase 7 or a dedicated security phase).
- Streaming texture API: upstream vs patch (measure in Phase 3).
- Android background streaming: deferred Java foreground service.
- Optional post-v1 RAW/high-quality track via `camera_without_blood`.
