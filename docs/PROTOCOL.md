# PhoneCam wire protocol — v1

Status: canonical for protocol version 1. Last updated: 2026-11-24.

This document is the contract between the Android server and the desktop
client. If the code and this document disagree, the code is wrong until this
document is deliberately revised.

---

## 1. Design rules

1. **One protocol, two transports.** Wi-Fi TCP and USB (`adb forward`) carry
   the same bytes. The transport is not part of the protocol.
2. **Control is JSON; media is binary.** Control messages are rare and must be
   inspectable. Media packets must not pay JSON overhead per frame.
3. **Every message is length-prefixed and bounded.** No parser allocates from
   an unbounded length.
4. **The phone is the server.** It listens, displays its address and pairing
   code, and accepts one client. The desktop connects.
5. **Version in the handshake.** A mismatched major version is refused with a
   readable error. Minor fields may be ignored.
6. **Little-endian for binary headers.** Both targets are little-endian today
   (x86-64, arm64). The header says so explicitly; a big-endian port would
   need a version bump or a byte-order flag.
7. **No compression, no encryption in v1.** See the security section.

---

## 2. Ports and discovery

| Purpose | Transport | Port |
|---|---|---|
| TCP control + media | TCP | 27183 |
| UDP discovery | UDP broadcast/unicast | 27184 |

The phone listens on TCP 27183 and UDP 27184. For USB, the desktop runs:

```bash
adb forward tcp:27183 tcp:27183
```

and connects to `127.0.0.1:27183`. The phone does not need a second listener.

### 2.1 UDP discovery

The desktop broadcasts a small JSON datagram to `255.255.255.255:27184` and,
when it can determine it, the subnet broadcast address. It repeats every 2 s
until it gets an offer.

Request:

```json
{"t":"discover","proto":1,"app":"phonecam-desktop"}
```

Phone reply (unicast to the sender):

```json
{
  "t":"offer",
  "proto":1,
  "name":"Pixel 8",
  "model":"Pixel 8",
  "android":"14",
  "port":27183,
  "pair":true
}
```

Rules:

- Datagrams are limited to 512 bytes. Anything larger is ignored.
- Unknown fields are ignored.
- The phone must not include its pairing code in the offer.
- If broadcast is blocked, the desktop must offer manual `host:port` entry.
  Manual entry is not a fallback for development; it is a supported path.
- A phone that is already streaming may still answer, but its offer includes
  `"busy":true`. The desktop may show it but must not connect without a
  confirmation.

---

## 3. Framing

After the TCP connection is established, every message in both directions is
a **frame**:

```text
offset  size  field        description
0       4     magic        ASCII "PCF1" (0x50 0x43 0x46 0x31)
4       1     version      protocol version, 1
5       1     type         see table
6       1     flags        bit field, see table
7       1     reserved     must be 0; receivers ignore
8       4     size         payload bytes, little-endian, 0..8 MiB
12      8     pts_us       presentation timestamp, microseconds, little-endian
20      4     seq          frame sequence, little-endian, wraps at 2^32
```

Total header: **24 bytes**.

### 3.1 Types

| Value | Name | Payload | Max size |
|---|---|---|---|
| `0x01` | `control` | UTF-8 JSON | 64 KiB |
| `0x02` | `video` | one H.264 access unit | 8 MiB |
| `0x03` | `config` | H.264 SPS/PPS, Annex B | 64 KiB |
| `0x04` | `stats` | UTF-8 JSON | 4 KiB |

Reserved for later: `0x05` audio, `0x06` cursor/pointer, `0x07` clipboard.
Receivers must reject an unknown type with `error unsupported_type` and close
the connection; silently skipping would desynchronize a stream.

### 3.2 Flags

| Bit | Name | Meaning |
|---|---|---|
| 0 | `keyframe` | This video frame is an IDR/keyframe. |
| 1 | `codec_config` | Payload is codec configuration (also implied by type `config`). |
| 2 | `discontinuity` | PTS may jump; the decoder must reset its reference state and the next keyframe is required. |
| 3 | `annexb` | Video payload uses Annex B start codes. If clear, it is AVCC (length-prefixed). |
| 4-7 | reserved | Must be 0; receivers ignore. |

The `config` packet carries `codec_config` set. The first `config` packet is
sent before the first video frame. A new `config` packet is sent whenever the
encoder's SPS/PPS change (resolution change, encoder restart).

### 3.3 Sequence and timestamps

- `seq` starts at 0 for the first media frame after `stream.started`, and
  increments for every video/config/stats frame. Control frames also use the
  same counter; gaps in `seq` are diagnostic, not fatal.
- `pts_us` is the encoder presentation timestamp, rebased so the first frame
  is 0. For control frames it may be 0.
