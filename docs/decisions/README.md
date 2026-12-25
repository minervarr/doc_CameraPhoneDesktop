# Decisions

Each record states a decision, the alternatives considered and the
consequences. Change a decision by editing its record with the new reason and
evidence; do not silently diverge in code.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-framework-reuse.md) | Both v1 apps use Matrix Player's `vk_canvas`+`app_shell`; Linux first, Windows second; Java only for permission JNI | accepted |
| [0002](0002-transport.md) | Wi-Fi TCP first, USB via `adb forward` second, AOA investigated later; plain TCP + per-run token in v1 | accepted |
| [0003](0003-codec-and-decode.md) | Webcam v1 H.264 via AMediaCodec NDK, decoded with FFmpeg; no B-frames | accepted |
| [0004](0004-linux-virtual-camera.md) | `v4l2loopback` with YUV420 (YU12) through a `VideoSink` seam | accepted |
| [0005](0005-preview-and-threading.md) | Per-frame preview texture for MVP; streaming texture API only if measured; latest-frame handoff | accepted |
| [0006](0006-licensing.md) | AGPL-3.0 app; FFmpeg LGPL for distribution; dependency audit | accepted |
| [0007](0007-windows-virtual-camera.md) | Media Foundation vs DirectShow virtual camera | **open** (Phase 6) |
| [0008](0008-android-base.md) | Post-v1 base: `camera_without_blood`; slim webcam module; recorder preserved | superseded for v1 by 0009; retained as RAW/reference |
| [0009](0009-direct-camera-path.md) | v1 Android: self-contained C++ NativeActivity, Camera2 NDK + MediaCodec NDK; camera recorder deferred | accepted |

## Conventions

- Number records in order; never reuse a number.
- Keep the decision short; put measurements and long arguments in the record
  or link to `docs/TESTING.md`.
- A "proposed" record is not binding until accepted.
- The code must name the record when a choice would otherwise look arbitrary.
