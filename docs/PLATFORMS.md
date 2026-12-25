# Platforms

Status: setup and troubleshooting notes, 2026-11-24. This file describes the
target state. Phase 1 creates the first build; adjust the commands as the tree
appears and record changes here.

---

## 1. Linux desktop (primary)

### 1.1 Session requirement

PhoneCam's desktop UI uses `vk_canvas`'s **Wayland** backend. It does not
provide an X11 backend.

```bash
echo "$XDG_SESSION_TYPE"   # must be "wayland"
echo "$WAYLAND_DISPLAY"
```

Under X11 the window will fail to create or will not present. Use a Wayland
session. XWayland does not help: the app is a Wayland client, not an X11
client. An X11 backend would be a new `vk_canvas` backend, not an app feature.

### 1.2 Packages (Arch reference)

```bash
sudo pacman -S --needed \
  base-devel cmake ninja git pkgconf \
  vulkan-headers vulkan-icd-loader \
  wayland wayland-protocols libxkbcommon \
  shader-slang-bin \
  ffmpeg \
  v4l2loopback-dkms v4l2loopback-utils
```

For other distributions, the equivalents are:

| Arch | Debian/Ubuntu | Fedora |
|---|---|---|
| `vulkan-headers` | `libvulkan-dev` | `vulkan-loader-devel` |
| `vulkan-icd-loader` | `libvulkan1` | `vulkan-loader` |
| `wayland-protocols` | `wayland-protocols` | `wayland-protocols-devel` |
| `libxkbcommon` | `libxkbcommon-dev` | `libxkbcommon-devel` |
| `shader-slang-bin` | build/install Slang | `slang` if packaged |
| `ffmpeg` | `libavcodec-dev libavutil-dev libswscale-dev` | `ffmpeg-devel` |
| `v4l2loopback-dkms` | `v4l2loopback-dkms` | `akmod-v4l2loopback` |

`slangc` is required at build time. If it is not on `PATH`:

```bash
cmake -S . -B build/linux_debug -G Ninja \
      -DCMAKE_BUILD_TYPE=Debug \
      -DVCE_SLANGC=/path/to/slangc
```

### 1.3 Build

```bash
./scripts/linux/build.sh --debug
./build/linux_debug/gui/phonecam-desktop --version
./build/linux_debug/gui/phonecam-desktop
```

Expected tree layout after Phase 1:

```text
build/linux_debug/
  gui/phonecam-desktop
  gui/fonts/...
  assets/shaders/*.spv
```

The app reads shaders from `<exe>/assets/shaders` and fonts from `<exe>/fonts`.
If either is missing, the window is black or the text is blank.

### 1.4 Virtual camera: `v4l2loopback`

#### What it is

`v4l2loopback` is a kernel module that creates a V4L2 device with **output**
capabilities (the app writes frames) and **capture** capabilities (consumers
read frames). `exclusive_caps=1` makes the device announce one direction at a
time, which is what most consumers expect.

#### Check the module

```bash
modinfo v4l2loopback
lsmod | grep v4l2loopback
ls -l /dev/video*
```

#### Load it manually

```bash
sudo modprobe v4l2loopback \
    video_nr=10 \
    card_label=PhoneCam \
    exclusive_caps=1
```

The device is `/dev/video10` unless that number is taken. The app enumerates
and finds the card label; it should not hardcode `/dev/video10`. If 10 is in
use, use `video_nr=-1` (auto-assign) and still find the device by label.

#### Persist it

```bash
# /etc/modprobe.d/phonecam.conf
options v4l2loopback video_nr=10 card_label=PhoneCam exclusive_caps=1

# /etc/modules-load.d/phonecam.conf
v4l2loopback
```

The packaged app should install these through a privileged helper
(`pkexec /usr/lib/phonecam/phonecam-setup`), not by asking for a password in
the app. See `docs/decisions/0004-linux-virtual-camera.md`.

#### Permissions

The user must be able to write `/dev/videoN`:

```bash
groups | tr ' ' '\n' | grep video
sudo usermod -aG video "$USER"
# sign out and back in
```

If the device exists but is not writable, the app must say exactly this, not
"permission denied".

#### Format

The desktop writer asks for `V4L2_PIX_FMT_YUV420` (fourcc `YU12`), which
`v4l2loopback` 0.15.4 advertises:

```bash
v4l2-ctl -d /dev/video10 --list-formats-out
```

