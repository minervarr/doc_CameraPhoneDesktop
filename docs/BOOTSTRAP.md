# Bootstrap — repository, desktop shell, and self-contained Android app

Status: instructions for the first implementation session. Run these from
`/home/nerio/code/minervarr/camera-phone-desktop`.

The repository currently has no commits. The commands below create the first
real tree. They clone a large fonts submodule; run them once and keep the
checkout.

---

## 1. Prerequisites

### Linux (Arch reference machine)

```bash
sudo pacman -S --needed \
  base-devel cmake ninja git pkgconf \
  vulkan-headers vulkan-icd-loader \
  wayland wayland-protocols libxkbcommon \
  shader-slang-bin \
  ffmpeg \
  v4l2loopback-dkms v4l2loopback-utils
```

- `slangc` must be on `PATH` (or pass `-DVCE_SLANGC=...`).
- Verify Vulkan: `vulkaninfo --summary` shows a device.
- Verify the loopback module can load: `modinfo v4l2loopback`.
- Verify FFmpeg development headers: `pkg-config --modversion libavcodec`.

### Android

- Android SDK with platform 36 and build-tools 36.
- NDK `29.0.14206865` (the version Matrix Player pins).
- JDK 17.
- `ANDROID_HOME` or `ANDROID_SDK_ROOT` set. Do not create
  `android/local.properties`.

Reference environment at the time of writing:

| Item | Value |
|---|---|
| OS | Arch Linux, kernel 7.3.4 |
| Session | Wayland (`XDG_SESSION_TYPE=wayland`) |
| GPU | Intel UHD (Tiger Lake), Vulkan 1.4 |
| FFmpeg | 9.0.2, libavcodec 63.1.102 |
| v4l2loopback | 0.15.4, `/dev/video10`, `exclusive_caps=1` |
| Android SDK | `$HOME/Android/Sdk`, platforms 36/37, build-tools 36/37 |
| NDK | `29.0.14206865` (30.0.16248370 also present) |

---

## 2. Add the framework submodules

The short path is the bootstrap script (idempotent, does not build):

```bash
./scripts/bootstrap.sh
./scripts/check-pins.sh
```

It initializes only the v1 framework and fonts, checks out the pins, updates
nested submodules and vendors `nlohmann/json`. The manual equivalent is below,
so the script's behavior is auditable.

The pins are the exact commits this project uses. Do not float on `main`.

```bash
cd /home/nerio/code/minervarr/camera-phone-desktop

# vk_canvas contains app_shell and the font engine nested submodule.
git submodule add https://github.com/minervarr/Vk_Canvas_Lb_LAW.git framework/vk_canvas
git -C framework/vk_canvas checkout 6292ecef6263207e87a5cdabb8f3f52e41c69e7c

# The shipped UI faces. Large; used only as a source for the allowlist copy.
git submodule add https://github.com/minervarr/assets-fonts.git assets/fonts
git -C assets/fonts checkout 0bb1f804edfad37594de5cab2de0d36a7c85f8ef

# Nested submodule for the v1 framework.
git submodule update --init --recursive framework/vk_canvas assets/fonts
```

Verify:

```bash
git -C framework/vk_canvas status --short     # empty
git -C framework/vk_canvas log -1 --oneline   # 6292ece ...
git -C framework/vk_canvas/first_party/vulkan_font_engine log -1 --oneline
git -C assets/fonts log -1 --oneline          # 0bb1f80 ...
```

### Optional post-v1: camera recorder

`libs/camera_without_blood` remains a submodule at
`bd1b85b957512685a85780f8464219d65e93ad63`, but **v1 does not initialize or
build it**. If you deliberately start the RAW/high-quality track:

```bash
git submodule update --init --recursive libs/camera_without_blood
```

It has its own framework pins (`Vk_Canvas_Lb_LAW 2342959...` and
`app_shell ec4d8fa...`). Do not mix them into v1.

Do **not** add `third_party/libjpeg-turbo`, `third_party/soxr`,
`framework/audio_engine`, `framework/archive_engine`, ONNX Runtime or ncnn to
v1. They are not needed.

