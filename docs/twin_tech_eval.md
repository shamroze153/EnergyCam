# 3D twin: five libraries evaluated against measurements (14 Dec 2026)

Shamroze asked (14 Dec) to evaluate and integrate Blender MCP, React Three Fiber, Rapier,
three-mesh-bvh and glTF Transform, keeping COLMAP + Brush for reconstruction, and to add only what
gives a measurable benefit, without rebuilding the app. This note is the measurement and the
decision. Nothing was installed and no 3D code was changed for it.

## What the 3D is today

* `twin_rooms.js` (5,268 lines, 421 KB): plain three.js **r160** from jsDelivr (pinned in
  `twin_real.IMPORTS`, import map), no React, no bundler, no npm. It is written into a Streamlit
  component by `twin_rooms.page()`; the plan comes from `twin_plan.yaml` (camera-built, fixed IDs).
* Geometry is generated in code (boxes, extrusions, instanced chairs), not loaded from GLB files.
  Assets: 31 WebP textures (3.0 MB, 512-px versions for phones) and the MakeHuman figures as
  `static/humans/figures.bin` (2.4 MB) / `figures_hd.bin` (3.2 MB). No .glb or .gltf in the app.
* Live data: `twin_watch.live_view` puts counts on `window.parent.__twinLive` every 20 s;
  `applyLive` moves only the changed rooms' figures, AC glows, chips and panel (no scene rebuild).
* Picking: one `THREE.Raycaster` against a filtered `picks` list (rooms, ACs, genset).
* Walking: a 2D collision of its own (walls as segments, obstacles as boxes, stairs as flights).

## Baseline (laptop: Iris Xe via Edge/ANGLE D3D11, headed, local preview server)

| | Desktop 1600x900 | Phone-sized 390x844 @3x (emulated) |
|---|---|---|
| Ready (page load to first frames) | 3.8 s | 4.5 s |
| Transferred | 7.6 MB, 29 requests | 3.4 MB, 27 requests |
| Page HTML (code + plan inline) | 2.1 MB | 2.1 MB |
| Meshes / triangles | 689 / 165,819 | 689 / 150,415 |
| Geometries / materials / textures | 550 / 214 / 128 | 550 / 214 / 110 |
| FPS, orbit view (vsync cap 60) | 60.1, p95 frame 19.1 ms | 60.0, p95 18.3 ms |
| FPS, walking | 59.0, p95 19.8 ms | 60.1, p95 19.0 ms |
| Draw calls a frame, orbit / walk | 730 / 155 | 741 / 128 |
| JS heap | 40 MB, 84 MB after walking | 42 MB, 85 MB |
| 300 raycasts against the WHOLE scene | mean 0.7 ms (orbit), 2.0 ms (walk), max 22.5 ms | 0.58 / 0.7 ms |

The phone row is the laptop emulating a phone's screen, not a phone: real phones have weaker GPUs,
and 730 draw calls is the number most likely to hurt there. Not measured on a real phone.
(24 Dec 2026: the still pieces are joined now, 145 to 330 draws a frame in every view from outside or above;
`docs/twin_3d.md`, "How it is drawn".)

## Decisions

| Library | Benefit today, measured | Decision |
|---|---|---|
| **React Three Fiber** | None. Needs React + a bundler + Node inside a Streamlit page and a rewrite of 5,268 lines; live updates are already per-room. | **Not adopted.** It would be the rebuild Shamroze ruled out. |
| **three-mesh-bvh** | None now: a raycast against everything takes ~1-2 ms; clicks test a short list. | **Later**, when a reconstructed scan mesh (one mesh of 100k+ triangles) is added: then raycasts and walking on it need a BVH. |
| **glTF Transform** | None now: no GLB in the app; textures are already WebP with 512-px phone copies. | **Later**, for reconstructed meshes (Meshopt geometry, KTX2/WebP textures). Needs Node.js on the laptop (a download: ask first). |
| **Blender MCP** | Not for the app itself: the 3D is generated from the plan in code, not a Blender scene. Useful only to model furniture / fixtures as GLB. | **Later and without MCP**: scripted Blender (`blender -b --python`) is repeatable and needs no change to the Claude app's settings. Blender (~350 MB, free) is not on the laptop: a download to ask for. |
| **Rapier** (current official TS packages) | The one real, seen problem: figures pass through walls (Shamroze, 14 Dec film; the cafe walls' collision was taken out the same day). | **Candidate.** First count wall crossings in scripted walks and drills with today's collision; then a Rapier character controller behind a flag on one floor, compared on the same walks and on load size (WASM). Kept only if it removes the crossings without slowing the phone view. |

Not one of the five libraries; the same measurements point to it instead: **730 draw calls a
frame in orbit view**. Merging static meshes that share a material (`BatchedMesh` or merged
geometry) is the measurable win for phones, with no new library.

## Order

1. The reception splat test (COLMAP + Brush on the laptop, docs/recon.md).
2. Wall-crossing count, then the Rapier prototype on one floor.
3. Static-mesh merging for draw calls; re-run this benchmark (scratchpad script `bench3d.py`
   to be moved into `walk_tools/` with the first change).
4. BVH and glTF Transform only when the reconstructed meshes arrive.
