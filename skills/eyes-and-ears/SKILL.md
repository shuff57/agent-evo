---
name: eyes-and-ears
description: Review a rendered MP4 with Sol 6.2 when asked to watch a video back, run Eyes and Ears, or verify motion, captions and sound. Leave live SVG, HTML, slides and audio-only tasks on their own review paths.
---

# Eyes and Ears for MP4

Choose by the file being reviewed. For an MP4 export, including .MP4 and video/mp4, use Codex Sol 6.2 (`gpt-6.2-sol`) even when an SVG or a Papermorph page generated it. When both source and export are supplied, apply this rule only to the movie.

## Dispatch once

If already running on Sol 6.2, review directly. Otherwise have the parent dispatch one Sol 6.2 reviewer with the local movie path, this checklist, the intended audience and any supplied script or captions. Use the host's model selector and confirm the actual model. A child without delegation access should return the request to its parent. If Sol is unavailable, report the missing review and any local measurements separately. Do not silently substitute another model.

## Review the export

- Inspect the actual MP4, including its audio track when present. Keep private media local. A review request does not grant permission to upload or publish.
- Use direct playback when supported. Otherwise inspect decoded frames across the entire timeline, at least twice a second for short clips. Sample cuts and fast motion more densely and check the first and final frames. Read the images. A transcript or a poster alone cannot establish motion quality.
- Check legibility at the intended size, graphic accuracy, clipping, transitions, timing and the final result. Compare captions with the script including brand spelling. Check action against spoken cues.
- For narration, compare a local transcript to the script, measure pace, pauses and levels, and check speaker similarity if a reference is available. Preserve the project's audio and release checks. Report silent clips as such. Distinguish listening from transcription and measurements. If audio was inaccessible, leave pronunciation and delivery unverified.
- Cite timestamps and measurements. Identify the model, file, viewing method and checks missed. Recheck changed exports on Sol 6.2. Leave publication to the user's approval process.
