# ADR 0004 — Linux virtual camera

Status: accepted, 2026-11-24.

## Context

Desktop applications consume cameras through V4L2. A userspace process cannot
magically become a camera; it needs a device other applications can open.

Candidates:

- **`v4l2loopback`**: a kernel module that creates a V4L2 device with output
  caps (the app writes) and capture caps (consumers read). The prototype
  already uses it. Mature, widely packaged, supports YUV420/NV12/YUYV and
  compressed formats.
- **`akvcam`**: another virtual-camera kernel module; less ubiquitous, more
  packaging work.
- **PipeWire camera node**: the modern Linux direction, but consumer support
  is still uneven and it is not a V4L2 device; browser/OBS behavior varies.
- **OBS virtual camera**: requires OBS and its module; not self-contained.
- **A real capture device / loopback cable**: absurd.

## Decision

1. Use `v4l2loopback` with `exclusive_caps=1` and a stable card label
   (`PhoneCam`). Do not hardcode `/dev/video10`; enumerate and match. Use
   `video_nr=-1` (auto-assign) when the requested number is taken.
2. Write **YUV420 (`V4L2_PIX_FMT_YUV420`, YU12)**. It matches the decoder's
   native YUV420P output, avoids an RGB round trip, and 0.15.4 advertises it.
3. Fallback order if YU12 is unavailable on a distro build: NV12, then YUYV.
   Log the fallback and show it in diagnostics; do not hide it.
4. Set BT.709 limited-range colorimetry in `S_FMT`; most consumers ignore it,
   but the ones that read it should get the truth.
5. The app opens the sink **before** requesting the stream and closes it
   after stopping the stream. A resolution change stops, `S_FMT`s and
   restarts the sink.
6. Module loading/persistence is a privileged setup action through polkit.
   The app never asks for or stores a password. The packaged helper writes
   `/etc/modprobe.d/phonecam.conf` and `/etc/modules-load.d/phonecam.conf`.
7. The user must be in the `video` group. The app detects this and says so;
   it does not try to change group membership silently.

## Consequences

- The app remains a normal userspace process; no kernel driver of its own.
- The virtual camera exists only while the module is loaded. Packaging depends
  on `v4l2loopback-dkms` (or a distro equivalent).
- A module reload fails if another app is using it; the app reports "busy" and
  never forces a reload.
- The video is raw YUV over the loopback; bandwidth is local memory, not a
  concern at 1080p30.
- A future PipeWire camera backend can be added behind the same `VideoSink`
  seam without changing the media core.

## Alternatives rejected

- **PipeWire only**: not a V4L2 device; consumer support is not universal yet.
- **OBS dependency**: not self-contained.
- **`akvcam`**: less packaged; no advantage over v4l2loopback for this use.
- **Writing compressed H.264 to the loopback**: some consumers support it,
  many do not; raw YUV is the compatible baseline.
