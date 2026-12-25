# ADR 0006 — Licensing and dependencies

Status: accepted, 2026-11-24. Re-audit before every release.

## Context

PhoneCam links AGPL-3.0 framework code (`vk_canvas`, `app_shell`), uses
platform SDKs, FFmpeg, a JSON header and fonts. Shipping binaries has
obligations that are separate from the source license.

## Decision

1. The app is **AGPL-3.0**. The `LICENSE` file is the full text. Every source
   file that is not a third-party dependency is covered by it.
2. `vk_canvas` and `app_shell` are AGPL-3.0 and are consumed as pinned
   submodules. Modifications are published under the same license (AGPL
   section 13 applies to network use; this app is local, but the license still
   applies).
3. **FFmpeg**: link a build that is LGPL-2.1-or-later for distribution. The
   Arch `ffmpeg` package may be GPL because it includes `libx264`/`libx265`;
   this app only decodes H.264, but a GPL-linked binary changes the
   distribution obligations. Use a distro package that is LGPL-compatible, or
   build FFmpeg with `--disable-gpl` and only the needed components. Record
   the exact configure line in the release notes.
4. On Linux, prefer dynamic linking to the system FFmpeg. On Windows, bundle
   the LGPL DLLs and the required notices/source offer.
5. **`nlohmann/json`**: MIT, single header, version 3.11.3. Include the MIT
   notice in the third-party notices.
6. **Fonts**: the shared `assets/fonts` submodule contains faces under their
   own licenses. Ship only the allowlist and include each face's license file.
   New Computer Modern is listed by the submodule as **OFL-1.1 / GPL-3.0**;
   verify the exact files in the submodule before shipping, and do not assume
   every face in the submodule has the same terms.
7. **The Android camera app** (`camera_without_blood`) is AGPL-3.0 and carries
   its own `THIRD_PARTY_NOTICES.md`. It is not part of v1; if the post-v1
   track uses it, its ONNX Runtime, ncnn, libFLAC, libebml/libmatroska, soxr,
   kiss_fft and libusb licenses apply to that build.
8. **`v4l2loopback`**: GPL-2.0 kernel module, a runtime dependency, not linked
   into the app. The user installs it; the package depends on it.
9. **Android NDK / Camera2 / MediaCodec**: platform SDK; comply with the NDK
   notices.
10. **Vulkan loader / Wayland / xkbcommon**: system libraries, dynamic.
11. Do not add a dependency without:
    - a version pin,
    - a license entry in `docs/REUSE.md` and this ADR,
    - a reason it cannot be replaced by a small local implementation,
    - a note on static vs dynamic linking in the shipped artifact.

## Consequences

- The source license is simple (AGPL everywhere first-party), but the binary
  distribution needs an FFmpeg license audit.
- A GPL FFmpeg build can still be used for local development; it must not be
  the shipped Windows bundle or the claimed Linux dependency without saying so.
- Fonts are data, not code, but their licenses still ship.
- H.264 patent licensing is a separate question from copyright licensing. It
  is not solved by AGPL or LGPL. Review it before distributing binaries in a
  jurisdiction where it applies; this document does not give legal advice.
- This record is an engineering checklist, not a legal opinion. A real
  distribution should have the notices reviewed by someone qualified.

## Alternatives rejected

- **Link the distro's GPL FFmpeg and call the app LGPL**: incorrect; the
  combined binary inherits the GPL obligations.
- **Use OpenH264 to avoid FFmpeg**: smaller, but a narrower decoder and a
  different integration; FFmpeg is already the reference decoder and has the
  parser/scale pieces we need. Revisit if the license audit demands it.
- **Static-link everything and ship one binary**: simpler for users, but it
  makes the license notices and the FFmpeg source offer harder to get right.
  Dynamic linking is the default on Linux; Windows gets a bundled LGPL build.
- **Ignore font licenses because they are "just data"**: not acceptable.
