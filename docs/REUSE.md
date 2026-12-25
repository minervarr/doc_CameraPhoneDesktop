# What to reuse — Matrix Player (v1) and `camera_without_blood` (post-v1)

Status: canonical, 2026-11-24. Read this before copying anything from
`/home/nerio/code/minervarr/matrix_player` or
`libs/camera_without_blood`.

The rule is simple: **reuse mechanisms, not architecture.** Matrix Player is a
music player; camera_without_blood is a high-quality recorder. PhoneCam is a
webcam. v1 uses Matrix Player's framework and Android's Camera2/MediaCodec NDK.
The recorder is a **post-v1 reference**, not a v1 dependency.

---

## 1. Reuse matrix — Matrix Player

| Piece | Reuse? | Why / how |
|---|---|---|
| `framework/vk_canvas` (`Vk_Canvas_Lb_LAW`) | **Yes, as a submodule** | Renderer, Canvas, text, widgets, `ui::Context`, Linux/Wayland and Win32 backends, Android HWB camera import. Pin the commit Matrix Player uses. |
| `framework/vk_canvas/app_shell` | **Yes** | `Host`/`AppView`, desktop bootstraps, Android host, `FrameInputView`, paths, timers, events, `ui_metrics`, `ui_orientation`. |
| `framework/vk_canvas/first_party/vulkan_font_engine` | **Yes (nested)** | Comes with `vk_canvas`; do not pin separately. |
| `assets/fonts` | **Yes, as a submodule** | Source of the faces. Copy only the allowlist, never the whole ~127 MB tree. |
| `cmake/MatrixSlangc.cmake` | **Yes, copy/rename** | Portable `slangc` resolution; avoids the hardcoded Windows path in `VceShaders.cmake`. |
| `cmake/MatrixFonts.cmake` | **Adapt** | Same allowlist idea, smaller list. |
| Matrix Player's Android build fixes | **Yes** | Asset-merge ordering, `-u ANativeActivity_onCreate`, NDK flags, no `CMAKE_SOURCE_DIR` assumptions. |
| `android/CMakeLists.txt` structure (Matrix Player) | **Use as a map, not a copy** | Shows asset/shader/font wiring and the `-u` flag; do not copy its audio/JPEG/MediaStore pieces. |
| `gui/src/player_view.cc` | **No** | 13k+ lines of music UI. Read it for the `AppView`/`Renderer` integration pattern only. |
| `gui/src/app.rc`, `app.ico` | **No** | Music-player branding. Create a PhoneCam icon in Phase 4/6. |
| `gui/src/panels`, `grid_layout`, `album_*`, `bar_a`, `terminus_glyph` | **No** | Music-specific. |
| `core/` (Matrix Player) | **No** | Library scan, DB, EQ, decoder. The new `core/` is protocol/media. |
| `framework/audio_engine` | **No** | No audio in v1. Do not add it "because it is there". |
| `framework/archive_engine` | **No** | No library scan/MediaStore. A settings file is enough. |
| `third_party/sqlite3` | **No** | No database. |
| `third_party/soxr` | **No** | No resampling. |
| `third_party/libjpeg-turbo` | **No (v1)** | No album art. Add only if a real image/QR feature needs it, and then justify it. |
| `tools/`, `theme_pack`, capture tools | **Only if needed** | The headless capture pattern is useful for UI screenshots; do not port the music tools. |
| `packaging/arch/PKGBUILD` | **Adapt** | Same shape, much simpler dependencies. |
| `scripts/linux/build.sh` | **Adapt** | Drop audio, soxr, JPEG and microarch variants for v1. |
| `.opencode` handoff convention | **Yes** | Same status/context/todo discipline. |

---

## 1b. Reuse matrix — `camera_without_blood` (post-v1 only)

**Do not use any of this in the v1 webcam APK.** It is here for the later
RAW/highest-quality track and for adding resolution/quality controls to the
recorder itself.

