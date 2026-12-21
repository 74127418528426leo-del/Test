# Galilee V7 — 60-second cinematic ocean film

Status: production brief; **not rendered**. The available GitHub-hosted CPU environment has not been verified to run a high-quality 60-second text-to-video model. Do not label a preflight or simulation as a completed film.

## Reference
User supplied a 3-second 1080x1920 H.264 .mov showing a dark sailboat, warm golden sail, shimmering ocean, distant coast and sunset sky. The upload is in the conversation, **not** stored in this public repository.

## Creative brief
60 seconds, 9:16 vertical, target 1080x1920, 24 fps. Photorealistic cinematic ocean environment, continuous physically plausible movement, no frozen stills or artificial pans presented as generative motion.

- 00–10s: Golden sunset sailboat cutting through water, wake and cloth motion.
- 10–20s: Underwater fish schooling around light rays and moving seaweed.
- 20–30s: Two dogs playing safely on a boat deck, expressive and anatomically consistent.
- 30–40s: Birds flying overhead, articulated wingbeats, moving clouds.
- 40–50s: Airplane flying above coast with correct perspective and speed.
- 50–60s: Wide closing view bringing boat, birds, sky and distant aircraft together.

## Acceptance gates
1. Record actual model name, weights/license, commit, CPU runtime and inference configuration.
2. Render genuinely new temporal content; no duplicate-frame padding to falsely claim 60 seconds.
3. Validate MP4 duration >=59.9 and <=60.1 seconds, correct dimensions and playable H.264.
4. Visually inspect animal anatomy, water, aircraft and boat consistency across consecutive frames.
5. Publish video only as a GitHub Actions artifact, with model provenance and evaluation report.
6. If model infeasible on GitHub CPU, report 'blocked' with measured memory/runtime and do not substitute unrelated animations.

## Monitor
https://github.com/74127418528426leo-del/Test/actions
