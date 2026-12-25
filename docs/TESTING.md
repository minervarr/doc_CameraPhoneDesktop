# Testing

Status: canonical plan, 2026-11-24. A phase is not done because it compiles.
Use the acceptance criteria in `ROADMAP.md` and the tests below.

The convention is the same as Matrix Player and `vk_canvas`: plain `assert()`,
no test framework, Debug-only test executables where possible. Tests that need
a GPU, a phone or a virtual camera must skip with a clear message, not fail on
a machine that cannot run them.

---

## 1. Test layers

| Layer | Runs on | Requires | What it proves |
|---|---|---|---|
| Unit | any desktop | C++17 | Protocol, settings, YUV math, framing, error paths. |
| Integration (no phone) | Linux desktop | FFmpeg, optional v4l2loopback | Decoder, sink, CLI harness, reconnection. |
| Device | real phone + desktop | Android device, Wi-Fi or adb | Camera, encoder, transport, latency. |
| UI capture | Linux desktop | Vulkan, headless surface | Deterministic screenshots for layout changes. |
| Manual acceptance | real hardware | phone + consumer app | The product actually works. |

---

## 2. Unit tests

Add these as soon as the corresponding code exists. Keep them fast and
fixture-free unless a fixture is the point.

### 2.1 Protocol (`protocol_test`)

- Frame header round-trip for every type.
- Reject bad magic, bad version, unknown type, oversized payload.
- Control JSON round-trip for every message in `docs/PROTOCOL.md`.
- Unknown JSON fields are ignored; missing required fields produce a readable
  error.
- `size` larger than the type's limit is rejected before allocation.
- Truncated frame at every header offset produces a clean "need more data",
  not a crash.
- Sequence wrap at `2^32` (unit-level arithmetic).
- PTS rebasing: first frame is 0; discontinuity is flagged.

### 2.2 YUV transform (`transform_test`)

- A 4x2 (or 8x4) luma plane with distinct values; chroma planes with distinct
  values.
- Rotation 0/90/180/270, mirror on/off, flip on/off, all 8 dihedral
  combinations.
- Compare to an independently written reference (index arithmetic, not a
  second copy of the implementation).
- Odd dimensions where the format allows; 4:2:0 requires even dimensions, so
  test the rejection path.
- Stride != width (padded rows) is handled.
- No reads outside the source buffer (run under ASan).

### 2.3 Settings (`settings_test`)

- Defaults round-trip.
- Unknown keys are preserved or ignored consistently; pick one and test it.
- Corrupt JSON falls back to defaults and reports a warning.
- Atomic save (write temp + rename) leaves the old file intact on failure.
- Path is `stateDir()/phonecam-settings.json`, not the executable directory.

### 2.4 Discovery (`discovery_test`)

- Parse a valid offer; reject oversized, wrong magic, wrong version.
- Ignore its own broadcast; deduplicate offers by name/IP.
- Manual `host:port` parsing (IPv4, hostname, optional port).
- No allocation from an attacker-controlled length.

### 2.5 Framing/queue (`frame_queue_test`)

- Bounded queue drops the oldest non-key frame first.
- Never drops a keyframe while a non-key frame is present.
- Queue depth never exceeds the configured bound.
- Thread-safe handoff under a producer/consumer stress test (two threads,
  10k iterations, no data race under TSan if available).

### 2.6 Media helpers (`h264_helpers_test`)

- Annex B start-code detection (3- and 4-byte forms).
- AVCC length-prefixed detection.
- SPS/PPS extraction from a known blob.
- Keyframe flag propagation.
- Reject a frame with a declared size larger than the buffer.

### 2.7 Decoder (`decoder_test`, integration)

- Generate a short H.264 file with `ffmpeg` `testsrc2`:
  `-c:v libx264 -profile:v baseline -pix_fmt yuv420p -g 30 -t 2`.
- Decode through `H264Decoder`; assert dimensions, frame count and that the
  first frame is a keyframe.
- Compare a luma checksum to `ffmpeg -f rawvideo -pix_fmt yuv420p` output.
- If `ffmpeg` is absent, skip with exit code 77 and print why.
- Feed a corrupted packet in the middle; assert the decoder returns an error,
  recovers on the next keyframe, and does not crash.
- Feed SPS/PPS out-of-band and in-band; both must work.

### 2.8 V4L2 sink (`v4l2_sink_test`, integration, optional)