| Piece | Reuse? | Why / how |
|---|---|---|
| `camera/src/main/java/io/nava/camera/HdrCameraSession.java` | **Post-v1 only** | Camera2 session, preview HWB, MediaCodec encoder/drain, permissions. A webcam profile needs an additive config seam. |
| `camera/src/main/java/io/nava/camera/RecordingService.java` | **Post-v1 only** | Foreground service + wake lock. v1 is foreground-only and has no Java service. |
| `camera/src/main/cpp/jni/jni_camera.{hh,cc}` | **Post-v1 only** | JNI bridge; preview/record sinks. Not in v1. |
| `camera/src/main/cpp/logger.cc` | **Post-v1 only** | Logcat + file logging; v1 can use the framework's logger. |
| `camera/src/main/cpp/camera/still_writer.cc` | **Post-v1 only** | JNI still symbol; irrelevant to v1. |
| `camera/src/main/cpp/app.cc` lifecycle pattern | **Read for reference** | `AppView` surface vs recorder teardown, preview HWB, orientation. |
| `camera/src/main/cpp/ui/ui.cc` | **Pattern only** | Direct Canvas UI; v1 has its own UI. |
| `libs/firstparty/Vk_Canvas_Lb_LAW` | **Post-v1 only** | Older pin; v1 uses Matrix Player's canvas. |
| `libs/firstparty/app_shell` | **Post-v1 only** | Separate older pin; v1 uses the folded `app_shell`. |
| `libs/thirdparty/onnxruntime`, `ncnn`, `flac`, `libebml`, `libmatroska`, `soxr`, `kiss_fft`, `usb1` | **No** | Recording/audio/AI only. Never in v1. |
| `camera/src/main/cpp/isp/` | **No** | RAW16 → Vulkan compute → PQ recording; post-v1 at most. |
| `camera/src/main/cpp/audio/` | **No** | USB/AAudio/FLAC/DeepFilterNet. |
| `camera/src/main/cpp/muxer/` | **No** | MKV writing. |
| `camera/src/main/cpp/camera/dng_*`, `hdr_merge`, `mtb_align` | **No** | RAW stills. |
| `camera/src/main/cpp/recorder/` | **No** | Recording state machine + muxer/audio/finalize. |
| `demo/build.gradle` signing config | **No** | Contains a hardcoded keystore password; the keystore is absent. |
| `camera/src/main/cpp/compile_commands.json` | **No** | Stale Windows absolute paths; remove/ignore. |

The post-v1 analysis is in
[`docs/CAMERA_WITHOUT_BLOOD.md`](CAMERA_WITHOUT_BLOOD.md).

---

## 2. Framework integration facts worth not rediscovering

### 2.1 `app_shell` names

Set these **before** `add_subdirectory(framework/vk_canvas/app_shell ...)`:

```cmake
set(APP_SHELL_APP_NAME     "phonecam"          CACHE STRING "" FORCE)
set(APP_SHELL_WIN_CLASS    "PhoneCamMain"      CACHE STRING "" FORCE)
set(APP_SHELL_WINDOW_TITLE "PhoneCam"          CACHE STRING "" FORCE)
set(APP_SHELL_APP_ID       "io.nerio.phonecam" CACHE STRING "" FORCE)
set(APP_SHELL_STATE_HOME   ".phonecam"         CACHE STRING "" FORCE)
```

- `APP_SHELL_APP_NAME` names the log file and the Android logcat tag.
- `APP_SHELL_WINDOW_TITLE` is what the user sees and the Wayland app_id base.
- `APP_SHELL_STATE_HOME` is a **directory name**, not a path. Empty means
  "write beside the executable"; a name means `$HOME/<name>`.
- Read-only shipped data stays beside the executable. Writable state goes
  through `app_paths::stateDir()`.

### 2.2 The two desktop entry points

`app_shell` owns `main()`/`WinMain()` and calls the app's
`app_shell_main(int argc, char** argv)`. The app defines it. Do not write your
own `main()` on Linux or `WinMain()` on Windows; you would lose DPI awareness,
the crash handler and log redirection.

### 2.3 The app owns the loop

`create()` and `run()` are the app's. `app_shell` provides the platform
bootstrap and `pump()`, not a frame loop. A song player idles at zero frames; a
camera preview runs while streaming. The app's dirty flag is the policy.

Pattern:

```cpp
while (running_) {
    beginFrame();                 // FrameInputView: clear edges BEFORE pump
    host_->pump(haveWork);
    if (host_->quitRequested()) break;
    if (renderer_ && dirty_) { drawFrame(); dirty_ = false; }
}
```

Re-test `renderer_` **after** `pump()`: that is where a surface can disappear
on Android. The desktop never loses a surface, but the rule is free and
prevents a class of crash.

### 2.4 `FrameInputView` vs raw callbacks

Use `FrameInputView` for this app. It gives every `widgets.hh` and
`ui::Context` widget for free. Matrix Player does not use it because it
hit-tests on callbacks directly; that is a legitimate choice for a retained
UI, not a requirement.

### 2.5 Assets and fonts

- `Host::assetReader()` is rooted at `<exe>/assets/` for `vk_canvas` shaders.
- `Host::dataReader()` is how the app opens its own shipped files. On desktop,
  copy fonts to `<exe>/fonts/` and call
  `host_->dataReader().read((exeDir + "fonts/...").c_str(), bytes)`.
- On Android, `exeDir()` is `""` and the same name is an APK asset. Copy fonts
  into the webcam module's `webcam/src/main/assets/fonts/` and use
  `host_->dataReader()`.
