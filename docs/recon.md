# Photo-real 3D of 140-H: tools, hardware and plan (evaluation, 14 Dec 2026)

Shamroze asked (14 Dec) for the 3D to look like the real office, from the phone videos, photos and
cameras, with Gaussian splats for looks and the existing geometry for walking, the fire drill and
the live counts. He asked to evaluate SkySplat and Photogram3D first, and a cloud GPU.
Facts below were read on the tools' own pages on 14 Dec 2026; nothing is installed yet.

## The laptop

* Intel Core i5-1235U (10 cores), 15.6 GB RAM, Intel Iris Xe (shared memory), **no NVIDIA, no CUDA**.
* C: 15.1 GB free of 281 GB.
* Nothing for 3D reconstruction installed (no COLMAP, Brush, Blender, Node).

## The source material

* 15 phone videos, 21 min, almost all **848x474**: WhatsApp-compressed. Splats from these will be
  soft. The phone's original files (1080p/4K, sent by cable or Google Drive, not WhatsApp) would
  give much sharper results.
* 2,129 photos in `twin_scans/` (his 1st-floor set and others).
* CCTV: each camera is fixed, so it gives one viewpoint and no depth from movement. It cannot be
  reconstructed from; it is the reference for colours and placement, and for checking.

## The tools

| Tool | What it is | Fits this laptop? |
|---|---|---|
| COLMAP 4.2.1 (BSD) | camera positions from photos; global mapper built in | Yes: CPU build (122 MB), slow but fine for a few hundred frames |
| Brush 0.3.0 (Apache-2.0) | trains the splat; COLMAP or Nerfstudio input; masks folder (black = ignored) | Probably: WebGPU on "AMD/Nvidia/Intel", Iris Xe not verified; speed unknown until tried |
| SkySplat 0.5.3 (MIT, 6 Dec 2026) | Blender 5.0+ add-on driving COLMAP + Brush | See below |
| Photogram3D 0.3.15 (GPL-3.0) | Blender 5.2 add-on: COLMAP + OpenMVS mesh, optional Brush splat | See below |
| Nerfstudio | NeRF / splats | No: needs an NVIDIA card with CUDA |
| Spark 2.x (MIT) | three.js splat renderer; .ply/.spz/.splat/.sog; mixes splats with meshes | Yes: the way splats get into our 3D page |
| splat-transform (MIT) | compresses .ply to .sog/.spz for the browser | Yes, needs Node.js (not installed) |
| Unreal Engine 5 | offline renders | No: far too heavy for a browser product |

**SkySplat.** Its real strength: several videos merged into **one** COLMAP model and **one** splat
(node editor: a Frame Extract per video, Merge Frames, COLMAP with exhaustive matching, Brush).
Limits for us: it runs only inside the Blender GUI (no headless or script mode documented), so no
unattended overnight run with resume; it has no people masking; exhaustive matching grows with the
square of the frames (the docs suggest ~150 frames a video), so the whole building in one go is
not practical on a CPU; COLMAP and Blender are separate installs, Brush is bundled.

**Photogram3D.** Its real strength: a textured **mesh** (OpenMVS) and, optionally, a splat from the
same run. Limits for us: one video or one photo folder per run; several scans are joined by hand
with 3+ control points; no people masking; the Full preset needs ~27 GB free disk at peak (we have
15); tested only on NVIDIA laptops; downloads ~500 MB+ of tools at first use.

**What both show.** Both are front-ends to the same engines: COLMAP for cameras, Brush for splats
(and OpenMVS for Photogram3D's mesh). The plan below uses those engines directly from scripts, so
it can: merge several videos into one model (SkySplat's idea), mask people out of every frame
(neither add-on does), run overnight unattended and resume, and stay on this laptop.

**Decision, 14 Dec 2026 (Shamroze): free options only, and no office footage or frames uploaded to any
cloud service.** So everything runs on the laptop, and the cloud table below is kept only as a record
of what was looked at.

## Cloud GPU (prices on the providers' pages, 14 Dec 2026; not used)

| Provider | GPU | Price | Notes |
|---|---|---|---|
| Runpod | RTX 4090 | $0.34/h Community, $0.89/h Secure | per-second billing; Secure = Runpod's own data centres |
| Runpod | RTX A5000 | $0.16/h Community, $0.27/h Secure | slower, enough for splats of this size |
| Lambda | RTX A6000 | $1.09/h | no 4090/L4 listed |
| Vast.ai | various | prices not visible (JavaScript) | per-second, interruptible tier |
| Google Colab | paid plans | prices not visible without sign-in | |

Estimate (not measured): one floor (3-4 videos, ~600 frames) on a 4090 takes about an hour with
COLMAP and Brush together, about **$1 a floor on Runpod Secure Cloud**, the whole building about
$5-10. What it needs and who decides:
* an account and prepaid credit with the provider: Shamroze signs up and pays (Claude never pays or
  makes accounts);
* uploading the office frames (people already masked) to that provider's server: his decision;
  Secure Cloud, and the pod and its disk deleted after each run;
* the splats come back to the laptop and stay laptop-only like the 3D photos until he decides on
  the hosted page.

## The plan

1. `recon/select_frames.py` (done, 14 Dec): the sharpest frame of each 1/3 s, still repeats and
   motion blur dropped, people found by the loop's own detector and masked (masks/ for Brush,
   colmap_masks/ for COLMAP), a frame more than 35% people left out; resumes. Reception video:
   3,071 frames -> 243 kept, 41 with people masked, 2 dropped.
2. COLMAP on the laptop (CPU): sequential matching within a video, loop matching across videos,
   global mapper; the masks keep features off people.
3. A speed test of Brush on the laptop with the reception frames. If a floor would take more than
   a night, train it on a cloud GPU instead (step needs Shamroze's account).
4. Align each splat to the twin's plan metres from three or more known points (doorways, stair
   corners), compress with splat-transform, show with Spark in the 3D walk as a "photo-real" layer;
   the existing geometry stays for walking, collisions, the drill and the live counts.
5. Check against the photos and cameras, before/after pictures, a short walkthrough video, and a
   list of places with too little footage.

Data: everything in `twin_scans/recon/<area>/` (git-ignored; pictures of the office). Code and
this note only in git.