- Enumerate devices; if none has the loopback driver, skip with 77.
- Open a loopback device, negotiate YU12, write 30 synthetic frames, close.
- Assert no ioctl returns an unexpected error.
- Assert the device can be opened again after close.
- Do not require a specific `/dev/videoN`; find it by card label.
- Run with `v4l2loopback` loaded but no consumer; the writer must not hang.

### 2.9 UI logic (`ui_state_test`)

- State machine transitions: Idle -> Discovering -> Connecting -> Pairing ->
  Paired -> Starting -> Streaming -> Stopped.
- Error transitions return to the right state.
- A user-initiated stop disables auto-reconnect; a network drop enables it.
- Settings changes while streaming send `stream.update`, not `stream.start`.
- No UI state depends on a pointer address or a timer value that changes
  every frame.

---

## 3. Integration tests without a phone

### 3.1 Loopback harness

`tools/phonecam_cli` is the test double:

```bash
# Terminal 1: fake phone that sends a known H.264 file as framed media
./build/linux_debug/tools/phonecam_cli --listen --video test.h264 --loop

# Terminal 2: fake desktop that decodes and prints stats
./build/linux_debug/tools/phonecam_cli --connect 127.0.0.1 --decode --stats
```

Assertions:

- Handshake completes with a valid token.
- The decoder reports the expected frame count and dimensions.
- A deliberate wrong token fails with `auth.bad_token`.
- Killing the sender causes a clean "disconnected" within the heartbeat
  timeout.
- Reconnecting works without restarting the receiver.
- A corrupted frame does not kill the decoder; it requests a keyframe.

### 3.2 End-to-end decode -> V4L2

If `v4l2loopback` is available:

```bash
./build/linux_debug/tools/phonecam_cli \
    --listen --video test.h264 --loop --sink /dev/video10
```

Then `ffmpeg -f v4l2 -i /dev/video10 -frames:v 1 /tmp/frame.png` and check the
image is not black and has the expected dimensions. Skip when no loopback
device exists.

### 3.3 CLI protocol conformance

- `--listen --verbose` prints each frame type and size.
- A pcap-style log (`--log-frames`) can be diffed against the examples in
  `docs/PROTOCOL.md`.
- The CLI must not be shipped in Release on Linux; build it in Debug and in a
  developer Release option.

---

## 4. Device tests

Use the self-contained `android/` APK for webcam tests. The
`camera_without_blood` recorder is a separate post-v1 project and is not part of
the v1 build.

Record each run in a table at the bottom of this file. A result without the
phone model, Android version, desktop GPU and connection type is not evidence.

### 4.1 Camera and encoder smoke

1. Install the APK.
2. Launch; grant camera permission.
3. Confirm the preview is live and upright.
4. Start the server; confirm the IP, port and code are shown.
5. Connect from the desktop; press Start.
6. Confirm the preview on the desktop matches the phone (orientation, mirror,
   flip).
7. Change facing, resolution, fps and bitrate while streaming; confirm the
   actual values in the stats and a brief, explicit reconfiguration.
8. Stop; confirm the camera is released (another camera app can open it).

### 4.2 Lifecycle

- Home button / app switch: v1 stops capture and the stream; the desktop
  reports disconnected. (Background streaming is deferred.)
- Return: preview/UI resumes; streaming does not restart by itself if it was
  stopped.
- Screen off: v1 stops streaming (foreground only). Confirm the desktop reports
  it and the camera is released.
- If the service is killed/stopped: the stream stops and the desktop reports it.
- Rotate the phone: preview and UI adapt; the encoded stream orientation does
  not silently change.
- Incoming call: Android may take the camera; the app must stop/recover and
  report it. Do not pretend the stream survived if it did not.
- Do not test only on an emulator. The emulator's synthetic camera proves the
  pipeline, not the hardware encoder.

### 4.3 Transport

- Wi-Fi on the same subnet: discovery, manual IP, and a network with client
  isolation (expected failure with a readable message).
- USB via `adb forward`: authorized device, unauthorized device, no device,
  two devices.
- Pull the cable / disable Wi-Fi: both sides recover or report within the
  heartbeat timeout.
- Reconnect after the phone app restarts: the desktop finds it again.

### 4.4 Virtual camera consumers (Linux)

For each, confirm the device appears, the image is live and the orientation
matches the preview:

- OBS Studio (Video Capture Device, `/dev/videoN`, YU12).
- Chrome `getUserMedia` (`chrome://settings/content/camera`).
- Firefox `getUserMedia`.
- Zoom (if installed).
- `ffplay -f v4l2 /dev/video10`.
- A second PhoneCam desktop instance must not steal the device; it should
  report "busy".

