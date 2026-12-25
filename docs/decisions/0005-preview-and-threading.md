# ADR 0005 — Preview texture and threading

Status: accepted, 2026-11-24; the texture API is a measured decision point.

## Context

The desktop needs to show a live preview while the full-resolution frames go
to the virtual camera. `vk_canvas` provides:

- `Renderer::create_texture(rgba, w, h, mips, fmt)` — a one-shot upload,
  documented as **not** meant for video-rate use. It allocates an image,
  staging buffer, command buffer and descriptor set per call; destruction is
  deferred until the frame fence.
- `Renderer::destroy_texture(handle)` — unlinks; real destruction is deferred.
- `Renderer::update_external_frame(void* handle, release_cb)` — on Android it
  imports an `AHardwareBuffer`; on desktop it is a documented no-op that
  releases the handle immediately.
- No `update_texture` or persistent streaming texture API.

The preview does not need to be full resolution. A 480x270 or 640x360 RGBA
upload is ~0.5-0.9 MB per frame, ~15-27 MB/s at 30 fps. That is not obviously
a problem, but the per-call allocations and the framework's own warning make
it a debt to measure.

## Decision

1. **MVP:** create/destroy a preview texture per frame at 480x270 or 640x360,
   `mips=false`, on the UI thread. Measure frame time and allocation churn
   with a Debug allocation counter. This is the one intentional exception to
   the "no per-frame allocation in the UI loop" rule; it must not survive
   into a release if the measurement shows cost.
2. If the preview costs **> 5% of the frame budget** or shows measurable
   allocation churn, implement a streaming texture path in `vk_canvas`:
   `create_streaming_texture(w, h)` and
   `update_texture(handle, rgba, w, h)` with a persistent staging ring and a
   cached command buffer. Prefer upstreaming to `Vk_Canvas_Lb_LAW` and pinning
   the new commit; if that is not possible, carry a patch under
   `patches/vk_canvas/`.
3. The media pipeline uses a **latest-frame handoff**, not an unbounded queue:
   - Decoder -> one mutex-protected `AVFrame` slot; a new frame overwrites an
     unconsumed one.
   - Transform -> sink buffer -> preview RGBA buffer; the UI copies the latest
     preview buffer and skips a frame if it is still busy.
   - The sink write happens before the preview publish, and never holds the
     preview mutex.
4. The UI thread never waits on the decoder, network or sink. The decoder
   never waits on the UI.
5. On Android, use the framework's HWB path
   (`Renderer::update_camera_frame`) for preview; do not convert camera frames
   to RGBA in app code.

## Consequences

- Phase 3 can ship a preview without a framework change, but the cost is
  measured and recorded.
- A slow UI causes dropped preview frames, not a latency increase in the
  virtual-camera path.
- The sink and the preview consume the same transformed frame, so they cannot
  disagree about orientation.
- If the streaming API is added, it benefits every future video consumer of
  `vk_canvas`, not just this app.

## Alternatives rejected

- **Always add `update_texture` before measuring**: more work in Phase 1/3 and
  no evidence it is needed; the framework's own warning is a hypothesis to
  test, not a benchmark.
- **Use `update_external_frame` on desktop**: the desktop path is a no-op; a
  proper VkImage import is a larger framework feature (hardware decode,
  external memory) and is not required for a CPU-decoded preview.
- **Draw the preview outside `vk_canvas`** (GTK/GL window): duplicates the UI
  stack and breaks the single-window model.
- **Queue every preview frame**: adds latency and memory for no benefit; the
  preview is allowed to drop frames.
