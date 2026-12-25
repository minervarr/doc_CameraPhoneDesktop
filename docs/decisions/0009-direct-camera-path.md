# ADR 0009 — v1 Android path: self-contained C++ Camera2/MediaCodec

Status: accepted, 2026-11-24. Supersedes ADR 0008 for v1.

## Context

The project initially considered building the Android webcam on top of the
existing `camera_without_blood` recorder. That app has a mature Camera2/RAW/ISP
pipeline, but it is a recorder: its encoder is hardcoded to maximum-resolution
HEVC Main10, its camera session is Java, and its useful webcam seam would
require modifying `HdrCameraSession`. Building the full recorder also requires
ONNX Runtime and pulls audio/ISP/muxer/AI that a webcam does not need.

The project owner wants:

- the camera recorder APK to stay free of webcam code and unrelated packages;
- the webcam app to be self-contained and lean;
- the most direct, efficient Android camera path for v1;
- no Java UI; JNI only where there is no native way;
- RAW/highest-quality work deferred to a later track.

## Decision

1. **v1 Android is a self-contained C++ `NativeActivity` in this repo's
   `android/`.** It uses:
   - Camera2 NDK (`ACameraManager`, `ACameraDevice`, `ACaptureSession`,
     `AImageReader`);
   - MediaCodec NDK (`AMediaCodec`) H.264 surface input;
   - `AHardwareBuffer` preview into `vk_canvas`;
   - `app_shell` Android host and native Vulkan UI;
   - the shared protocol.
2. **No Java UI and no Java camera service in v1.** The only JNI is the runtime
   camera-permission request (`checkSelfPermission`/`requestPermissions` +
   poll), which has no NDK equivalent. If a second JNI use appears, it needs a
   written reason.
3. **`camera_without_blood` is not a v1 dependency.** It remains in the tree
   as an optional post-v1 reference for RAW/high-quality capture and for the
   recorder's own resolution/quality controls. Do not compile or link it in the
   webcam APK. Do not add webcam code to the recorder.
4. **v1 streams in the foreground only.** Background/screen-off streaming
   requires a Java foreground service; it is deferred. The app keeps the
   screen awake while previewing/streaming.
5. **v1 codec is H.264 via AMediaCodec NDK**, baseline/main, no B-frames,
   1 s GOP, CBR/low-latency where supported. HEVC/RAW/PQ is post-v1.
6. **Resolution/quality controls for the original camera app** are a separate
   post-v1 task in `camera_without_blood`; they are not part of the webcam v1
   build.

## Consequences

- The v1 APK is small and independent: no ONNX, ncnn, matroska, FLAC, libusb,
  audio engine, ISP or camera recorder.
- The Android app uses the same framework family as the desktop
  (`vk_canvas` + `app_shell`), reducing version skew.
- The recorder remains untouched; webcam and recorder can evolve separately.
- Background streaming is a known v1 limitation, not a hidden bug.
- RAW/high-quality work is deliberately late; the direct Camera2 + hardware
  encoder path is the product default.
- The one Java/JNI exception (runtime permission) is documented and isolated.

## Alternatives rejected

- **Use `camera_without_blood` unmodified**: its encoder is max-resolution
  HEVC, not a webcam; no public config seam.
- **Modify `camera_without_blood` first**: technically viable but couples v1 to
  a heavy recorder and its ONNX/audio/ISP stack; deferred.
- **Java Camera2/MediaCodec**: fast to write, but violates the no-Java-UI /
  native-first requirement and adds a second app surface.
- **RAW/Vulkan ISP for v1**: more GPU/CPU, more code, higher latency, not the
  efficient default.
- **Background service in v1**: requires Java; not needed for the first
  vertical slice.
