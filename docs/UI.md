# UI

Status: design baseline, 2026-11-24. This describes behavior and hierarchy, not
pixel values. Implement with `vk_canvas`'s `ui::Context`, `ui::Theme`,
`ui::TypeScale` and widgets; do not hand-roll hit-testing.

The prototype's GTK panel is the behavioral reference: camera facing, rotation,
mirror, vertical flip, resolution, fps, virtual-camera setup, start/stop,
status and a details expander. Reuse the behavior; design the surface for
`vk_canvas`.

---

## 1. Principles

1. **One primary action per state.** The user should never wonder what to press
   next. Start when paired; Set Up when the virtual camera is missing; Stop
   when streaming.
2. **The preview is the truth.** Orientation, mirror and flip in the preview
   must match what the webcam consumer receives. If they cannot match, say so.
3. **No hidden streaming.** The camera preview may open when the app is in the
   foreground, but no frames are sent until the user starts a stream and a
   visible "Streaming" indicator is present. The phone always shows which
   desktop is receiving.
4. **Errors are actionable.** A short message, a Details expander with the log
   tail, and a Copy button. No bare "failed".
5. **The desktop is the control surface.** The phone is a camera and a server;
   the desktop owns the settings that affect the stream. The phone UI is for
   pairing, permission, preview and an emergency Stop.
6. **The phone UI is touch-first.** Large hit targets, no hover-only affordances,
   no reliance on a right mouse button or a keyboard.
7. **No animation for its own sake.** A state change is immediate; a spinner is
   only for a wait that is actually happening.

---

## 2. Desktop layout

```text
┌────────────────────────────────────────────────────────────────────────┐
│  PhoneCam                                         [Status pill]  [⚙]    │
├───────────────────────────────────────────────┬────────────────────────┤
│                                               │  PHONE                 │
│                                               │  Pixel 8 · Wi-Fi       │
│              PREVIEW (16:9)                   │  [Disconnect]          │
│                                               │                        │
│         (decoded stream, letterboxed)         │  CAMERA                │
│                                               │  Facing   [Front  v]   │
│                                               │  Size     [1080p  v]   │
│                                               │  FPS      [30     v]   │
│                                               │  Bitrate  [8 Mbps v]   │
│                                               │  Rotate   [0°     v]   │
│                                               │  [x] Mirror            │
│                                               │  [ ] Flip vertically   │
│                                               │                        │
│                                               │  VIRTUAL CAMERA        │
│                                               │  /dev/video10  [Set Up]│
│                                               │  Format YU12 · 1080p   │
│                                               │                        │
│                                               │  [        Start       ]│
├───────────────────────────────────────────────┴────────────────────────┤
│  ● Streaming · 1920×1080 · 30 fps · 8.0 Mbps · 12 ms      [Details ▾]  │
└────────────────────────────────────────────────────────────────────────┘
```

- The preview is the largest element and keeps 16:9. Letterbox with the
  theme's background; never stretch.
- The right panel is a fixed-width (scaled) column. On a narrow window, it
  moves below the preview or the window enforces a minimum size.
- The status bar is always visible; it is the primary feedback for state.
- The details expander grows upward and shows the last 200 log lines plus
  Copy Log / Open Log Folder.
- The settings icon opens the settings page (transport, discovery, logs,
  about). It is not a dumping ground for camera controls.

### 2.1 Controls

| Control | Values | When enabled | Behavior |
|---|---|---|---|
| Facing | Front / Back / External (from `welcome`) | Paired or Streaming | `stream.start` or `stream.update`; actual value reported back. |
| Size | Advertised sizes; default 1080p if available, else 720p | Paired or Streaming | Same. |
| FPS | Advertised fps for the size | Paired or Streaming | Same. |
| Bitrate | 2, 4, 8, 12, 16, 20 Mbps (clamped to phone max) | Paired or Streaming | Same. |
| Rotate | 0 / 90 / 180 / 270 clockwise | Paired, Streaming, or local preview | Local transform; send to phone only if the encoded stream needs it. The preview and sink use the same value. |
| Mirror | on/off | Same | Same. |
| Flip vertically | on/off | Same | Same. |
| Start / Stop | — | Start only when Paired and device ready | Explicit camera action. |
| Set Up | — | Virtual camera missing or not writable | Runs the privileged setup flow. |
| Disconnect | — | Connected | Sends `bye` and closes; disables auto-reconnect. |