- The font source submodule is ~127 MB; the allowlist copy is what ships.
- The icon face is **not** in the shared fonts submodule. Matrix Player has
  its own `assets/icons/matrix-icons.otf`. Do not ship it; draw simple icons
  with `Canvas` shapes until PhoneCam has its own.

### 2.6 Shaders

`vk_canvas` has no root build. The consumer compiles:

- From `first_party/vulkan_font_engine/shaders_src`: `composite_vert`,
  `composite_frag`, `msdf_vert`, `msdf_frag`, `glyph_area`, `glyph_resolve`.
- From `vk_canvas/shaders_src`: `overlay_vert`, `overlay_frag`, `image_vert`,
  `image_frag`, `shape_vert`, `shape_frag`.
- Compute: `tiling`, `coverage` with the explicit stage.

Output goes to `<build>/assets/shaders` on desktop and
`webcam/src/main/assets/shaders` on Android. Copy the build assets next to the
executable; `FileAssetReader` roots at the executable's directory.

### 2.7 Android build traps (measured in Matrix Player / camera app)

| Trap | Fix |
|---|---|
| AGP merges assets before CMake writes them | Make `merge*Assets` depend on `buildCMake*`. Without it, the first APK has no shaders/fonts. |
| `CMAKE_SOURCE_DIR` is the Gradle project dir (`android/` or `webcam/`) | Anchor paths to `REPO_ROOT`/`CAMERA_ROOT` or the current `CMakeLists.txt`, never to `CMAKE_SOURCE_DIR`. |
| `ANativeActivity_onCreate` is garbage-collected | `target_link_options(... -u ANativeActivity_onCreate)`. |
| `std::optional::value_or({})` fails under NDK libc++ | Use an explicit type or `value_or(T{})`. |
| `decltype(x)::value_type` needs `typename` | Add it; libstdc++ is permissive, libc++ is not. |
| `VceShaders.cmake` falls back to a hardcoded Windows path | Resolve `slangc` first with `PhoneCamSlangc.cmake` or the camera app's existing resolution. |
| LTO is disabled under the NDK | A red linker message is expected; the build continues. Do not chase it. |
| `ui_min_text_size.gen.h` from old Matrix Player versions | **Not needed** with the current `app_shell`; the camera app's separate `app_shell` pin **does** expect it and its CMake writes a fallback. Follow the stack you are building. |
| Runtime camera permission | Pure NDK has no permission API in recent NDKs; call `Activity.checkSelfPermission`/`requestPermissions` through JNI and poll. No Java class needed for this; the camera app already has `permissions.hh`. |
| Full `:camera` build needs ONNX Runtime | Post-v1 only; v1 does not build it. |

### 2.8 Android host

Construct `AndroidHost` with:

```cpp
AndroidHost(state,
            /*launchExtraKey=*/nullptr,
            /*fallback=*/nullptr,
            /*requestAllFilesAccess=*/false)
```

- No launch argument: this app is not opened on a file.
- No all-files access: PhoneCam writes only to its private state directory and
  reads its own APK assets.
- `onAppBackgrounded` must release the camera. Android revokes camera access
  when the app is not foregrounded.
- `onSurfaceLost` is about the GPU surface, not the camera. Do not close the
  camera there.

### 2.9 Preview path

The framework already has the Android HWB import:

```cpp
renderer.update_camera_frame(hardware_buffer, [image] { AImage_delete(image); });
```

It handles the YCbCr conversion, external format, rotation and visible size.
Use it instead of writing your own Vulkan external-memory path.

On desktop, `update_external_frame()` is a documented no-op (it releases the
handle). The MVP uses CPU decode + `create_texture` preview. Do not "fix" the
no-op by guessing a desktop import; that is a framework feature, not app code.

---

## 3. Matrix Player files worth reading (not copying)

| File | Why read it |
|---|---|
| `gui/src/player_view.cc` | The real `AppView` implementation: `create()`, `run()`, `onSurfaceLost`, `pump()` ordering, font loading, `Renderer` usage. |
| `gui/src/player_view.hh` | The app's own event/timer vocabularies and the `FrameInputView` alternative. |
| `gui/CMakeLists.txt` | Shader copy target, font copy, executable wiring, platform split. |
| `camera_without_blood/camera/src/main/java/io/nava/camera/HdrCameraSession.java` | Post-v1: the Camera2 session, preview HWB, encoder config and drain loop, if the RAW/high-quality track reuses it. |
| `camera_without_blood/camera/src/main/cpp/jni/jni_camera.cc` | The JNI bridge and the `PreviewSink`/`RecordSink` seams the streamer uses. |
| `camera_without_blood/camera/src/main/cpp/app.cc` | Surface-vs-recorder teardown, orientation, permission flow. |
| `camera_without_blood/camera/src/main/AndroidManifest.xml` | Foreground service, permissions, activity shape. |
| `framework/vk_canvas/app_shell/CLAUDE.md` (desktop) | The `Host`/`AppView` contract, the three names. |
| `framework/vk_canvas/docs/ARCHITECTURE.md` (desktop) | Renderer ownership, frame flow, threading contract. |
| `framework/vk_canvas/core/gpu/renderer.hh` (desktop) | Camera/external frame API, present policy, `create_texture`, readback. |
| `docs/android-platform-reuse.md` (Matrix Player) | The Android duplication lessons: pull insets vs push, touch slop, UTF-16, no `Host` in the framework. |
| `docs/CAMERA_WITHOUT_BLOOD.md` (this repo) | The full camera integration analysis. |

