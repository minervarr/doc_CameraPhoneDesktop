# ADR 0003 — Codec and decoder

Status: accepted, 2026-11-24.

## Context

The app needs a low-latency video codec that every modern phone can encode in
hardware and the desktop can decode in software (and later hardware).

Candidates:

- **H.264/AVC**: universal MediaCodec encoder support, hardware decode nearly
  everywhere, FFmpeg software decode is mature. Baseline/main profiles are
  safe. Patent licensing is a distribution concern but not a technical one.
- **HEVC/H.265**: better quality per bit, but encoder/decoder support and
  licensing are less uniform; some devices lack an encoder or a low-latency
  mode.
- **VP8/VP9/AV1**: good royalty-free options, but hardware encoding on phones
  is inconsistent and MediaCodec support varies; not the compatibility
  baseline for a webcam.
- **MJPEG**: simple, but large bandwidth and worse quality per bit at 1080p;
  no hardware encode advantage that matters here.
- **Raw/NV12 over the network**: uncompressed 1080p30 is ~1.5 Gbps; not
  viable over Wi-Fi.

## Decision

1. **Webcam v1: H.264 only**, encoded by **MediaCodec NDK** (`AMediaCodec`,
   surface input) and decoded by FFmpeg `libavcodec` on desktop. No Java
   encoder. The later `camera_without_blood` RAW/HEVC track is separate.
2. Encoder configuration: baseline or main profile, **no B-frames**, 1 s
   I-frame interval, CBR where supported, low-latency mode where supported,
   SDR BT.709 limited for the webcam.
3. Desktop decoder: one decode thread (or slice threading if measured), low
   delay, no frame threading. The latest decoded frame replaces the previous
   one.
4. Send SPS/PPS out-of-band in a `config` packet; tolerate them in-band in a
   keyframe. The frame header declares Annex B vs AVCC.
5. Do not add HEVC to the webcam protocol until the H.264 path is stable and a
   device matrix proves it. The protocol reserves `codec:"hevc"` for later.

## Consequences

- The app works on the widest range of phones and desktops.
- Bandwidth at 1080p30 is roughly 4-12 Mbps for a good webcam image; the UI
  exposes a bitrate control.
- Software decode at 1080p30 is the baseline; hardware decode is a later
  optimization (VAAPI/D3D11VA) and must not change the output contract.
- H.264 patent licensing must be reviewed before distributing binaries. This
  is separate from the open-source license of the code; see ADR 0006.

## Alternatives rejected

- **HEVC first**: better compression, worse compatibility and a harder
  licensing story.
- **VP9/AV1**: no reliable low-latency hardware encoder on the phone range we
  target.
- **MJPEG**: bandwidth and quality.
- **Raw frames**: bandwidth.
- **FFmpeg's `libx264` encoder on the phone**: no; MediaCodec is the hardware
  path and the only sane battery choice.