Changing a setting while streaming must not show a fake instant success. The
control shows the requested value, then the actual value from
`stream.updated`/`stream.started`; if they differ, a short inline note says so.

---

## 3. Desktop states

| State | Preview | Status bar | Primary action | Secondary |
|---|---|---|---|---|
| `Idle` | Empty with camera glyph and "No phone connected" | "Searching for phones…" or "Not connected" | "Find phones" (restarts discovery) | "Add by IP" |
| `Discovering` | Same | "Looking for phones on your network…" + spinner | "Cancel" | — |
| `Connecting` | Same | "Connecting to Pixel 8…" | "Cancel" | — |
| `Pairing` | Same | "Enter the code shown on your phone" | Code field + "Pair" | "Cancel" |
| `Paired` | Empty with "Ready" and the phone name | "Paired · Camera idle" | "Start" | Disconnect, settings |
| `Starting` | Empty with spinner | "Starting camera…" | "Cancel" | — |
| `Streaming` | Live | "Streaming · 1920×1080 · 30 fps · 8.0 Mbps · 12 ms" | "Stop" | Settings, Details |
| `Reconfiguring` | Last frame, dimmed | "Applying settings…" | "Cancel" (reverts) | — |
| `Error` | Last frame or empty | Short error | Contextual (Retry / Set Up / Open Settings) | Details |

### 3.1 Pairing dialog

- Six-digit code from the phone.
- One field, large type, numeric; paste works.
- Inline error on a wrong code; do not clear the field silently.
- Rate-limit message after repeated failures: "Too many attempts. Wait 60
  seconds."
- The code is never logged and never stored in plain text.

### 3.2 Virtual camera setup

Two distinct situations, two messages:

1. **Module missing**: "Virtual camera support isn't installed." with the
   distro command and a Copy button.
2. **Module present, device not writable**: "This account can't open the
   virtual camera." with the `usermod -aG video` command and "sign in again".

The Set Up button runs a privileged helper. It must not ask for the password
inside the app; use the system polkit dialog. Show progress ("Setting up…")
and a result. If setup fails, keep the details.

### 3.3 Error presentation

Every error object has:

- `code` (from the protocol or the app)
- `message` (one sentence, user-facing)
- `details` (log tail, last 200 lines)
- `actions` (Retry, Set Up, Open Log Folder, Copy Details)

Rules:

- Do not put a raw errno or VkResult in the headline. Put it in details.
- Do not dismiss an error automatically. The user dismisses it.
- A transient network error goes to the status bar and retries; it does not
  open a modal on every retry.

---

## 4. Android layout

Portrait-first; landscape works.

```text
┌──────────────────────────────┐
│  PhoneCam            [⚙]     │
│                              │
│  ┌────────────────────────┐  │
│  │                        │  │
│  │   CAMERA PREVIEW       │  │
│  │   (full width, 4:3/16:9│  │
│  │    letterboxed)        │  │
│  │                        │  │
│  └────────────────────────┘  │
│                              │
│  ● Waiting for desktop       │
│  Wi-Fi 192.168.1.42:27183    │
│  Code  428 193   [New code]  │
│                              │
│  Camera: Back   Size: 1080p  │
│  FPS: 30        Bitrate: 8M  │
│                              │
│  [       Start streaming    ]│
│  [ Stop ]  (only while live) │
│                              │
│  Details ▾                   │
└──────────────────────────────┘
```

### 4.1 Android states

| State | Preview | Status | Primary |
|---|---|---|---|
| Permission needed | Empty, camera glyph | "Camera permission is required." | "Allow camera" (system dialog) |
| Idle | Live preview (if permission granted) | "Not streaming" | "Start server" |
| Waiting | Live preview | "Waiting for desktop · 192.168.1.42:27183" + code | "Stop server" |
| Handshaking | Live preview | "Desktop connecting…" | "Stop server" |
| Ready | Live preview | "Paired with <desktop>" | "Start streaming" |
| Streaming | Live preview | "Streaming to <desktop> · 1080p30" | "Stop streaming" |
| Error | Last frame | Short error | Contextual |

- The preview can be live in Idle/Waiting so the user can frame the shot.
  The camera is open, so the visible indicator must say so.
- "New code" regenerates the pairing code and disconnects the current client
  (with confirmation).
- The phone does not expose rotation/mirror controls in v1; the desktop owns
  them. A local preview mirror toggle is acceptable if it does not change the
  encoded stream.
- Keep the screen awake while the server is waiting or streaming.
- A visible red dot / "Streaming" label is mandatory while the camera is
  being sent to a client.

