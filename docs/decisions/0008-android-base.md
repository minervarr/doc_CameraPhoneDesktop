# ADR 0008 — Post-v1 RAW/high-quality base: `camera_without_blood`

Status: post-v1 reference, 2026-11-24. **Superseded for v1 by ADR 0009**
(self-contained C++ Camera2/MediaCodec). Use this only if the RAW/highest-quality
track is revived.

## Context

The first plan assumed a new Android app written from scratch with
`NativeActivity`, Camera2 NDK and MediaCodec. While writing that plan, the
repository gained `libs/camera_without_blood`: a mature, device-verified
Android camera recorder with a Java Camera2 session, a native Vulkan UI,
MediaCodec HEVC recording, a foreground service, permissions and a preview
path. It is much further along than a new Camera2 app would be.

It is also a **recorder**, not a webcam. Its encoder is tuned for maximum
recording quality (largest sensor resolution, HEVC Main10, up to ~200 Mbps),
and its heavy paths (RAW ISP, DNG/PNG stills, USB/FLAC audio, DeepFilterNet,
ncnn, ONNX Runtime, Matroska muxer) are irrelevant to streaming.

Building the full `:camera` library currently fails on a fresh clone because
the ONNX Runtime `.so` is git-ignored; regenerating it takes 30–99 minutes and
several GB.

## Decision

**Applies only if the post-v1 RAW/high-quality track is revived.** v1 is ADR
0009.

1. **Use `camera_without_blood` as the Android codebase.** Do not write a
   second Camera2/MediaCodec stack.
2. **Add a slim `:webcam` application module** inside that repo. It reuses:
   - the Java `HdrCameraSession` and `RecordingService` source files;
   - the native `jni_camera` bridge, logger and the `still_writer` JNI symbol;
   - the camera app's pinned `Vk_Canvas_Lb_LAW` and `app_shell`;
   - the camera app's shader/font asset pattern and foreground service.
3. **Requires a small additive config seam** in the camera app:
   `CameraConfig` (width/height/fps/bitrate/codec/facing/mode), a public
   `HdrCameraSession.setConfig(...)`, an active-config/capability query, and an
   AVC/720p-1080p branch in encoder configuration. Keep the recorder defaults
   unchanged when no config is set. Add `hdr_set_config` /
   `hdr_list_capabilities` to `jni_camera`. If the project later forbids *any*
   change to the camera app, fall back to a separate webcam Camera2 session
   and accept that it is no longer "most of the library". See
   `docs/CAMERA_WITHOUT_BLOOD.md` §5.0 and §9.
4. **Do not build the full `:camera` recorder for the webcam.** The slim
   target compiles only the camera preview/encoder bridge, the new streamer,
   the canvas/app shell and the shared protocol. It does not link ONNX Runtime,
   ncnn, FLAC, libebml/libmatroska, soxr, kiss_fft, libusb or AAudio.
5. **Use the existing `RecordSink`** (`nativeOnVideoFormat` /
   `nativeOnVideoPacket`) as the streaming tap. The native `WebcamStreamer`
   consumes CSD + access units and writes the protocol; no muxer.
6. **Keep the UI native, but accept Java for the camera.** The live Camera2
   session stays in Java because 10-bit HDR/HLG has no NDK equivalent and the
   existing code is device-verified. The webcam UI is direct `Canvas`.
7. **Keep the two framework stacks separate.** The Android app uses the camera
   repo's `Vk_Canvas_Lb_LAW 2342959` + `app_shell ec4d8fa`; the desktop uses
   Matrix Player's `vk_canvas 6292ece`. They share the protocol, not UI code.

## Consequences

- The Android app starts from a working camera, not from a blank NativeActivity.
- The webcam APK is much smaller and builds without the ONNX Runtime wall.
- The recorder remains available and unchanged; webcam mode is additive.
- Two framework versions must be kept straight. Do not mix headers or assume
  `ui::Context` exists on Android.
- The camera app's repo needs hygiene fixes (Gradle wrapper, signing password,
  stale `compile_commands.json`) before it is reproducible.
- The shared protocol must be factored into `shared/protocol/` (or a small
  submodule) so both sides compile one implementation.

## Alternatives rejected

- **Write a new NativeActivity/Camera2 NDK app**: wastes the working camera
  app and repeats solved problems (HDR profile, preview HWB, session lifecycle,
  foreground service).
- **Add webcam mode to the full `:camera` app**: requires ONNX Runtime, ships
  audio/ISP/muxer/AI, and makes the webcam a mode of a recorder state machine.
- **Use the `:camera` AAR as a dependency**: pulls the heavy native library and
  its ONNX dependency; the webcam has a different encoder/UI/streaming policy.
- **Use only the camera app's preview and encode on the desktop**: loses the
  device-verified Camera2/encoder work and the foreground service.
- **Move the Camera2 session to NDK**: no 10-bit HDR profile equivalent; a
  rewrite with no benefit for this product.
