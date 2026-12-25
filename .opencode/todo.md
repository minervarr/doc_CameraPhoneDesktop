# TODO — PhoneCam

Status: Phase 0 done; Phase 1A (self-contained Android shell) next. Full checklist: `docs/TASKS.md`.

## M0 — Documentation and handoff | completed 2026-11-24

- [x] T0.1 README, ROADMAP, ARCHITECTURE, AGENTS
- [x] T0.2 Protocol spec
- [x] T0.3 Platform, testing, reuse, UI, bootstrap, tasks
- [x] T0.4 Decision records 0001–0009
- [x] T0.5 `.opencode` handoff state
- [x] T0.6 LICENSE + .gitignore
- [x] T0.7 `cmake/PhoneCamSlangc.cmake` + `cmake/PhoneCamFonts.cmake`
- [x] T0.8 Build/bootstrap helper scripts (validation happens in Phase 1)
- [x] T0.9 Analyze `camera_without_blood`; keep as optional post-v1 submodule
- [x] T0.10 Decide direct path: self-contained C++ Camera2 NDK + MediaCodec NDK

## M1A — Phase 1A: self-contained Android shell | next

### T1A.1 Framework init
- [ ] S1A.1.1 Add `framework/vk_canvas` at `6292ece...`
- [ ] S1A.1.2 Add `assets/fonts` at `0bb1f80...`
- [ ] S1A.1.3 Init only those submodules; camera recorder optional/unbuilt
- [ ] S1A.1.4 Vendor `nlohmann/json` 3.11.3 + sha256
- [ ] S1A.1.5 Confirm no ONNX/ncnn/audio/archive/sqlite/soxr/libjpeg

### T1A.2 Android Gradle project
- [ ] S1A.2.1 `android/` project AGP 9.2 / Gradle 9.5 / compile+target 36 / min 26 / NDK 29
- [ ] S1A.2.2 Manifest NativeActivity + lib `phonecam_android` + camera/net/wake
- [ ] S1A.2.3 No Java service/UI; no RECORD_AUDIO/storage
- [ ] S1A.2.4 `main.cc` + `AndroidHost(state,nullptr,nullptr,false)`
- [ ] S1A.2.5 `merge*Assets` depends on `buildCMake*`; `-u ANativeActivity_onCreate`

### T1A.3 Native CMake
- [ ] S1A.3.1 vk_canvas core + app_shell + native glue
- [ ] S1A.3.2 shaders/fonts assets
- [ ] S1A.3.3 sources: app, camera, encoder, streamer, android_platform, protocol
- [ ] S1A.3.4 link app_shell/app_shell_android/vk_canvas_core/android/log/vulkan/camera2ndk/mediandk
- [ ] S1A.3.5 no camera_without_blood/ONNX/ncnn/matroska/FLAC/ISP/audio

### T1A.4 Preview + permission
- [ ] S1A.4.1 ACameraManager/AImageReader PRIVATE + GPU sampled
- [ ] S1A.4.2 capture session preview reader
- [ ] S1A.4.3 HWB -> `Renderer::update_camera_frame`, release once
- [ ] S1A.4.4 runtime permission JNI + poll
- [ ] S1A.4.5 foreground-only lifecycle + keep screen awake

### T1A.5 UI + build
- [ ] S1A.5.1 preview/status/IP/port/pairing/Start-Stop UI
- [ ] S1A.5.2 `scripts/android/build.sh` targets `android/`
- [ ] S1A.5.3 APK builds/installs; preview visible; assets present
- [ ] S1A.5.4 APK sanity: no ONNX/ncnn/matroska/FLAC/camera recorder
- [ ] S1A.5.5 record commands/size/logcat/screenshot

**Gate:** self-contained APK shows live Camera2 preview; no recorder dependency.

## M1B — Phase 1B: desktop shell | next

### T1B.1 CMake/assets
- [ ] S1B.1.1 Root CMake + Vulkan/Threads/FFmpeg find
- [ ] S1B.1.2 Shaders (all lists) + copy next to exe
- [ ] S1B.1.3 `APP_SHELL_*` before add_subdirectory
- [ ] S1B.1.4 Fonts allowlist copy

### T1B.2 Core + shell
- [ ] S1B.2.1 `phonecam_core`, log/settings/version
- [ ] S1B.2.2 `settings_test`
- [ ] S1B.2.3 `desktop_main.cc` / `PhoneCamApp : FrameInputView`
- [ ] S1B.2.4 Empty screen + status + `--version/--help/--log-level`
- [ ] S1B.2.5 Surface lost/recreated/shutdown

### T1B.3 Scripts/evidence
- [ ] S1B.3.1 `scripts/linux/build.sh` + `run.sh`
- [ ] S1B.3.2 Update `.opencode/status.md`
- [ ] S1B.3.3 Update `ROADMAP.md` + `docs/TASKS.md`

**Gate:** desktop window opens on Wayland; no dirty submodules.

## M2 — Phase 2: protocol | pending M1A/M1B
## M3 — Phase 3: media vertical slice | pending M2
## M4 — Phase 4: Linux virtual camera | pending M3
## M5 — Phase 5: USB transport | pending M4
## M6 — Phase 6: Windows desktop | pending M4 (spike after media core freezes)
## M7 — Phase 7: v1.0 polish | pending M6
## M8 — Phase 8: optional RAW/high-quality track | deferred

## Open decisions

- [ ] Windows virtual camera: Media Foundation vs DirectShow (ADR 0007).
- [ ] Post-v1 RAW/high-quality track: when/if to start `camera_without_blood` changes; not a v1 decision.
- [ ] AOA go/no-go (ADR 0002).
- [ ] TLS timing (ADR 0002 / Phase 7).
- [ ] Streaming texture API: measure, then upstream or patch (ADR 0005).
- [ ] Android background streaming: deferred Java foreground service; not v1.