---

## 4. Dependency and license matrix

| Dependency | Version | License | How linked | Notes |
|---|---|---|---|---|
| Desktop `vk_canvas` / `app_shell` | Matrix Player `6292ece` | AGPL-3.0 | source/submodule, static | Desktop only. |
| Android `Vk_Canvas_Lb_LAW` | camera pin `2342959` | AGPL-3.0 | source/submodule, static | Android only; no `ui/` toolkit. |
| Android `app_shell` | camera pin `ec4d8fa` | AGPL-3.0 | source/submodule, static | Android only; separate from `vk_canvas`. |
| `camera_without_blood` | `bd1b85b` | AGPL-3.0 | submodule | The Android camera app; its `THIRD_PARTY_NOTICES.md` governs its tree. |
| `vulkan_font_engine` | nested in each canvas pin | AGPL-3.0 | static | Comes with the canvas. |
| `assets/fonts` (New Computer Modern) | pinned `0bb1f80` | OFL-1.1 / GPL-3.0 (see the submodule's `README.md`) | data | Ship only the allowlist; include the license text. |
| `nlohmann/json` | 3.11.3 | MIT | header-only | Control messages and settings. |
| FFmpeg (`libavcodec`, `libavutil`, `libswscale`) | system 9.x on the reference machine | LGPL-2.1+ for the core; GPL if built with GPL parts | dynamic on Linux, bundled on Windows | For distribution, build/link an **LGPL** configuration; do not link a GPL build and claim LGPL. Audit before shipping. |
| `v4l2loopback` | distro 0.15.4 | GPL-2.0 (kernel module) | runtime dependency | Not linked into the app; the user installs it. |
| Android NDK (Camera2, MediaCodec) | NDK 29 | Apache-2.0 / platform | platform | No extra license obligation beyond the NDK notices. |
| Wayland / xkbcommon | system | MIT / X11-style | dynamic | Desktop only. |
| Vulkan loader | system | Apache-2.0 | dynamic | Desktop only. |
| **Full recorder only:** ONNX Runtime | 1.22.0 | MIT | shared `.so` | Not in the v1 APK. |
| **Full recorder only:** ncnn | pinned submodule | BSD-3-Clause | static | Not in the v1 APK. |
| **Full recorder only:** libFLAC | pinned submodule | BSD-3-Clause | static | Not in the v1 APK. |
| **Full recorder only:** libebml/libmatroska | pinned submodules | LGPL-2.1 | static | Not in the v1 APK. |
| **Full recorder only:** soxr, kiss_fft, libusb | pinned/vendored | LGPL-2.1 / BSD-3 / LGPL-2.1 | static | Not in the v1 APK. |
| **Full recorder only:** stb_image_write, TinyDNGWriter | vendored | Public domain/MIT, MIT | source | Stills; not in the webcam path. |
| `qrcodegen` (future) | TBD | MIT | source | Only if QR pairing is added; record it then. |
| `libyuv` (future) | TBD | BSD-3-Clause | source | Only if the YUV transform benchmark justifies it; a hand-written transform is the default. |

Do not add a dependency to this table after the fact. Add it in the same change
that introduces it, with the version and the reason.

---

## 5. What not to do

- Do not copy `player_view.cc` and delete the music parts. Its size and its
  assumptions (a library, a database, an audio engine) make that a rewrite with
  extra steps.
- Do not copy the recorder's `Recorder`, `isp/`, `audio/` or `muxer/` into the
  webcam target. They are for recording and pull ONNX/ncnn/matroska/FLAC.
- Do not reuse the camera app's hardcoded signing password or its missing
  keystore.
- Do not add `audio_engine` "for future audio". Future audio will have its own
  design; the dependency is not free.
- Do not copy the prototype's GTK layout. Reuse its **behavior** (facing,
  rotation, mirror, flip, resolution, fps, setup, errors), not its widgets.
- Do not keep `scrcpy` as a hidden runtime dependency. It is a comparison tool
  during development only.
- Do not fork `vk_canvas` in place. Patch or upstream, then pin.
