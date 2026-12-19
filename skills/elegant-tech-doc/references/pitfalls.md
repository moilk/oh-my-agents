# Known pitfalls

Come here when a layout breaks or an animation misbehaves.

| Symptom | Cause | Remedy |
|---|---|---|
| Content is invisible in a screenshot, in print, or for a moment on a slow machine | An entry keyframe starts at `opacity: 0` and `animation-fill-mode` holds it there | Animate position instead; a fade is never worth content that can vanish |
| A loop of `google-chrome --headless=new` crashes with a trace/breakpoint trap, leaving stray processes and core files | The new headless mode is unstable when launched repeatedly | Use `chrome-headless-shell`; the scripts prefer it and guard with a timeout |
| A full-page screenshot of a very long document hangs | Captures much beyond 3000px stall the renderer | Take bounded crops (about 1200×1400) instead of one tall image |
| A screenshot of `file://…doc.html#section` comes out blank | Headless fragment scrolling does not settle before the capture | Capture a small copy of the page containing that section |
