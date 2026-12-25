# ADR 0001 — Framework reuse and platform order

Status: accepted, 2026-11-24.

## Context

The prototype uses GTK4 for the desktop panel and `scrcpy` for the media path.
Matrix Player already maintains a native cross-platform framework:
`vk_canvas` (Vulkan renderer, Canvas, text, widgets, Linux/Wayland, Win32 and
Android backends) and `app_shell` (`Host`/`AppView`, lifecycle, input, paths,
Android host). Rebuilding a second UI stack would duplicate maintenance and
give the two apps different behavior on the same platform.

The app must run on Android and Desktop. "Desktop" in this project means Linux
first, then Windows, because:

- The prototype is Linux-only and the reference machine is Linux/Wayland.
- `v4l2loopback` is a solved Linux virtual-camera mechanism.
- The Windows virtual camera is a genuinely hard, separate problem
  (see ADR 0007) and should not block the Linux vertical slice.

## Decision

1. **Desktop:** use Matrix Player's `vk_canvas` + folded `app_shell`, pinned to
   `6292ece...`. Do not fork it in place.
2. **Android v1:** use the same framework family (`vk_canvas` + Android
   `app_shell`) pinned to the same Matrix Player commit, with Camera2 NDK +
   MediaCodec NDK in a self-contained `NativeActivity`. See ADR 0009.
3. Use the shared `assets/fonts` submodule for both UIs, copying only an
   allowlist.
4. Linux/Wayland is the first desktop target. Windows follows after the Linux
   media and virtual-camera path is stable.
5. Reuse **mechanisms, not architecture**. The desktop `core/` is
   protocol/media/settings; Android uses the framework's Android host and its
   own native Camera2/encoder code.
6. Do **not** add `audio_engine`, `archive_engine`, `sqlite3`, `soxr`,
   `libjpeg-turbo`, ONNX Runtime or ncnn to the v1 tree.
7. The Android v1 app is native. The only Java/JNI use is runtime camera
   permission, which has no NDK equivalent. `camera_without_blood` is not a v1
   dependency; it is an optional post-v1 RAW/high-quality reference.

## Consequences

- The project uses one framework family for both targets; no second canvas pin.
- The Linux desktop requires Wayland; X11 is not supported. An X11 backend
  would be a `vk_canvas` change, not an app feature.
- The Android webcam APK stays small: no audio, database, JPEG, ISP, RAW, muxer
  or ONNX Runtime stack.
- v1 streams in the foreground only; background streaming needs a Java service
  and is deferred.
- Framework gaps (desktop streaming texture, desktop external frame) are
  handled explicitly, measured, and documented rather than worked around
  silently.
- Windows is delayed but not designed out; the media core and protocol remain
  portable.

## Alternatives rejected

- **GTK4 desktop only**: duplicates the toolkit, no Android reuse, contradicts
  the user's request to use Matrix Player's framework.
- **Qt/QML**: heavy, a second runtime, and not the framework's model.
- **Port the whole Matrix Player app and delete music code**: carries audio,
  DB, EQ and a 13k-line UI; the deletion is a rewrite with extra steps.
- **Build v1 on `camera_without_blood`**: heavy, Java camera session,
  ONNX/audio/ISP/muxer, and requires modifying its encoder for a webcam.
- **Windows first**: the virtual-camera problem would block the whole project.
- **Java Android app**: violates the native-first requirement and duplicates
  the UI/media path.