### 4.5 Windows consumers (Phase 6)

- Windows Camera app.
- OBS.
- Teams or Zoom.
- Chrome `getUserMedia`.
- Install/uninstall/reinstall; confirm the camera device is removed and
  recreated.

---

## 5. Performance tests

Every number in a phase report includes the machine, the phone, the resolution,
the fps, the transport and the measurement method.

### 5.1 Latency (glass-to-glass)

Method:

1. Display a millisecond clock on the phone (a simple app or a test pattern
   generated by the phone app in debug mode).
2. Capture the desktop screen showing the same clock through the virtual
   camera (or photograph both screens with one camera).
3. Compute the difference over 100 samples; report p50 and p95.

Targets:

| Transport | p50 | p95 |
|---|---|---|
| USB / ADB | <= 150 ms | <= 250 ms |
| Wi-Fi 5 GHz, same room | <= 250 ms | <= 400 ms |

If the target is missed, the report names the largest contributor (camera,
encoder, network, decoder, sink) and the evidence.

### 5.2 Frame rate and drops

- Run 10 minutes at 1080p30.
- Record encoded frames, decoded frames, sink writes, dropped frames and queue
  depth once per second.
- Acceptance: >= 95% of the requested fps over the run; no unbounded queue
  growth; dropped frames explained by a logged event.
- Repeat at 720p30 on a mid-range phone.

### 5.3 CPU and memory

Desktop:

```bash
pid=$(pgrep -f phonecam-desktop)
grep VmRSS /proc/$pid/status
top -H -p $pid
```

- Target: decode <= 8 ms/frame at 1080p30 on one core (i7-11800H reference).
- Target: UI thread <= 10% of one core while idle/paired; not busy-spinning.
- Target: RSS <= 300 MB.

Android:

```bash
adb shell dumpsys meminfo io.nerio.phonecam
adb shell top -H -p $(adb shell pidof io.nerio.phonecam)
```

- Target: RSS <= 200 MB.
- Target: no thermal throttling in 10 minutes at 720p30; report the device's
  thermal status.

### 5.4 Allocation

- Add a Debug-only allocation counter to the desktop frame loop.
- Acceptance: zero allocations per frame in steady state on the UI thread.
- Media threads may allocate during setup; steady-state per-frame allocation
  must be bounded and documented.

### 5.5 Recovery

- Decoder corrupt packet: recovery within one keyframe interval.
- Socket drop: reconnect within 5 s after the phone returns.
- Surface loss/recreate on Android: preview returns without restarting the
  whole app.
- v4l2loopback device busy: the app reports it and does not crash or spin.

---

## 6. UI capture (optional but recommended)

`vk_canvas` has a headless capture path (`core/gpu/headless.hh`,
`core/capture/`). Use it for deterministic screenshots of UI states:

- Idle / no phone.
- Discovering.
- Pairing (wrong code).
- Paired.
- Streaming (with a synthetic preview frame, not a live device).
- Error (virtual camera missing).
- Settings scrolled to the bottom.

Gate the capture target on `CMAKE_BUILD_TYPE STREQUAL "Debug"`. The capture
must synthesize states; it must not open a camera or a network socket.

---

## 7. Release checklist

Before tagging v1.0:

- [ ] Clean clone builds on Linux with documented prerequisites.
- [ ] Android `android/` APK builds for arm64-v8a with no
      `camera_without_blood`/ONNX/ncnn/matroska/FLAC dependency and installs on
      a real phone.
- [ ] Unit and integration tests pass; device tests recorded.
- [ ] 60-minute soak at 1080p30 with no leak, crash or unbounded queue.
- [ ] OBS/Chrome/Zoom see the virtual camera; orientation matches preview.
- [ ] Setup works on a machine that has never installed `v4l2loopback`.
- [ ] Uninstall leaves no module config, desktop file, polkit action or
      virtual camera device.
- [ ] License audit and third-party notices complete.
- [ ] No pairing code, device serial or signing password in the tree or logs.
- [ ] README/ROADMAP/ARCHITECTURE/PROTOCOL reflect the shipped behavior.
- [ ] `.opencode/status.md` lists the artifacts and their checksums.

---

## 8. Device test log

Fill this in as tests are run. Do not delete old rows; they are the history.

| Date | Phase | Phone / Android | Desktop / GPU | Transport | Resolution / fps | Result | Notes |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