---

## 3. Vendor the JSON library

Control messages are JSON. Use one small, permissively licensed header:

```bash
mkdir -p third_party/nlohmann
curl -L -o third_party/nlohmann/json.hpp \
  https://github.com/nlohmann/json/releases/download/v3.11.3/json.hpp
sha256sum third_party/nlohmann/json.hpp   # record it in docs/REUSE.md
```

License: MIT. Version: 3.11.3. Record both in
[`docs/decisions/0006-licensing.md`](decisions/0006-licensing.md) and
[`docs/REUSE.md`](REUSE.md).

If the machine is offline, use a local copy of the same version. Do not let the
build download it at configure time; the tree must build from a clean clone
without network access after submodules are present.

---

## 4. Desktop CMake skeleton

The repository already contains `cmake/PhoneCamSlangc.cmake` (adapted from
Matrix Player) and `cmake/PhoneCamFonts.cmake` (the font allowlist). Review
them, then create `CMakeLists.txt` at the repository root. The shape below is
the minimum that will produce a running shell. It is a template, not a final
file: split the helper logic into `cmake/` as it grows.

```cmake
cmake_minimum_required(VERSION 3.22)
project(phonecam CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "" FORCE)
endif()

# ── app_shell names: MUST be set before add_subdirectory ────────────────────
set(APP_SHELL_APP_NAME     "phonecam"          CACHE STRING "" FORCE)
set(APP_SHELL_WIN_CLASS    "PhoneCamMain"      CACHE STRING "" FORCE)
set(APP_SHELL_WINDOW_TITLE "PhoneCam"          CACHE STRING "" FORCE)
set(APP_SHELL_APP_ID       "io.nerio.phonecam" CACHE STRING "" FORCE)
set(APP_SHELL_STATE_HOME   ".phonecam"         CACHE STRING "" FORCE)

# ── vk_canvas core + app_shell + exactly one desktop backend ────────────────
add_subdirectory(framework/vk_canvas/core        vk_canvas_build)
add_subdirectory(framework/vk_canvas/app_shell   app_shell_build)
if(NOT WIN32)
    add_subdirectory(framework/vk_canvas/platform/linux vk_canvas_linux_build)
endif()

# ── shaders ─────────────────────────────────────────────────────────────────
include(cmake/PhoneCamSlangc.cmake)
phonecam_resolve_slangc()
include(framework/vk_canvas/cmake/VceShaders.cmake)

set(PC_SHADER_OUT ${CMAKE_BINARY_DIR}/assets/shaders)
set(PC_FONT_SHADER_SRC
    ${CMAKE_SOURCE_DIR}/framework/vk_canvas/first_party/vulkan_font_engine/shaders_src)
set(PC_VK_SHADER_SRC
    ${CMAKE_SOURCE_DIR}/framework/vk_canvas/shaders_src)

vce_compile_slang(compile_shared_shaders ${PC_SHADER_OUT} ${PC_FONT_SHADER_SRC}
    composite_vert composite_frag msdf_vert msdf_frag glyph_area glyph_resolve)
vce_compile_slang_stage(compile_shared_compute_shaders ${PC_SHADER_OUT}
    ${PC_FONT_SHADER_SRC} compute tiling coverage)
vce_compile_slang(compile_vk_canvas_shaders ${PC_SHADER_OUT} ${PC_VK_SHADER_SRC}
    overlay_vert overlay_frag image_vert image_frag shape_vert shape_frag)

# ── fonts + app targets ─────────────────────────────────────────────────────
include(cmake/PhoneCamFonts.cmake)

find_package(Threads REQUIRED)
find_package(PkgConfig REQUIRED)
pkg_check_modules(FFMPEG REQUIRED IMPORTED_TARGET
    libavcodec libavutil libswscale)

enable_testing()

add_subdirectory(core)
add_subdirectory(gui)
```

Notes:

- `vk_canvas` has no root `CMakeLists.txt`; adding `core/` and exactly one
  platform backend is the documented consumer shape.
