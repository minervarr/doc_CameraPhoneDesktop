# ADR 0007 — Windows virtual camera (OPEN)

Status: **open**, Phase 6 decision gate. Do not implement until the spike is
measured.

## Context

Linux has `v4l2loopback`. Windows does not have one universal user-mode
virtual-camera API that every consumer sees.

Candidates:

1. **Media Foundation virtual camera** (`MFCreateVirtualCamera`, Windows 11):
   - User-mode, no kernel driver.
   - Modern API; intended for exactly this.
   - Requires Windows 11; may require packaging identity or a registered media
     source; consumer support must be measured (OBS, Teams, Zoom, Chrome,
     Windows Camera).
2. **DirectShow source filter**:
   - User-mode COM; works on Windows 10.
   - Only DirectShow consumers see it; many modern apps use Media Foundation.
   - Registration needs admin (or per-user COM registration) and a clean
     uninstall.
3. **OBS Virtual Camera**:
   - Proven and widely recognized.
   - Requires OBS installed and its virtual-camera component; not
     self-contained.
4. **Kernel-mode driver** (e.g. a signed frame-source driver):
   - Works broadly, but driver signing, WHQL/maintenance and a security
     surface are a large cost. Avoid unless both user-mode paths fail.
5. **No Windows virtual camera in v1.0**:
   - Ship the Windows app as a preview/decoder only and document the gap.
   - Honest, but not the product the user asked for.

## Decision

**Not made yet.** Phase 6 runs a time-boxed spike and writes the result here.

The spike must answer, with evidence:

- Which Windows versions are in scope (11 only, or 10 too).
- Which API the app can register without a kernel driver.
- Which consumers actually open the camera: OBS, Windows Camera, Teams, Zoom,
  Chrome `getUserMedia`.
- What the installer must do (elevation, registration, per-user vs machine).
- What uninstall leaves behind.
- The failure mode when the camera is already in use.

## Provisional preference

Media Foundation virtual camera **if** it works on a clean Windows 11 VM with
at least OBS and one browser, and the installer can register it without a
kernel driver. Otherwise DirectShow source filter for Windows 10 compatibility,
with a documented consumer list. OBS Virtual Camera is a fallback, not the
primary path.

## Consequences

- Windows work cannot start before the spike, but the media core and UI are
  portable and can be tested on Windows before the virtual camera exists.
- If only Media Foundation works, Windows 10 is explicitly unsupported for the
  virtual camera (the decoder/preview may still work).
- If a kernel driver is required, the project needs a separate decision about
  signing and maintenance; do not slip into it by accident.

## Alternatives rejected for now

- **Assume DirectShow is enough**: many modern consumers use Media Foundation;
  the spike must measure, not assume.
- **Depend on OBS**: not self-contained.
- **Write a kernel driver first**: highest cost, highest risk; user-mode
  first.
