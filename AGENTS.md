# Creating a film

For a new film, follow [Original films](README.md#原创视频--original-films). Run `amv author` and write an original script and shot sequence for the requested subject. Use `examples/mirror/` for landscape or `examples/elevator/` for portrait to see the data and callbacks. Choose aspect ratio and imagery for the subject. Keep the studio's signature Yunxi voice, pacing and bundled music unless the user asks for an audio change.

Start with a one-sentence takeaway and a shot list. For each cut, decide what the viewer will see change and which clause motivates it. Assign each scene key its own callback in `shots.js`. If example references are accessible, identify the story beat, composition, editing and sound choices you can observe, then use those principles in original material. Record any references you could only verify in part.

Before handing off a film, run the scene audit, render it, inspect the keyframes and verify the exported streams. Check the shot at the moment an action starts, midway through it and at the result. Make the visual cause and effect legible, then verify title and subtitle clearance in the exported film.

For changes to the engine, run `uv run ruff check .` and `uv run pytest -q`. Built-in demo HTML is in `src/agent_motion_video/assets/templates/`. Keep existing manifests and frame hooks compatible.
