# ADR 0002 — Transport order and security model

Status: accepted, 2026-11-24.

## Context

The prototype depends on `scrcpy`, which embeds its own ADB client/server and
media pipeline. A proper app needs its own transport that works with the
protocol in `docs/PROTOCOL.md`.

Candidates:

1. **Wi-Fi TCP on the LAN.** Self-contained, no external tools, works on
   Android and every desktop. Latency depends on the network; some networks
   block client-to-client traffic.
2. **USB via `adb forward`.** Reuses the ADB daemon already present on a
   developer machine, maps a host port to the phone's localhost, and gives
   USB latency with almost no new code. Requires `adb` and USB debugging.
3. **Android Open Accessory (AOA).** The phone is a USB accessory and the
   desktop is the host. No adb at runtime, but Windows needs a driver/INF and
   Linux needs udev rules. More work, better end-user story.
4. **USB tethering + TCP.** Manual setup and platform-specific; rejected.
5. **WebRTC.** Overkill for a LAN/USB webcam; adds a large stack and a
   signalling model.

## Decision

1. Implement **Wi-Fi TCP first**, with UDP discovery and manual IP fallback.
2. Add **USB via `adb forward`** in Phase 5. It is the pragmatic USB path for
   development and technical users.
3. **Investigate AOA** in Phase 5 with a time-boxed prototype and a written
   go/no-go. Do not promise it in v1.0 until the driver cost is measured.
4. One protocol over all transports. The transport is not a protocol dialect.
5. v1 uses plain TCP with a per-run six-digit pairing code. It is explicitly
   **not encrypted**; the UI and docs say so. TLS with certificate pinning is
   a later security phase.

## Consequences

- Wi-Fi mode has no runtime dependency on adb or scrcpy.
- USB mode is one click only if adb is installed and the device is
  authorized; otherwise the error names the exact fix.
- AOA remains the long-term self-contained USB option, not a v1 requirement.
- The pairing code prevents casual access, not a network attacker. Do not
  claim otherwise.
- The protocol reserves a `secure` capability for a future TLS layer.

## Alternatives rejected

- **ADB only**: makes a developer tool a hard requirement and excludes normal
  users.
- **AOA first**: the Windows driver work would delay the Linux/macOS-free
  vertical slice.
- **RTP/RTSP**: standard interop is not a requirement; a custom framed stream
  is simpler and testable on both ends.
- **WebRTC**: too large for the problem; no need for NAT traversal.
- **TLS in v1**: right goal, but the certificate/pairing UX and library choice
  deserve their own phase; plain TCP is honest for a LAN tool.