- The client must not assume monotonic PTS across a `stream.updated`; use
  `discontinuity` when the encoder restarts.

### 3.4 Example header (hex)

A 1,024-byte keyframe with PTS 33,366 µs, sequence 7:

```text
50 43 46 31  01 02 01 00  00 04 00 00  56 82 00 00
00 00 00 00  07 00 00 00
```

(24 bytes; the payload follows.)

---

## 4. Control messages

Control frames carry one JSON object, UTF-8, no BOM, no trailing newline
required. A trailing newline is allowed and ignored.

### 4.1 Envelope

Every message has:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `t` | string | yes | Message type. |
| `id` | integer | no | Request id chosen by the sender. |
| `re` | integer | no | Id of the request this replies to. |
| `proto` | integer | handshake only | Major protocol version. |

A reply uses `re` equal to the request's `id`. A reply may also carry its own
`id` if it expects a further reply.

### 4.2 Handshake

#### `hello` (desktop -> phone)

```json
{
  "t":"hello",
  "proto":1,
  "app":"phonecam-desktop",
  "version":"0.1.0",
  "token":"123456",
  "client_id":"9f2c1e4a"
}
```

- `token` is the six-digit code shown on the phone. It is a string to preserve
  leading zeros.
- `client_id` is a random per-install id, used in logs and for remembering a
  trusted desktop later. It is not a secret.
- The desktop must not send `stream.start` before `welcome`.

#### `welcome` (phone -> desktop)

```json
{
  "t":"welcome",
  "proto":1,
  "app":"phonecam-android",
  "version":"0.1.0",
  "device":{"name":"Pixel 8","model":"Pixel 8","android":"14"},
  "session":"c3f1a2",
  "transport":"wifi",
  "cameras":[
    {"id":"0","facing":"back","sensor_rotation":90,
     "sizes":[[1920,1080,30],[1280,720,60],[640,480,30]]},
    {"id":"1","facing":"front","sensor_rotation":270,
     "sizes":[[1920,1080,30],[1280,720,30]]}
  ],
  "codecs":[
    {"name":"h264","profiles":["baseline","main"],"max_bitrate":20000000}
  ]
}
```

- `sizes` is `[width, height, max_fps]`; the actual supported range may be a
  subset. The desktop offers only advertised combinations.
- `sensor_rotation` is the camera sensor orientation in degrees, used to pick
  a default image rotation.
- `session` changes every time the server restarts. The desktop uses it to
  detect a stale connection.
- `transport` is informational (`wifi`, `usb`, `unknown`).

#### `hello.error` / `welcome.error`

Use the generic `error` message with `fatal:true`:

```json
{"t":"error","re":1,"code":"auth.bad_token","message":"Pairing code is wrong.","fatal":true}
```

The phone closes the connection after a fatal handshake error.

### 4.3 Stream control

#### `stream.start`

```json
{
  "t":"stream.start",
  "id":2,
  "camera":"0",
  "width":1920,
  "height":1080,
  "fps":30,
  "bitrate":8000000,
  "codec":"h264",
  "rotation":0,
  "mirror":false,
  "flip":false
}
```

- `camera` is an id from `welcome.cameras`.
- `rotation` is clockwise degrees: 0, 90, 180, 270. It is applied by the
  desktop after decode; the phone reports it back so both sides agree.
- `mirror` flips horizontally; `flip` flips vertically. Both may be true.
- `bitrate` is bits per second.
- `codec` is `h264` in v1.
- The phone replies with `stream.started` after the camera and encoder are
  actually running. It must not reply early.

#### `stream.started`

```json
{
  "t":"stream.started",
  "re":2,
  "camera":"0",
  "width":1920,
  "height":1080,
  "fps":30,
  "bitrate":8000000,
  "codec":"h264",
  "profile":"baseline",
  "config":"annexb",
  "rotation":0,
  "mirror":false,
  "flip":false
}
```

- These are the **actual** values. The desktop must update its UI to them.
- `config` is `annexb` or `avcc`, matching the `annexb` flag on video frames.
- If the requested resolution is unsupported, the phone chooses the closest
  advertised size and says so here. It must not silently choose something the
  desktop did not advertise.

#### `stream.update`

Same fields as `stream.start` plus an `id`. The phone may restart the encoder
and camera session. On success it replies `stream.updated` with the same
fields as `stream.started` and sends a new `config` packet before the next
video frame. On failure it replies `error` and keeps the previous stream
running if possible.

```json
{"t":"stream.update","id":3,"rotation":90,"mirror":true}
```

Fields not present are unchanged. A field set to `null` is invalid.

#### `stream.stop`

```json
{"t":"stream.stop","id":4}
```

The phone stops the encoder and camera and replies:

```json
{"t":"stream.stopped","re":4}
```

#### `stream.request_keyframe`

```json
{"t":"stream.request_keyframe","id":5}
```

The phone requests an IDR from the encoder as soon as possible. It replies
`stream.keyframe_queued` when accepted, or `error` if the encoder cannot.

### 4.4 Health

#### `ping` / `pong`

```json
{"t":"ping","ts":1764000000123}
{"t":"pong","ts":1764000000123}
```

- Either side may send `ping`.
- The receiver replies with `pong` echoing `ts`.
- Default interval: 2 s. Disconnect after 6 s without any frame from the peer
  (control, media, stats all count as liveness).

#### `stats` (phone -> desktop, type `0x04`)

Sent once per second while streaming:

```json
{
  "t":"stats",
  "ts":1764000000123,
  "fps":29.8,
  "bitrate":8123456,
  "encoded":1794,
  "dropped":2,
  "queue":1,
  "battery":87,
  "thermal":"nominal"
}
```

- `queue` is the sender's pending access units.
- `dropped` is cumulative since `stream.started`.
- `battery` and `thermal` are optional; omit rather than invent.
- The desktop displays these and logs changes.

#### `bye`

```json
{"t":"bye","reason":"user_stop"}
```

Sent before a clean close. The receiver must not treat a missing `bye` as an
error; networks drop.

### 4.5 Error

```json
{
  "t":"error",
  "re":2,
  "code":"camera.busy",
  "message":"The camera is already in use by another app.",
  "fatal":false
}
```

- `fatal:true` means the connection is closed after the message.
- `fatal:false` means the request failed but the connection stays usable.
- `message` is user-facing and must be actionable. The details log carries the
  technical cause.

Error codes:

| Code | Meaning |
|---|---|
| `proto.bad_magic` | Not a PhoneCam frame. |
| `proto.bad_version` | Major version mismatch. |
| `proto.bad_size` | Frame exceeds the limit. |
| `proto.bad_json` | Control payload is not valid JSON. |
| `proto.unknown_type` | Frame type not supported. |
| `auth.bad_token` | Pairing code is wrong. |
| `auth.required` | No token was supplied. |
| `auth.locked` | Too many wrong attempts; wait and retry. |
| `busy` | Another desktop is already streaming. |
| `camera.unavailable` | No camera, permission denied, or device error. |
| `camera.busy` | The camera is held by another app. |
| `camera.unsupported` | Requested size/fps/codec is not supported. |
| `encoder.failed` | MediaCodec configuration or runtime failure. |
| `stream.not_running` | Stop/update with no active stream. |
| `desktop.decoder_failed` | Desktop-side error reported to the phone for logging. |
| `internal` | A bug or unexpected state; details in the log. |

---

## 5. State machine

### 5.1 Desktop

```text
Idle
  └─ discover / manual IP ──► Connecting
Connecting
  ├─ TCP connected ──► Handshaking
  └─ timeout/refused ──► Error -> Idle
Handshaking
  ├─ welcome ──► Paired
  └─ fatal error ──► Error -> Idle
Paired
  ├─ stream.start ──► Starting
  └─ disconnect ──► Error -> Idle
Starting
  ├─ stream.started ──► Streaming
  └─ error ──► Paired
Streaming
  ├─ stream.update ──► Reconfiguring -> Streaming
  ├─ stream.stop ──► Paired
  └─ timeout/error ──► Error -> Idle
```

### 5.2 Phone

```text
Waiting (listening)
  ├─ client connects ──► Handshaking
  └─ code regenerated ──► Waiting
Handshaking
  ├─ valid hello ──► Ready
  └─ bad token ──► Waiting
Ready
  ├─ stream.start ──► Starting
  └─ disconnect ──► Waiting
Starting
  ├─ camera + encoder up ──► Streaming
  └─ error ──► Ready
Streaming
  ├─ stream.update ──► Reconfiguring -> Streaming
  ├─ stream.stop ──► Ready
  └─ client gone ──► Waiting
```

---

## 6. Timeouts and retry

| Event | Timeout | Action |
|---|---|---|
| TCP connect | 5 s | Error; retry with backoff if auto-reconnect is on. |
| Handshake (`hello` -> `welcome`) | 5 s | Close; error. |
| `stream.start` -> `stream.started` | 10 s | Close stream request; show device error. |
| Heartbeat | 6 s without any frame | Close; return to Idle/Waiting. |
| `stream.update` reply | 10 s | Keep old stream; show error. |
| Discovery offer | 3 s per request | Repeat; manual IP remains available. |

Reconnect policy (desktop): 250 ms, 500 ms, 1 s, 2 s, 5 s, then 5 s. Stop
retrying after a user-initiated disconnect. The phone never initiates a
connection.