- On Windows, do not `add_subdirectory` `platform/windows` (it is a standalone
  demo). Compile `framework/vk_canvas/platform/windows/win32_platform.cc`
  directly into the app, as Matrix Player does.
- `PhoneCamSlangc.cmake` is a copy of Matrix Player's
  `cmake/MatrixSlangc.cmake` with the function renamed. If copying is
  undesirable, keep the original name but still resolve `slangc` before
  including `VceShaders.cmake`.
- `VceShaders.cmake` writes `.spv` files into `PC_SHADER_OUT`. The desktop app
  must copy `${CMAKE_BINARY_DIR}/assets` next to the executable (the
  `FileAssetReader` roots at the executable's directory). Add an `ALL` copy
  target that depends on all three shader targets.
- Fonts are copied to `<exe dir>/fonts/` (not `assets/fonts`). The app opens
  `exeDir() + "fonts/..."` through `Host::dataReader()`. On Android the same
  logical path is an APK asset name.

### `cmake/PhoneCamFonts.cmake` shape

```cmake
set(PHONECAM_SHIPPED_FONTS
    newcomputermodern/NewCM10-Regular.otf
    newcomputermodern/NewCM10-Bold.otf
    newcomputermodern/NewCM10-Italic.otf
    newcomputermodern/NewCMMono10-Regular.otf)

function(phonecam_copy_fonts target repo_root dest)
    foreach(f ${PHONECAM_SHIPPED_FONTS})
        add_custom_command(TARGET ${target} POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E make_directory ${dest}
            COMMAND ${CMAKE_COMMAND} -E copy_if_different
                ${repo_root}/assets/fonts/${f} ${dest}/${f})
    endforeach()
endfunction()
```

Add fallback faces only when the UI needs them. Each face adds APK size; the
font source submodule is ~127 MB, so the allowlist is load-bearing.

---

## 5. Portable core skeleton

Create:

```text
core/CMakeLists.txt
core/include/phonecam/log.hh
core/include/phonecam/settings.hh
core/include/phonecam/version.hh
core/src/log.cc
core/src/settings.cc
core/src/version.cc
core/tests/settings_test.cc
```

`core/CMakeLists.txt`:

```cmake
add_library(phonecam_core STATIC
    src/log.cc
    src/settings.cc
    src/version.cc)

target_include_directories(phonecam_core PUBLIC include)
target_compile_features(phonecam_core PUBLIC cxx_std_17)
target_link_libraries(phonecam_core PUBLIC Threads::Threads)

if(CMAKE_BUILD_TYPE STREQUAL "Debug")
    add_executable(settings_test tests/settings_test.cc src/settings.cc)
    target_include_directories(settings_test PRIVATE include)
    add_test(NAME settings_test COMMAND settings_test)
endif()
```

Keep `log.hh` platform-free. On Android, its implementation includes
`<android/log.h>`; select that with `#if defined(__ANDROID__)` inside
`log.cc`, not in the header.

---

## 6. Desktop GUI skeleton

Create:

```text
gui/CMakeLists.txt
gui/src/desktop_main.cc
gui/src/phonecam_app.hh
gui/src/phonecam_app.cc
```

- `desktop_main.cc` only defines `int app_shell_main(int argc, char** argv)`;
  it constructs `PhoneCamApp`, calls `create()`/`run()`, returns 0.
- `PhoneCamApp : public FrameInputView` (from `frame_input_view.hh`):
  - `create()`: `host_ = make_host()`, `host_->init(this)`,
    `Renderer renderer(host_->surfaceProvider(), host_->assetReader(), 3)`,
    load fonts, `renderer.initMsdf(font)`, compute `UiMetrics`.
  - `run()`: while running, `beginFrame(); host_->pump(haveWork);` then draw
    if dirty. Re-test `renderer_` after `pump`.
  - Override `onHostResized`, `onSurfaceLost`, `onSurfaceRecreated`,
    `shutdown`.
- Draw `ui::Context` + a header + an empty preview rectangle + a status line.
  Use `ui::Theme` and `ui::TypeScale`, not hardcoded pixels.
- Add `--version`, `--help`, `--log-level` parsing in `app_shell_main`.

`gui/CMakeLists.txt`:

```cmake
add_executable(phonecam-desktop
    src/desktop_main.cc
    src/phonecam_app.cc)

target_include_directories(phonecam-desktop PRIVATE src)
target_link_libraries(phonecam-desktop PRIVATE
    phonecam_core app_shell app_shell_wayland vk_canvas_core)
target_compile_options(phonecam-desktop PRIVATE -Wall)

add_dependencies(phonecam-desktop
    compile_shared_shaders compile_shared_compute_shaders compile_vk_canvas_shaders)
phonecam_copy_fonts(phonecam-desktop ${CMAKE_SOURCE_DIR}
                    $<TARGET_FILE_DIR:phonecam-desktop>/fonts)
```

The `copy_shader_assets` target must also depend on the shader targets and be
an `ALL` target, as in Matrix Player's `gui/CMakeLists.txt`.

---

## 7. Android (self-contained, no camera_without_blood)

Create a self-contained C++ `NativeActivity` app in `android/` in this repo.
Do **not** build or link `libs/camera_without_blood`; it is an optional post-v1
reference.

### 7.1 Gradle project

```text
android/
  build.gradle              AGP 9.2.0
  settings.gradle           rootProject.name = 'phonecam_android'
  gradle/wrapper/           Gradle 9.5.0
  gradlew / gradlew.bat
  app/
    build.gradle
    src/main/AndroidManifest.xml
    src/main/cpp/              native sources + CMakeLists.txt
    src/main/assets/shaders/    compiled by CMake
    src/main/assets/fonts/      copied by CMake
```

Native sources in `android/app/src/main/cpp/`:
`main.cc`, `phonecam_app.cc/.hh`, `android_camera.cc/.hh`, `android_encoder.cc/.hh`,
`android_streamer.cc/.hh`, `CMakeLists.txt`.

`app/build.gradle`:

- namespace `io.nava.phonecam`, applicationId `io.nerio.phonecam`
- `compileSdk 36`, `targetSdk 36`, `minSdk 26`, NDK `29.0.14206865`
- `abiFilters 'arm64-v8a'` for v1
- `externalNativeBuild.cmake.path 'src/main/cpp/CMakeLists.txt'`
- `afterEvaluate`: `merge*Assets` depends on `buildCMake*`

### 7.2 Manifest

- `android.app.NativeActivity` with
  `android.app.lib_name = phonecam_android`
- `CAMERA`, `INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`,
  `WAKE_LOCK`
- No Java service, no storage permission, no `RECORD_AUDIO`
- `configChanges` for orientation/density/etc. as in Matrix Player's Android app

### 7.3 Native CMake

```cmake
cmake_minimum_required(VERSION 3.22.1)
project(phonecam_android CXX)
set(CMAKE_CXX_STANDARD 17)

set(REPO_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/../../../../..)  # android/app/src/main/cpp -> repo
set(CANVAS_DIR ${REPO_ROOT}/framework/vk_canvas)
set(NATIVE_GLUE ${ANDROID_NDK}/sources/android/native_app_glue)

set(APP_SHELL_APP_NAME "phonecam" CACHE STRING "" FORCE)
set(APP_SHELL_WIN_CLASS "PhoneCamMain" CACHE STRING "" FORCE)
set(APP_SHELL_WINDOW_TITLE "PhoneCam" CACHE STRING "" FORCE)
set(APP_SHELL_APP_ID "io.nerio.phonecam" CACHE STRING "" FORCE)
set(APP_SHELL_NATIVE_APP_GLUE_DIR ${NATIVE_GLUE} CACHE PATH "" FORCE)

add_subdirectory(${CANVAS_DIR}/core ${CMAKE_BINARY_DIR}/vk_canvas)
add_subdirectory(${CANVAS_DIR}/app_shell ${CMAKE_BINARY_DIR}/app_shell)

include(${CANVAS_DIR}/cmake/VceShaders.cmake)
set(SHADER_OUT ${CMAKE_CURRENT_SOURCE_DIR}/../assets/shaders)
vce_compile_slang(compile_shared_shaders ${SHADER_OUT}
    ${CANVAS_DIR}/first_party/vulkan_font_engine/shaders_src
    composite_vert composite_frag msdf_vert msdf_frag glyph_area glyph_resolve)
vce_compile_slang_stage(compile_shared_compute_shaders ${SHADER_OUT}
    ${CANVAS_DIR}/first_party/vulkan_font_engine/shaders_src compute tiling coverage)
vce_compile_slang(compile_vk_canvas_shaders ${SHADER_OUT}
    ${CANVAS_DIR}/shaders_src
    overlay_vert overlay_frag image_vert image_frag shape_vert shape_frag)

add_library(phonecam_android SHARED
    main.cc
    phonecam_app.cc
    android_camera.cc
    android_encoder.cc
    android_streamer.cc
    ${CANVAS_DIR}/platform/android/android_platform.cc
    ${NATIVE_GLUE}/android_native_app_glue.c
    ${PHONECAM_PROTOCOL_DIR}/protocol.cc)

target_include_directories(phonecam_android PRIVATE
    ${CANVAS_DIR}/core ${CANVAS_DIR}/platform/android
    ${CANVAS_DIR}/app_shell ${CANVAS_DIR}/app_shell/os
    ${NATIVE_GLUE} ${PHONECAM_PROTOCOL_DIR})

target_link_libraries(phonecam_android
    app_shell app_shell_android vk_canvas_core
    android log vulkan camera2ndk mediandk)
target_link_options(phonecam_android PRIVATE -u ANativeActivity_onCreate)
add_dependencies(phonecam_android compile_shared_shaders compile_shared_compute_shaders compile_vk_canvas_shaders)
```

Do **not** add `camera_without_blood`, ncnn, ONNX Runtime, FLAC, libmatroska,
soxr, kiss_fft, libusb, AAudio or the recorder's ISP/audio/muxer.

### 7.4 Camera2 NDK preview + permission

- `ACameraManager` enumerate/open; `AImageReader` with
  `AIMAGE_FORMAT_PRIVATE` + `AHARDWARE_BUFFER_USAGE_GPU_SAMPLED_IMAGE`.
- `ACameraDevice_createCaptureSession` with the preview reader.
- `AImageReader_acquireLatestImage` -> `AImage_getHardwareBuffer` ->
  `Renderer::update_camera_frame(hwb, release)`; release exactly once.
- Runtime camera permission is the only JNI:
  `Activity.checkSelfPermission` / `requestPermissions`, then poll. No Java
  class, no Java UI.
- v1 is foreground-only; keep the screen awake. Background streaming needs a
  Java service and is deferred.

### 7.5 Build

```bash
cd android
sh gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-arm64-v8a-debug.apk
adb logcat -s PhoneCam:V AndroidHost:V
```

The build must not need ONNX Runtime or the camera recorder. Lean v1 means the
`libs/camera_without_blood` submodule is optional and uninitialized.

## 8. First build and verification

```bash
cmake -S . -B build/linux_debug -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build build/linux_debug -j"$(nproc)"
./build/linux_debug/gui/phonecam-desktop --version
./build/linux_debug/gui/phonecam-desktop
```

Check:

- The window opens on Wayland.
- The title is `PhoneCam`.
- Text is legible and not a black rectangle (fonts and MSDF loaded).
- Clicking does not crash; the window closes cleanly.
- `build/linux_debug/assets/shaders/*.spv` exists.
- `build/linux_debug/gui/fonts/...` exists.

Android (self-contained, no ONNX):

```bash
cd android
sh gradlew assembleDebug

unzip -l app/build/outputs/apk/debug/app-arm64-v8a-debug.apk | grep -c 'assets/fonts/'
# must be > 0; 0 means the asset-merge dependency is missing
adb install -r app/build/outputs/apk/debug/app-arm64-v8a-debug.apk
adb logcat -s PhoneCam:V AndroidHost:V
```

The v1 build must not need ONNX Runtime or the camera recorder.

---

## 9. Common failures

| Symptom | Cause | Fix |
|---|---|---|
| `slangc` not found / hardcoded `C:/VulkanSDK` | `VceShaders.cmake` was included before resolving `slangc`. | Include `PhoneCamSlangc.cmake` and call `phonecam_resolve_slangc()` first. |
| Window opens black, no text | Fonts missing or MSDF shaders not found. | Check `<exe>/fonts/` and `<exe>/assets/shaders/`; add the asset copy target/dependency. |
| APK starts and exits | Native library failed to load or `android_main` returned. | `adb logcat`; check `android.app.lib_name` is `phonecam_android`, and `-u ANativeActivity_onCreate` is set. |
| APK has no fonts/shaders | AGP merged assets before CMake wrote them. | `merge*Assets` must depend on `buildCMake*`. |
| `Vulkan` not found | Headers/loader absent. | Install `vulkan-headers` and `vulkan-icd-loader`; check `vulkaninfo`. |
| Wayland window fails | Running under X11. | Use a Wayland session; X11 needs a new backend (out of scope). |
| `std::optional::value_or({})` fails under NDK | libc++ is stricter than libstdc++. | Use an explicit type or `value_or(Type{})`. |
| Linker drops `ANativeActivity_onCreate` | LTO/GC removed the entry point. | `-u ANativeActivity_onCreate`. |
| APK unexpectedly needs ONNX/ncnn/matroska/FLAC | Camera recorder leaked into v1 | Remove it; v1 must stay self-contained. |

---

## 10. After the shell works

1. Record the exact commands and workarounds in `.opencode/status.md`.
2. Update `docs/TASKS.md` (P1A/P1B checked).
3. Move to Phase 2 (protocol) only after the self-contained Android APK shows
   the live preview and the desktop shell opens.
4. Do not start Phase 3 with the camera recorder. Add Camera2 NDK encoder
   surface + AMediaCodec H.264 to `android/`; the recorder is post-v1.

---

## Appendix A — Pinned revisions

| Repository | URL | Pin |
|---|---|---|
| Vk_Canvas_Lb_LAW (desktop) | `https://github.com/minervarr/Vk_Canvas_Lb_LAW.git` | `6292ecef6263207e87a5cdabb8f3f52e41c69e7c` |
| fonts | `https://github.com/minervarr/assets-fonts.git` | `0bb1f804edfad37594de5cab2de0d36a7c85f8ef` |
| camera_without_blood (optional/post-v1) | `https://github.com/minervarr/camera_without_blood.git` | `bd1b85b957512685a85780f8464219d65e93ad63` |
| Vk_Canvas_Lb_LAW (camera submodule) | same URL | `234295950ddca870602bb160f4c4963e382448ed` |
| app_shell (camera submodule) | `https://github.com/minervarr/app_shell` | `ec4d8fa5cd0b2e70f07c2c5c538f8be08a254cfb` |
| vulkan_font_engine (nesting) | `https://github.com/minervarr/vulkan_font_engine` | `a792af80697fb2274c5529dd3bc7221709f0ac53` (desktop) / `4dbaf84...` (camera); resolved by `--recursive` |
| nlohmann/json | `https://github.com/nlohmann/json` | `v3.11.3` (single header, MIT) |

If a submodule is updated later, pin the new commit deliberately and record
why in `docs/decisions/`.

## Appendix B — What is deliberately absent

- `framework/audio_engine`
- `framework/archive_engine`
- `third_party/sqlite3`
- `third_party/soxr`
- `third_party/libjpeg-turbo`
- `assets/icons/matrix-icons.otf`
- `app.ico` (Windows icon; add a PhoneCam icon in Phase 6 if needed)

They belong to Matrix Player, not to this app. Adding them without a feature
that needs them is a scope violation.
