# Creating a film

For a new film, follow [Original films](README.md#原创视频--original-films). Run `amv author` and write an original script and shot sequence for the requested subject. Use `examples/elevator/` to see the data and callback interfaces. Choose imagery, motion, subtitles and sound for the subject at hand.

Start with a one-sentence takeaway and a shot list. For each cut, decide what the viewer will see change and which clause motivates it. Assign each scene key its own callback in `shots.js`. If example references are accessible, identify the story beat, composition, editing and sound choices you can observe, then use those principles in original material. Record any references you could only verify in part.

Before handing off a film, run the scene audit, render it, inspect the keyframes and verify the exported streams. Check whether the images make sense alongside the narration and fix stalls or overlaps you see.

For changes to the engine, run `uv run ruff check .` and `uv run pytest -q`. Built-in demo HTML is in `src/agent_motion_video/assets/templates/`. Keep existing manifests and frame hooks compatible.