---

## 7. Pairing and trust

v1 pairing:

1. Phone generates a random six-digit code at server start and after each
   successful disconnect or "Regenerate code".
2. Desktop sends the code in `hello.token`.
3. Phone compares in constant time-ish (six digits; rate-limit to five
   attempts per 60 s). On success, it accepts the client for this session.
4. The code is not stored in plain text on the desktop. The desktop may store
   `client_id` plus a "trusted" flag, but the phone still requires a code each
   session in v1.

Limits:

- Plain TCP on the LAN. Anyone who can capture traffic can read the video.
  This is documented in the UI and in the security section.
- The code is not a substitute for encryption. It prevents a random device
  from opening the camera.
- TLS with a pinned self-signed certificate is the planned upgrade. The
  protocol reserves a `secure` capability in `welcome` for it.

---

## 8. Media payload rules

- **H.264 only in v1.** `codec:"h264"`.
- **Annex B or AVCC, declared.** The `annexb` flag and `stream.started.config`
  must agree. The desktop converts if needed.
- **One access unit per video frame.** MediaCodec output buffers are access
  units; do not concatenate multiple frames into one payload.
- **SPS/PPS are sent out-of-band in `config` packets** and may also be
  prepended to keyframes if the encoder does. The decoder must tolerate both.
- **No B-frames.** The encoder is configured without them; the desktop may
  assume decode order equals presentation order for v1. If a device ignores
  this, the PTS still drives presentation; do not reorder.
- **No audio in v1.** The `0x05` type is reserved.
- **Maximum 8 MiB per payload.** An IDR at 1080p is far below this. Reject
  larger frames rather than allocating.

---

## 9. Security notes

- Bind the server to the LAN interface. For USB-only operation, binding to
  `127.0.0.1` is preferred; the app may offer a "USB only" mode that does so.
- No UPnP, no NAT traversal, no relay.
- Never log the pairing code or the full token. Log the client id and the
  device name.
- Rate-limit failed pairings. After five failures in 60 s, reply `auth.locked`
  and refuse for 60 s.
- The camera is opened only after an explicit `stream.start` from a paired
  client. The phone UI always shows a visible indicator while streaming.
- A future TLS layer must authenticate the phone (pinned certificate shown at
  pairing) and encrypt both control and media. Do not implement a custom
  cipher.

---

## 10. Compatibility

- `proto` is a major version. A v1 desktop must refuse a v2 phone with
  `proto.bad_version` and a readable message.
- New optional JSON fields are additive; receivers ignore unknown fields.
- New frame types are not additive for an old receiver; they require a major
  version bump or a capability negotiation. `welcome` may advertise
  capabilities; v1 only has `h264`.
- The frame header's `version` byte is for diagnostics; the handshake decides
  compatibility.
- The binary layout is fixed for v1. Changing it requires `magic`/`version`
  handling and a compatibility test.

---

## 11. Test vectors

### Control frame

`{"t":"ping","ts":1}` is 19 bytes of UTF-8. A control frame containing it:

```text
50 43 46 31  01 01 00 00  13 00 00 00  00 00 00 00 00 00 00 00
01 00 00 00
7b 22 74 22 3a 22 70 69 6e 67 22 2c 22 74 73 22 3a 31 7d
```

- `size` = 0x13 = 19.
- `seq` = 1.
- `type` = 1.
- `flags` = 0.

### Config frame

An Annex B SPS/PPS blob of length `N`, `type=3`, `flags=0x02`,
`seq` continuing from the previous frame. `pts_us` = 0.

### Malformed cases the receiver must reject

| Case | Expected |
|---|---|
| magic != `PCF1` | `proto.bad_magic`, close |
| version != 1 | `proto.bad_version`, close |
| size > limit for type | `proto.bad_size`, close |
| control payload not JSON | `proto.bad_json`, non-fatal if the connection is otherwise sane; log and continue |
| video payload with `size=0` | Ignore that frame, log |
| unknown type | `proto.unknown_type`, close |
| `stream.start` before `welcome` | `error` fatal, close |

---

## 12. Future extensions (not v1)

- `audio` frame type (`0x05`): AAC/Opus, same framing.
- `clipboard`/`pointer` frame types for remote control.
- TLS layer with pinned certificate and a `secure` capability.
- Multiple clients with per-client `client_id` and a camera-sharing policy.
- HEVC with `codec:"hevc"` and a capability check.
- HDR metadata: transfer function, primaries, mastering display. Do not send
  until the desktop can display and the sink can carry it.
- Adaptive bitrate control messages (`stream.bitrate`) with a measured policy.

Any extension that changes the binary header or the meaning of an existing
field needs a protocol version bump and a compatibility test.
