# Portable Creative Studio

**Change the set. Keep the performance.** An AI take can put an actor in a new room and shift a glance by a few pixels. Portable Creative Studio gives editors the original take as a reference, a local review with Perplexity and a choice about what to change. Built by video editor Gilberto Balderas.

| What you notice | What to open | What to check |
| --- | --- | --- |
| A blink or gesture drifts | **Performance Transfer** aligns timing and camera movement, then refines small local shifts. | Compare eyes, lips and fingers at the same frame with the loupe. |
| Motion catches every few frames | **Motion Repair** flags repeated frames and offers optical flow repair. | Keep deliberate holds. Check rebuilt frames for ghosting. |
| The image feels plastic | **Lens Lab** softens edges and adds grain. **Handheld** adds a repeatable camera move. | Compare texture, face detail and crop against the untreated shot. |

Treat one-to-one performance transfer as an editorial goal. A geometric match cannot guarantee identical acting or establish consent, rights or union compliance.

[Install on Linux](#try-it-on-linux) · [Try a sample](#try-a-sample) · [Explore the tools](#tools-and-outputs)

![Horse at frame 241 with the original, AI version, aligned result and auto crop alongside the Perplexity Local recommendation](docs/screenshots/review.png)

## Horse and HorseAI · A real edit without a matte

The AI take changes the setting. The editor needs to know whether the face and hands still line up. On a Dell GB10, **Perplexity Portable Computer Local** inspected six flagged frames and recommended the **Aligned** render for human review. The editor can jump to each marker, check the shot in motion and choose what to export.

Across 27 shots, 1,925 of 2,098 frames had enough shared measurement points to compare Adaptive Conform with Local Performance Warp. Median alignment error fell from **0.3138 to 0.2390 pixels** (23.8% lower). The remaining 173 frames were excluded from that comparison.

### Zoom in on the performance

![Magnified eye detail at frame 241 comparing Adaptive Conform on the left with Local Performance Warp on the right](docs/screenshots/loupe.png)

At **F241**, select **Aligned** and click the eyelid to open this side-by-side view. Across 18 matched points in the frame, median error fell from 0.8131 to 0.5888 pixels. Play the surrounding frames to check the blink.

A frame can improve overall while a fingertip drifts. At **F507**, median error fell across 11 matched points, yet one finger measurement rose from 1.63 to 2.20 pixels. That is a reason to inspect the hand in motion. Alignment metrics alone cannot establish performance fidelity.

## Try a sample

![Creative Studio home with the original and AI take, Start transfer, Guided demo and the tool library](docs/screenshots/home.png)

After [setup](#try-it-on-linux), choose **Guided demo → Run the built-in matte example** to explore a synthetic example without supplying footage. For the workflow shown above, use **Start transfer** with your own original and AI take. The Horse screenshots come from a local project. The clips are private.

## Start with two clips

Select **Start transfer**. Choose the original plate and the AI take. Use Browse to work in place from a mounted drive, or drop a file into each slot. Dropped files are copied to private local `runs/intake-*` folders and retained for reproducibility. Allow room for those copies and the ProRes renders. Remove a slot to change the selection. Remove intake copies manually only after you no longer need the source for the case.

**Guided demo** walks through a saved review or builds a local matte example on first use. Home shows the latest completed comparison, including private footage when present. **Recent cases** reopens completed transfers. Posters come from local previews when available, with illustrations as fallbacks. The 13 tools remain accessible through the library.

Use the timeline to jump to alerts. Orange marks regional measurements, red marks frame checks. Use the arrow keys to step and Space to play when focus is on the page. Click an aligned frame to compare native details if a matching Adaptive render exists. Drag the green task button into Perplexity Local and press Send. The panel reflects recorded tool activity. A recommendation leaves final approval with the editor.

## Local Performance Warp

On Home, select **Start transfer** to open **Local Performance Warp**. Select the plate and AI take from one folder. This workflow uses the same local MediaPipe interpreter described below. It requires no matte. For an A/B test run **Adaptive conform** first with the same pair. A matching frame map and verified Adaptive ProRes enable the comparison. If unavailable the table explicitly uses raw AI instead.

1. Keep the Adaptive timing and camera transform. Estimate small residual displacements on a regular grid with extra samples near matched performance landmarks.
2. Require local agreement, fade the correction near borders, limit it to 1.5 plate pixels, and smooth within shot boundaries. Manual frames or insufficient support retain the global solution. Resample directly from the AI source.
3. Review the two ProRes exports and the paired measurements. Pause, select Aligned and click the viewer for native Adaptive and Warp crops of the same frame. Click regression markers to inspect the largest increases. The frame map records the local peak and sample count.
4. Drag the task to Perplexity Local. Compare the signed paired changes separately from raw AI measurements. Leave final judgment to the editor.

Small geometric corrections can bend edges and cause shimmer. Regions can overlap the fitting patches, and loose clothing, occlusion, expression changes or new objects can defeat tracking. The measurements describe local alignment on matching texture. They cannot establish acting fidelity or guarantee pixel preservation.

## Adaptive conform with Performance Priority

Choose **Adaptive conform** on Home and select the original plate and the AI take in one local folder. No matte is needed. Use 16:9 progressive SDR clips, 5–6,000 frames, up to UHD. The plate sets timing. Export the aligned ProRes 422 HQ or the shot-by-shot auto crop, both picture only.

Before starting the desk, set `CREATIVE_LANDMARK_PYTHON` to an absolute path to a trusted local Python with OpenCV and MediaPipe Solutions (tested with 0.10.18 and bundled models). Alternatively save that single path in `priority-python.local` beside `go`. This optional worker uses local files. Standard Auto conform works without it.

- Local landmarks guide patch searches. Eyes and lips carry the strongest weights, followed by face and fingertips, hands, body and nearby detail. Nearby detail cannot identify a prop.
- Each shot tests the existing alignment, original geometry, translation and a smoothed similarity correction. One third of sites score candidates. Thin evidence keeps the previous alignment for review. Geometry moves the whole image. It cannot restore a changed expression or independently move limbs.
- The table compares decoded uncropped renders at shared plate positions. A previous standard result requires matching source metadata, hashes, frame mapping and a verified output hash. Otherwise the comparison uses the original AI take. Lower median distance is better. Region counts vary with visibility and match quality. These sites also inform selection, so the results describe this pair only.
- Click regression markers and review edges and gestures. Drag the case into Perplexity Local for a recommendation. The editor retains final judgment.

## Try it on Linux

Use a Linux desktop with Firefox, Zenity, FFmpeg and ffprobe in /usr/bin, Python 3.11 or later with Pillow in /usr/bin/python3, and Python venv support. FFmpeg needs H.264 including libx264rgb, VP9 and ProRes encoders. The 3D stage requires WebGL 2. On Ubuntu 24.04 the system packages include python3-pil, python3-venv, ffmpeg and zenity. Use a trusted local folder with write access. Unzip first.

    chmod +x go setup.sh check.sh modules/*/go
    ./setup.sh
    ./go desk

Setup installs OpenCV, NumPy and Pillow into a project-only environment from binary wheels. This step uses the package index unless an offline wheel directory is configured. No installer changes GPU drivers or downloads model weights. If a compatible Python already has NumPy and OpenCV, an offline alternative is:

    python3 -m venv --system-site-packages --without-pip .venv
    .venv/bin/python -B -c 'import numpy, cv2'
    ./go desk

Keep the terminal open. The service prints a private loopback URL and opens Firefox. Each finishing tool opens a separate tab. Return to the main tab to pick another output. Stop the service with Ctrl+C when no renders are active. Do not share session URLs.

## Start with Performance Transfer

1. Use **Guided demo** for a 48-frame illustrated example, or open **With matte** and choose a local folder. Assign the original plate, AI version and white-on-black subject matte. Check the proposed roles.
2. Choose **Analyze & render both versions**. Studio measures the inputs and builds two silent outputs. Play the four-way preview, step frames or jump to a flagged event.
3. Drag the green button into Perplexity Portable Computer Local and send. The agent chooses frames to inspect and recommends Locked, Protected or Hold based on recorded measurements. The recommendation returns to the page. Only the editor can release the result.
4. Export the lossless RGB MOV, the separately relit H.264 MP4, the CSV map or the JSON report. Both versions are also available in the finishing source menu. Keep the source audio separately.

For the masked RGB lock, use one short, progressive, square-pixel SDR shot at a time, 5–600 frames, 16:9, up to UHD and 1.5 billion plate pixels total. All three inputs must share native size, CFR, start at zero and have equal counts. Timing is frame-index locked. Pre-conform mismatched takes separately. Processing is local and needs disk space for a lossless intermediate.

- Frame Aligner screens full-frame registration. Subject edge matching controls a translation-only correction. A change of environment can defeat global registration. A shift requires matching evidence in at least 70% of frames. Check replicated borders and matte edges.
- Frame Fixer measures the plate and AI rendition. Only eligible periodic dips on the AI layer use CPU optical flow. Source performance samples stay untouched. Cuts and isolated dips require editor review.
- Performance Lock composites the plate wherever alpha equals 255. Studio compares those RGB pixels before encoding and verifies every decoded RGB frame against the composite. This applies to the 8-bit decoded RGB pipeline. Soft edges blend. The Protected grade intentionally changes color. Neither the browser preview nor the MP4 carries the lossless guarantee.
- Each run lives in its own local folder under runs/. The review commands are `./go CASE brief`, `./go CASE inspect FRAME ...` and `./go CASE choose locked|protected|hold "reason"`. Run `./check.sh` to reproduce the integration tests.

## Lighting demo

1. Click **Lighting demo**. Studio builds a 48-frame illustrated shot, matte, background and Night baseline on the workstation. No user footage is needed.
2. Drag the mint task to Perplexity Portable Computer in Local mode, then send. Keep external services off. A local workspace permission may be requested. The model is supplied by the desktop app.
3. The agent decides whether a measured shadow risk warrants another render. It can retain the prior look. If it requests protection, Python and FFmpeg produce a separate version and verify frame count, timing and the unchanged background before encoding.
4. Compare Locked, Night and Protected. Inspect dark detail and the moving boundary. The evidence is numerical. The agent does not certify realism.
5. Return to Studio and choose a checked export from **Finishing source**. Open Lens Lab, Motion or Stop Motion. A changed file is rejected if its digest no longer matches. The demo buttons always create a sample.

The private Cars walkthrough used separate supplied footage. Its recorded second pass on Dell Pro Precision with NVIDIA GB10 ran from brief to recommendation in 54.1 seconds, including 30.2 seconds to render and verify 86 frames. These timings exclude intake and the initial grade. The generated example is a different shot and has no predetermined result.

## Tools and outputs

| Desk | Input | Operations | Result |
| --- | --- | --- | --- |
| Performance Transfer | Plate and AI take | Adaptive Conform and Local Performance Warp | Aligned and cropped ProRes, frame map and QC report |
| Motion | Short clip, optional reference | Cadence analysis, optical flow, stabilization, handheld motion, camera transfer and conform | Render, frame map, evidence and review |
| Lens Lab | SDR clip, optional mask in the desk | Control aperture, focus, grain, edge softness, vignette and shake under studio locks | Two previews and selected full-size MP4 with timing checks |
| Compare & composite | Plate, one or two matched versions, optional matte | Frame pairing, protected composite, edge checks | Review proxy, measurements, silent MP4s with a matte |
| Night lighting | Reviewed composite and original inputs | Subject tint, brightness and shadow protection | Silent SDR copies, frame measurements, separate decisions |
| 3D blocking | Set dimensions, camera, marks | Plan camera travel, lens and stage coverage | Editable plan, camera notes, clean view |
| Passage | Built-in plan | Compare two procedural worlds and measure subject contrast | Two looks, plate, guide matte, synchronized wipe |
| Stop Motion | Progressive constant-rate shot | Hold on twos, threes or mixed exposures, protect ranges and reset at cuts | Picture-only ProRes, exposure CSV and comparison |

## Finishing workflow

Choose from 13 tasks. The **AI workflow** filter includes Performance Transfer, Motion Repair, Lens Lab, Handheld, Camera Motion Transfer, Matte Composite, Day to Night, Smart Relight, 3D Blocking and World Remix. Start with the original and AI take. Check alignment and cadence before choosing a finish. These tools combine editor controls, local processing and Perplexity recommendations. You can also filter by Scene, Lighting, Motion, Optics or Timing. **Try demo** uses local examples. 3D Blocking opens with a sample plan and World Remix opens the Passage exercise directly. Day to Night starts with a masked composite. Smart Relight lists night passes with an existing baseline. Film Look prioritizes grain and vignette in Lens Lab. Motion Repair, Stabilizer, Handheld and Camera Motion Transfer open their respective modes in Motion. The source picker uses Zenity. Preview generation can take time. Drag a task from the selected desk to Local for its specific agent workflow. Lens Lab and Motion use the shared .venv. The hub, lighting engine and Stop Motion use system Python. Results live under runs/ or modules/TOOL/runs/. A finished export appears on refresh after its checks pass. Keep original audio for silent outputs. Confirm sync, color and edge quality before delivery.

- Lens Lab starts with a manual focus ellipse unless the sample includes a matte. Compare finishes before native export. The optical effects are approximations, not calibrated lens simulation.
- Motion can use the included CPU flow path. RIFE is optional and requires a separate compatible Practical-RIFE installation with weights, PyTorch and CUDA. Set RIFE_HOME to its trusted directory. Never load untrusted external code or weights. RIFE is not required for the built-in demo.
- Stop Motion protects inclusive zero-based ranges such as 20-25. It holds poses at the original rate and checks output frame count and timecode. Keep a separate audio track.

## Verification and privacy

Run ./check.sh for the test suites. Run .venv/bin/python -B modules/motion/exercise.py for generated camera, alignment and audio checks. Tests generate local fixtures and may add sample exports to the list. Tested on Linux ARM64 with existing Python packages. A fresh wheel download, alternative operating systems and every codec combination have not been tested.

Use trusted local files. The tools write new cases and keep inputs read-only. Cases can contain private source paths, media, cached copies, checksums, agent notes and logs. Keep these folders private. No outgoing uploads are part of the workflow. Review decisions never grant clearance. Apache-2.0 applies to the project code. See NOTICE and vendor/LICENSE for third-party notices.

## Passage · One performance, two worlds

Choose Passage demo in the main desk. Linux, Python 3.11+ with Pillow, FFmpeg (libx264 and libvpx-vp9), ffprobe and a browser with WebM playback are required. The launcher uses /usr/bin/python3. Leave the server running. A new take generates six seconds of original procedural animation in a new runs directory. Reopen a take by adding passage.html#st-ID to the current server URL. Keep the generated files private.

1. Play and drag the wipe between the gray stage and the selected landscape. Compare worlds uses one stacked stream so all three images share the same playhead.
2. Drag the mint task into Perplexity Portable Computer Local and press Send. Keep cloud tools off. The agent checks the camera plan and measured edge contrast in its chosen order, then recommends a look. Its recommendation appears here automatically. A local folder permission may be requested. You can export either version.
3. To change the shot, open 3D blocking. Adjust the lens, travel or actor position and choose Render Passage from this plan. This is a 2D approximation of the plan. It uses actor lateral position and depth, camera height, aim, lens, dolly and travel. It does not project the complete 3D scene. Yaw, light and props stay in the plan. Check for sliding, cropping and contact. The actor moves as an illustrated puppet, not a captured human.
4. Download the silent MP4, guide matte, camera report and JSON. The prompt is for optional external use. No remote service is called. Exact RGB checks compare fully opaque pixels before lossy encoding. Edge contrast measures horizontal brightness differences on one side of the silhouette. The CLI sees numbers and text only.

Test with `/usr/bin/python3 -EsB -m unittest test_remix`. Local trace files include measured evidence, camera configuration and the recorded recommendation. A CLI trace alone cannot authenticate the agent. Passage is a built-in demo. Live action and supplied mattes use Compare & composite.

## AI Shot Designer

1. Open **3D Blocking**. Stage your action. Type a camera direction under **AI Shot Designer** or select **Slow arc**, **Push in** or **Reveal the set**. Select **Plan three cameras**. A blank direction opens the original AI Cinematographer framing study. Save the resulting private browser link to reopen this camera session while the service is running.
2. Drag **Drag camera task to Perplexity** into Local and press Send. Leave the tab open. The agent reads the saved plan, proposes three sets of lens, height, aim, lateral track and dolly values, then weighs the measurements. It can recommend a camera or hold the shot for review.
3. Click **Compare motion** to play the three views together or scrub the synchronized Three.js previews. **Inspect** jumps to a risk or headroom cue. **Apply** puts a camera on the main stage. **Restore original** restores the saved camera. Export the plan to keep edits. Editing the set detaches the old review. Production prompts are downloadable text for a separate generator.

With a direction, Perplexity interprets the text and submits three camera paths through `cine design`. Studio measures each proposal against the same geometry. The agent judges creative fit. Arc angles are relative to the initial actor mark with positive rotation to camera right. Track and dolly add linear offsets. Easing changes the camera timing only. Actor aim can center a stationary subject while Actor Lock is enabled. The offset metric measures the actor axis at aim height relative to horizontal center, as a percentage of frame width.

Use **Export plan** to preserve the exact path. Post Supervisor receives only the base camera fields. Passage approximates the 3D move with 2D parallax. Review trajectories in 3D Blocking. The six-second comparison may skip preview frames on slower computers.

All 144 frames use a 36 mm gate and zero-based numbering. Signed margins sample proxy landmarks. Negative values indicate potential cropping. Prop boxes can overstate obstruction and body yaw only approximates gaze. Inspect the actual action and eyeline. No approval is automatic. Original plans, recommendations and event logs remain local.

For a reproducible fixture run `/usr/bin/python3 -B -m unittest test_cine test_designer`. For a live case run `./go CASE cine brief` and follow the returned schema. Every camera proposal must differ from the original and from the other two. Creating a new session preserves the previous record.

## Stage

**Actor Lock** is the default for new scenes. Playback holds position, depth and turn at A. The moving camera can still change the actor's position and size on screen. Each prop has an independent **Lock at A** button. Unlocking restores the stored B pose. Unlock the actor to edit A, then lock again.

**Performance Blocking** interpolates from A to B. This is a rigid stand-in for movement without a walk cycle. **Subject Tracking** uses the same movement and aims the camera at the actor's changing X and depth at the selected aim height. It does not stabilize scale. The Passage illustration uses a centered horizontal anchor for tracking.

Use **Export plan** and **Open plan** to preserve the mode and locks. Existing plans without motion settings retain their original movement. The separate Post Supervisor handoff uses the compatible original format with locked poses baked in. Dynamic aiming is a Studio feature described in the camera report.

Choose 3D blocking to open the offline Three.js stage in Firefox. WebGL 2 required. The example uses four pairs of editable depth marks, measured along the stage axis from the camera origin. Set the actual distances on set. Objects move independently of the marks. Adjust A and B, play the six-second move, check the camera monitor, then use Clean plate to hide the actor and marks. This is a previs guide with a 36 mm gate and a simplified key light. The PNG is a virtual view.

Save for Post Supervisor writes blocking.json, camera-report.md and events.jsonl inside a fresh runs/st-* directory. The separate Export plan button downloads editable JSON only. To review, drag the saved task into Perplexity Local and send. The local agent can choose coverage and lighting checks, then record one advisory review. No clearance. In Post Supervisor use Greybox → Import latest blocking and confirm the shot ID before rendering.

./go example reproduces the default plan without a browser. ./go st-ID returns the brief. Keep the local Three.js license with this distribution.

VFX review opens the latest local Post Supervisor viewer. Start Post Supervisor first, then verify the case and pair.

Shot tools opens the local Post Supervisor finishing workspace. Launch the desired Post case first. Inspect the active case before selecting a clip.

Color match opens the latest local Post Supervisor desk. Start `./go color-demo` in PortablePostSupervisor first.

## Import footage

Launch ./go desk and choose Import plate & matte. Select a trusted local folder using Zenity. Choose a plate and version A, optionally B and a grayscale subject matte. White keeps the original subject, black uses the incoming picture. Without a matte this is a frame-index comparison only. No optical alignment, grade conversion or retiming. A matching frame count does not establish sync.

Use Python 3.11+ with Pillow, FFmpeg and ffprobe. Supported inputs are zero-start, square-pixel, constant-rate 16:9 SDR MOV, MP4, MXF, WebM or MKV with matching frame count and frame rate. Maximum 2400 frames, 4096 × 2160 per input and 1.5 billion plate pixels across the take for compositing. Verify color tags yourself. Outputs are silent 8-bit H.264 viewing copies at plate size. RGB equality only covers fully white mask samples before encoding. Check spill, motion, contact and edges on the original. The synced viewer uses a 960 × 540 proxy per track. The browser loads the proxy into memory.

Keep the drive mounted until verification finishes. Then drag the review button into Perplexity Local. The CLI uses saved measurements only. Reopen with takes.html#tk-ID under the active server URL. Test using /usr/bin/python3 -EsB -m unittest test_takes.

### Night lighting
After Perplexity suggests a masked version, open **Try night lighting**. Select the same source folder. Studio checks the original hashes and builds a separate silent SDR MP4 and a synchronized wipe. The original version stays available under Locked. The night grade modifies the foreground and feathered boundary, using a blurred color field from the incoming shot. It preserves frame indices and checks alpha-zero RGB before encoding. It cannot reconstruct reflections or cast shadows.

Drag the night task into Perplexity Local. The agent can use `./go CASE night brief`, `night inspect FRAME`, then `night choose locked|night|hold "English reason"` with the same executable and case ID. Decisions are recorded separately from the initial look choice. Inspect dark detail, edge spill and lighting changes at full resolution before using the result.

### Shadow protection · second review
After the Night recommendation, select **Try shadow protection**. Perplexity Local can request the trial with `./go CASE relight protect` after `./go CASE relight brief`. Studio asks the editor for the original folder if a render is needed. A prepared trial opens immediately. Drag the mint button into Local chat and send. The agent uses `relight inspect FRAME` for both cues before `relight choose locked|night|protected|hold "reason"`. The second decision stays separate from the first.

Protected retains original subject RGB up to luma 10, blending smoothly into Night at 64. The display compares Locked, Night and Protected in sync. Wipe shows Night on the left and Protected on the right. Lift shadows affects playback only. The near-black measure counts luma codes 0–5 on fully opaque subject pixels before encoding. Check texture, edge motion and reflections by eye. The export is silent.

### One-drag second pass
For new footage, keep the import desk running and enable **Keep private copies** before rendering Night. This opt-in step stores three verified media copies in the private case (plate, chosen look, matte). They remain on disk with the case. After the Night review open **Try shadow protection** and drag the mint button into Perplexity Local once. No USB access is needed by the agent for the cached pass.

The agent assesses the prior measurements. With local inputs, `relight protect` waits for the separate render and verification. Repeated calls return the existing result. The agent inspects both cues before recording its recommendation. It can use `relight skip "reason"` to keep the earlier review without rendering. The desk displays the progress and outcome. Without cached sources the request requires editor input. Local workspace permission may still be requested. No automatic approval.

### Camera direction checks

The Slow arc preset asks for camera movement to the right. Studio checks the arc sign and the sampled lateral path across F0–143. It also screens explicit English cues for full-body framing, centering (within 1% of image width), a positive dolly setting and easing. These phrase checks cover a limited vocabulary. Review other instructions manually, especially negations, gaze and artistic intent.

If the only issue is a reversed arc, Studio can offer a separate variant such as **C+**. Only the arc sign changes. The variant must pass the recognized constraints and proxy obstruction screen. Compare motion before applying it. A conflicting new recommendation is recorded as a hold. Earlier agent decisions stay intact with any conflicts shown on reopening.

## Shot list & storyboard

Open **3D Blocking → Shot list & storyboard**. A new local case snapshots the
active set. The eight example panels use the same performer, prop positions
and lighting, with a new camera for each angle. The base camera move stays
in the stage plan. Locked objects keep pose A. The held B pose is only used
when you unlock the object.

1. Drag **Drag to Perplexity** into Portable Computer Local and send. Leave
   the board open. The agent chooses 3–8 angles, their durations and relative
   moves. The first preview is a template. The saved cut and review appear
   here as the agent records them.
2. Play six seconds or scrub F0–143. Check screen direction, framing, the
   actor and the crate. Over-shoulder and reverse are single-actor setups.
   Source time continues across cuts. Camera moves restart at each cut.
3. Reorder shots, transfer a frame between neighbors or change movement.
   These drafts stay in the browser. Export before closing or reloading.
   Download a PNG contact sheet, CSV with prompts or JSON with the stage
   and 144 camera samples. The CSV uses exclusive out points at 24 fps.

Each case preserves a local event history. For a reproducible offline check
run `/usr/bin/python3 -EsB -m unittest test_storyboard`. The fixture exercises
timing, locked and moving poses, input rejection and single-write review.
Previsualization requires a human check of sightlines and physical clearance.

For the board CLI, separate shots with spaces, for example
`board plan wide:56:push medium:32:hold ots:28:slide reverse:28:follow`.
A quoted list can also use commas or semicolons. Always quote semicolons
in a shell. **Hold** locks position and aim at the first frame of that shot
while the scene keeps moving. **Follow** tracks the subject. They look the
same on a stationary subject. **Push** closes distance and **slide** shifts
the camera laterally.

## Auto conform without a matte

Open **Performance Transfer → Auto conform**. Choose a local folder, assign
the reference plate and the AI take and select **Analyze & render both versions**.
The plate supplies the output clock, frame count, size and starting timecode
when present. Use picture-only sources or keep the original sound separately.

- Cut detection and per-shot monotonic matching select existing AI frames.
  Unequal frame counts and rates are supported. The map records repeated,
  skipped and unused frames. No frames are synthesized. An underconstrained
  match is a review item.
- Matched features estimate rotation, translation, scale and camera drift.
  Each shot gets an identity, constant or smoothed correction. A weak shot
  or a correction requiring more than 10% zoom keeps its base framing.
- **Aligned** keeps the reference canvas and replicates pixels at exposed
  edges. **Auto crop** uses a constant centered zoom per shot to hide those
  edges. Both deliverables are silent 10-bit ProRes 422 HQ MOVs. Source
  precision and missing picture content cannot be recovered by encoding.
- Use **Wipe**, the shot menu and frame alerts. The 640×360 preview tiles
  are for navigation. QC compares the decoded uncropped MOV and AI source
  against the plate using the same native patch locations. At least four
  high-correlation sites must pass a local ±8 px search. Errors are medians
  over those sites and then over measurable frames. The score can miss
  altered faces, nonrigid motion or unmatched regions. Unverified frames,
  regressions above 0.25 px and residual medians above 2 px need inspection.
- Drag the review task into Perplexity Local. The agent selects evidence
  frames and recommends aligned, cropped or hold. The editor decides.
  The downloads include a zero-based CSV and a JSON report. Shot ends are
  exclusive. The frame map affine is the uncropped AI-to-plate transform.
  Apply zoom about the output center for the cropped variant.

Use corresponding edits with the same shot order. Inputs are 16:9 SDR
Rec.709 or untagged (assumed Rec.709), square-pixel, progressive CFR,
320–3840 pixels wide, 5–6000 frames per file. Use matching cut counts and
split unmatched edits. Search is bounded, intended for local differences
in timing, small rotations and scale changes. Keep several GB free for
two masters and analysis data. A matte is still required for RGB lock.
Run the maskless fixtures with
`.venv/bin/python -B -m unittest conform_checks`.
