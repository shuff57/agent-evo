---
name: eyes-and-ears
description: Review a rendered MP4 with Sol 6.2 for visuals and Astra 6.3 for direct listening. Use for playback, motion, caption and sound checks on exported video. Live SVG, HTML, slides and standalone audio keep their own review paths.
---

# Eyes and Ears for MP4

Choose by the file being reviewed. This applies to MP4 exports (case-insensitive extension or video/mp4), including movies made from SVG or Papermorph. When given both source and export, apply this rule only to the movie.

## Route each part once

The parent coordinates the review. Use the current model for its own part when it matches, and dispatch the remaining part with the host's model selector. Give each reviewer the same local export, intended audience and any script or captions. Confirm the executed models. A child handles only its assigned part and returns findings to the parent. If a model or input modality is unavailable, mark that part incomplete and report any measurements separately. Never silently substitute a model.

## Eyes · Sol 6.2 (`gpt-6.2-sol`)

Inspect the actual movie. Use playback where supported or inspect decoded frames throughout the timeline, at least twice a second for short clips. Sample cuts and fast motion more densely. Check the first and last frames, transitions, graphic accuracy, legibility at the intended size, cropping, caption timing and brand spelling. Check actions against spoken cues using the audio review or word timestamps.

## Ears · Astra 6.3 (`gpt-6.3-astra`)

Check for an audio stream. If none exists, report that and flag missing expected narration. Otherwise listen to the **exported soundtrack** through an audio-capable input. In Codex, decode the local track to a WAV with FFmpeg and pass its bytes as an audio result with the `audio()` helper. Use contiguous windows for long files. Playing audio to the computer speakers or reading a transcript does not deliver audio to a model.

Check pronunciation, awkward emphasis, changes in tone or background noise between takes, pacing and time to think after a question. Cite specific moments. Compare a local transcript with the script and measure pace, pauses and levels. Check speaker similarity locally when a reference is available. If only measurements are possible, explicitly leave listening and delivery unverified.

## Report together

Identify the file, models, inspection methods, timestamped findings and missed checks. Preserve project review gates. Repeat the relevant checks on revised exports, including sync whenever timing changes. Keep private media local. Review grants no permission to upload, schedule or publish.