If a distro build does not advertise YU12, the fallback order is NV12, then
YUYV. The fallback is logged and visible in the diagnostics panel; do not hide
it.

#### Verify from another app

```bash
# List the formats consumers see
v4l2-ctl -d /dev/video10 --list-formats

# OBS: Sources -> Video Capture Device -> Device: PhoneCam
# Chrome: chrome://settings/content/camera
# ffplay can also open it
ffplay -f v4l2 /dev/video10
```

The camera will only produce frames while PhoneCam is streaming. A consumer
opening an idle device sees the last frame or black; that is expected.

### 1.5 FFmpeg

The desktop decodes H.264 with `libavcodec`. Check development headers:

```bash
pkg-config --modversion libavcodec libavutil libswscale
```

The runtime and headers must match. On Arch, the `ffmpeg` package provides
both. For distribution, build/link an LGPL configuration; the distro package
may be GPL because of `libx264`/`libx265`, which this app does not use. See
`docs/decisions/0006-licensing.md`.

### 1.6 USB mode (Phase 5)

```bash
adb devices -l
# one authorized device:
adb forward tcp:27183 tcp:27183
# then choose "USB (ADB)" in the app
```

Errors:

| Symptom | Cause | Fix |
|---|---|---|
| `no devices` | USB debugging off, cable is charge-only, or no udev rule | Enable Developer options -> USB debugging; use a data cable; check `lsusb`. |
| `unauthorized` | The phone has not accepted the RSA key | Unlock the phone and accept the prompt. |
| `more than one device` | Two phones/emulators | Disconnect one; v1 supports one. |
| `cannot bind` | Port already forwarded | `adb forward --remove tcp:27183`, retry. |

`adb` is not required for Wi-Fi mode. Do not make it a hard dependency of the
application; detect it only when USB is selected.

### 1.7 Logs and state

- Writable state: `$HOME/.phonecam/` (`APP_SHELL_STATE_HOME=.phonecam`).
- Log file: named by `APP_SHELL_APP_NAME` (`phonecam.log`).
- Read-only assets: beside the executable (`assets/shaders`, `fonts`).
- `--log-level debug` enables verbose protocol/media logs; do not ship debug
  as the default.

### 1.8 Common Linux failures

| Symptom | Cause | Fix |
|---|---|---|
| Window never appears | X11 session | Use Wayland. |
| Black window, no text | Fonts/shaders missing or MSDF not initialized | Check `<exe>/fonts` and `<exe>/assets/shaders`; ensure `renderer.initMsdf(font)` runs. |
| `VK_ERROR_INCOMPATIBLE_DRIVER` | No Vulkan ICD / wrong driver | `vulkaninfo --summary`; install the GPU's Vulkan driver. |
| `vk_canvas` shader compile fails | `slangc` missing or wrong version | Pass `-DVCE_SLANGC`; check `slangc --version`. |
| `v4l2loopback` not found | Module not installed | Install `v4l2loopback-dkms`; reboot or `modprobe`. |
| Device is read-only | User not in `video` group | `usermod -aG video`; sign in again. |
| Device busy | Another app is streaming/using it | Stop the other app; the module cannot be reloaded while open. |
| Consumer sees a frozen frame | Stream stopped or decoder stalled | Check the diagnostics panel; the app repeats the last frame by design. |
| Consumer cannot open the device | `exclusive_caps` mismatch or wrong format | Match the module options; check `v4l2-ctl --list-formats-out`. |

---

## 2. Android (self-contained)

### 2.1 Toolchain

| Item | Value |
|---|---|
| Project | `android/` in this repo |
| SDK platform | 36 (`compileSdk 36`) |
| Build tools | 36 |
| NDK | `29.0.14206865` |
| JDK | 17 |
| Gradle | wrapper 9.5.0 |
| AGP | 9.2.0 |
| `minSdk` | 26 |
| `targetSdk` | 36 |
| ABI | `arm64-v8a` (v1) |

Set `ANDROID_HOME` or `ANDROID_SDK_ROOT`. Do not create
`android/local.properties`; it is machine-specific and ignored.

### 2.2 Build and install

```bash
cd android
sh gradlew assembleDebug
adb install -r app/build/outputs/apk/debug/app-arm64-v8a-debug.apk
```

The v1 build does not need `camera_without_blood`, ONNX Runtime, ncnn,
matroska, FLAC or the RAW/ISP stack. If a dependency outside the Android NDK
appears, stop and justify it.

Check the APK contains assets before debugging a black screen:

```bash
unzip -l app/build/outputs/apk/debug/app-arm64-v8a-debug.apk | grep -c 'assets/fonts/'
unzip -l app/build/outputs/apk/debug/app-arm64-v8a-debug.apk | grep -c 'assets/shaders/'
```

Both counts must be greater than zero. If zero, the Gradle asset-merge
dependency is missing.

### 2.3 Permissions

| Permission | Why | When |
|---|---|---|
| `CAMERA` | Camera2 capture | Requested at runtime, not at install. |
| `INTERNET` | TCP server | Normal permission. |
| `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE` | Show the Wi-Fi IP/network state | Normal permission. |
| `WAKE_LOCK` | Keep the CPU awake while streaming | Optional; the screen is kept on via the host. |

No `RECORD_AUDIO` in v1. No storage permission. No foreground service in v1;
background streaming needs a Java service and is deferred.

Runtime camera permission is the only JNI:

1. `Activity.checkSelfPermission("android.permission.CAMERA")`.
2. If not granted, `Activity.requestPermissions(new String[]{...}, code)` on the
   UI thread.
3. Poll `checkSelfPermission` until granted/denied; show a Settings link if
   permanently denied.
4. Do not open the camera before the grant.

### 2.4 Networking

- Wi-Fi: the phone listens on TCP 27183 on the LAN interface. Show the IP.
- USB: `adb forward tcp:27183 tcp:27183` maps the desktop's localhost to the
  phone's localhost.
- State lives in `AndroidHost::stateDir()` (private app storage). No storage
  permission.
- Wi-Fi IP without Java: `getifaddrs()` (NDK API 24+), ignoring loopback and
  IPv6 link-local addresses.
- Shared protocol source: `shared/protocol/`, passed as
  `PHONECAM_PROTOCOL_DIR`.

### 2.5 Camera and encoder notes

- Camera2 NDK: `ACameraManager`/`ACameraDevice`/`ACameraCaptureSession`.
- Preview: `AImageReader(ImageFormat.PRIVATE / AIMAGE_FORMAT_PRIVATE,
  AHARDWARE_BUFFER_USAGE_GPU_SAMPLED_IMAGE)` -> `AImage_getHardwareBuffer` ->
  `Renderer::update_camera_frame`; release exactly once.
- Encoder: `AMediaCodec` H.264 surface input, 720p/1080p, 30 fps, CBR where
  supported, 1 s GOP, SDR BT.709. Link `camera2ndk mediandk`.
- Use two outputs only: preview + encoder. No RAW/still streams in v1.
- If the device rejects the combination, lower preview/encoded resolution and
  report the actual values.
- Front camera preview is not mirrored by the camera. Apply mirror in the UI
  preview and send `mirror` in `stream.start`; the desktop applies it to the
  encoded stream.
- Sensor orientation is in `welcome`; the desktop picks a default rotation.

### 2.6 Screen and lifecycle

- v1 streams in the foreground only. `onAppBackgrounded` stops capture and the
  encoder and closes the camera.
- Keep the screen awake while previewing/streaming (`Host::setKeepAwake`).
- Background/screen-off streaming needs a Java foreground service; it is a
  separate, deferred change.
- On `onSurfaceLost`, do not destroy the camera if the device tolerates it;
  on `onSurfaceRecreated`, rebuild the renderer and re-point the preview sink.
  If the camera must be restarted, say so.

### 2.7 Logs

```bash
adb logcat -s PhoneCam:V AndroidHost:V
adb shell dumpsys media.camera | head -80
adb shell dumpsys media.codec | head -80
```

The native entry point should log phase lines (`entry`, `create`, `run`,
`shutdown`) because `android_main` returning finishes the activity.

### 2.8 Common Android failures

| Symptom | Cause | Fix |
|---|---|---|
| App opens and closes immediately | Native library load or `android_main` returned | Check `android.app.lib_name`, `-u ANativeActivity_onCreate`, logcat. |
| Black screen, no text | Assets missing | Check the APK with `unzip -l`; fix asset-merge dependency. |
| Camera permission dialog never appears | JNI call failed or was made off the UI thread | Check the exception; call on the UI thread; log the result. |
| `createCaptureSession` fails | Unsupported output combination | Fall back; log supported stream configurations. |
| Encoder output is empty | Input surface not in the session, or codec not started | Verify the encoder surface is added and `AMediaCodec_start` ran. |
| Colors are wrong | YUV range/matrix mismatch | Webcam H.264 should be BT.709 limited; verify encoder/decoder assumptions. |
| Preview rotated incorrectly | Sensor orientation vs display rotation | Use both; expose manual rotation. |
| APK unexpectedly needs ONNX/ncnn | Camera recorder leaked into v1 | Remove it; v1 must stay self-contained. |