### 4.2 Touch rules

- Minimum hit target: 44dp (use `UiMetrics::space` and the type scale, not a
  hardcoded pixel).
- No hover-only state; a tap is the interaction.
- Scrolling uses the framework's touch-to-wheel translation; do not implement
  a second gesture recognizer.
- The details panel is a scrollable text area, not a fixed label that clips.

---

## 5. Typography and theme

Use `vk_canvas`'s `ui::Theme` and `ui::TypeScale`:

- Dark theme by default. A light theme is a later toggle; do not build two
  layouts.
- Type roles: caption (status details), secondary (labels), body (values),
  title (panel headers), header (app title). Do not invent sizes.
- Monospace for numbers that change (fps, bitrate, latency, resolution) so
  digits do not jitter. The framework's `RasterFont` supports a mono style;
  load a mono face if the UI has live numeric readouts.
- One accent color for the primary action and the streaming indicator. Do not
  use the accent for decoration.
- Minimum readable size comes from the font-derived floor passed to
  `computeUiMetrics`; do not hardcode 12 px.

### 5.1 Iconography

v1 draws simple icons with `Canvas` primitives (camera, play, stop, settings,
Wi-Fi, USB, warning, check). Do not ship Matrix Player's icon font. If a
custom icon font is added later, it is a separate asset with its own license
and allowlist entry.

---

## 6. Copy (English, v1)

Keep strings short and specific. Examples:

| Situation | Text |
|---|---|
| No phone | "No phone connected" |
| Searching | "Looking for phones on your network…" |
| Pairing | "Enter the 6-digit code shown on your phone." |
| Wrong code | "That code is wrong. Check the phone and try again." |
| Locked | "Too many attempts. Wait 60 seconds." |
| Starting | "Starting camera…" |
| Streaming | "Streaming · {w}×{h} · {fps} fps · {mbps} Mbps · {ms} ms" |
| Device busy | "The camera is in use by another app. Close it and try again." |
| Permission denied | "Camera permission is required. Enable it in Android Settings." |
| Module missing | "Virtual camera support isn't installed. Install v4l2loopback-dkms." |
| Not writable | "This account can't open the virtual camera. Add yourself to the video group and sign in again." |
| Device busy (V4L2) | "The virtual camera is busy. Stop the other app and try again." |
| Decoder failed | "The video decoder stopped. Reconnecting…" |
| Disconnected | "Phone disconnected. Retrying…" |
| User stop | "Stopped." |

Spanish translation is Phase 7. Keep strings in one table/file so translation
does not touch layout code.

---

## 7. Responsive rules

- Layout is recomputed every frame from the surface size; do not cache pixels
  across a resize.
- Desktop: preview and side panel. Below the minimum width, stack the panel
  under the preview and allow scrolling.
- Android: one column; the preview keeps its aspect ratio; the controls
  scroll when they do not fit.
- Safe insets: use `Host::safeInsets()` for the cutout, and
  `Host::keyboardInset()` only for the keyboard. Never add them.
- Orientation: derive from the window shape (`ui_orientation.hh`), not from a
  hardcoded "phone is portrait".
- The preview letterbox color is the theme background, not black, unless the
  theme is black.

---

## 8. Accessibility and input

- Keyboard: Tab/Shift+Tab moves focus; Enter/Space activates; Escape cancels a
  modal. The framework's `StateStore` handles focus; use it.
- Desktop text fields: the pairing code and manual IP are the only text
  inputs in v1. Android has no text input for the webcam UI. v1 has no Java
  UI, Java camera session or Java service; the runtime camera-permission JNI is
  the only Java boundary.
- Contrast: status text and labels must meet a readable contrast against the
  theme; do not use pure gray on gray.
- Do not rely on color alone for state: pair the streaming dot with the word
  "Streaming".
- Touch targets: at least 44dp; no control closer than the theme's spacing.

---

## 9. What not to do

- Do not copy the GTK panel's grid of labels and dropdowns literally. The
  information is the same; the hierarchy is not.
- Do not put camera controls in a modal. They are the main task; they belong
  on the main screen.
- Do not show a preview before there is a stream and call it "live".
- Do not animate a fake progress bar for a network operation. Show a spinner
  only while a real request is pending.
- Do not use a toast for an error that needs a fix. Use the status bar plus
  details.
- Do not use a red badge for a warning that is informational. Reserve red for
  streaming and errors.