---

## 3. Windows desktop (Phase 6)

### 3.1 Build

- Visual Studio 2022 with the Desktop C++ workload, CMake, Ninja.
- Vulkan SDK (headers, loader, `slangc`).
- FFmpeg development libraries. Prefer a prebuilt **LGPL** shared build; do
  not rely on a system FFmpeg.
- CMake generator: Ninja or Visual Studio. The app uses `app_shell_win32`
  and compiles `framework/vk_canvas/platform/windows/win32_platform.cc`
  directly, as Matrix Player does.
- The framework's own Windows notes apply: `NOMINMAX`, `UNICODE`,
  `_UNICODE`, and the static runtime flags if building with MSYS2 Clang.

```powershell
cmake -S . -B build/windows -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build/windows
.\build\windows\gui\phonecam-desktop.exe
```

### 3.2 Virtual camera: the hard part

There is no single user-mode virtual-camera API that covers every Windows
version and every consumer. Phase 6 is a decision gate:

| Option | Pros | Cons |
|---|---|---|
| Media Foundation virtual camera (`MFCreateVirtualCamera`) | Modern, user-mode, no kernel driver; works with MF-based apps | Windows 11+; packaging/identity requirements; consumer support must be measured. |
| DirectShow source filter | Works on Windows 10; user-mode COM | Only DirectShow consumers; registration (admin or per-user); many modern apps use MF. |
| OBS Virtual Camera | Proven, widely recognized | Requires OBS installed; not self-contained. |
| Kernel-mode driver | Works everywhere | Driver signing, WHQL/maintenance, security surface; avoid. |

The spike must test at least OBS, the Windows Camera app, Teams or Zoom, and a
browser (`getUserMedia`). Record the result in
`docs/decisions/0007-windows-virtual-camera.md`.

### 3.3 FFmpeg bundling

- Ship `avcodec-*.dll`, `avutil-*.dll`, `swscale-*.dll` next to the exe, plus
  the LGPL notice and the written offer/source instructions required by the
  license.
- Do not assume a system FFmpeg. Do not mix a GPL build with an LGPL claim.
- Test on a clean Windows VM with no development tools installed.

### 3.4 Packaging

- Inno Setup installer.
- Per-user install where possible (no admin for the app itself).
- The virtual camera may need a machine-wide registration; if so, the
  installer must request elevation for that step only and explain why.
- Uninstall must remove the camera device and the registered filter.

### 3.5 Common Windows failures

| Symptom | Cause | Fix |
|---|---|---|
| No camera in apps | The virtual camera is not registered or the app uses a different API | Check the chosen path; test with the Windows Camera app and a browser. |
| Camera appears but is black | Frames are not reaching the sink | Log frame writes; verify the sink is started before `stream.start`. |
| Installer fails | Missing VC runtime or FFmpeg DLLs | Bundle them; test on a clean VM. |
| Firewall prompt | The app listens on TCP | Allow private networks only; the phone is on the LAN. |
| High CPU | Software decode or RGB conversion | Check `thread_count`; avoid per-frame `create_texture` if measured; consider hardware decode later. |

---

## 4. Cross-platform notes

### 4.1 Naming

| Thing | Value |
|---|---|
| App | PhoneCam |
| Desktop binary | `phonecam-desktop` |
| Android package | `io.nerio.phonecam` |
| Android native lib | `phonecam_android` |
| Log tag | `PhoneCam` |
| State dir | `$HOME/.phonecam` (desktop); Android private storage |
| TCP port | 27183 |
| UDP discovery port | 27184 |

### 4.2 Prototype compatibility

The prototype's `.desktop` file uses `io.nerio.PhoneCam` and `camera-web`.
The new app uses `io.nerio.phonecam` and its own icon. Do not install both
desktop files under the same name; the prototype is a development reference,
not a co-installed app.

### 4.3 What is not supported

- macOS: no `vk_canvas` Metal/MoltenVK backend.
- iOS: no target.
- X11-only Linux: the app is a Wayland client.
- Audio: no microphone capture or virtual microphone in v1.
- Multiple phones: one server, one client in v1.
