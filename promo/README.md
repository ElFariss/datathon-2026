# PasarPulse Promotional Video Suite

Five **light-mode-only** promotional films for `ElFariss/datathon-2026`, all animated with the upstream `3b1b/manim` ManimGL renderer.

## The five cuts

1. **Repo Scan / Demo First** — adapts `AKCodez/promo-video-skill`: repository scan, brand discovery, demo-first feature sequence, research proof, CTA.
2. **Beat-Synced SaaS Film** — adapts `noamdorr/saas-product-demo-video`: assets/vibe/beats discipline with a 120 BPM synthetic track and beat-like scene transitions.
3. **URL → Ad Brief** — adapts `leosssvip-dot/remotion-ad-video-skill`: URL/source classification, explicit ad brief, poster-scale hook, dominant visual, low text density.
4. **OpenScreen Walkthrough** — adapts `siddharthvaddem/openscreen`: smoothed cursor motion, click rings, zoom emphasis, annotations, and a product walkthrough.
5. **Original Manim Explainer** — a Manim-first explanatory film: fragmented signals → time series → chronological forecast origins → risk map → ranked monitoring queue.

## Scientific/marketing guardrails

The films intentionally preserve the repository's artifact truth:

- PasarPulse is presented as decision support / prioritization, not certainty or a regulatory command.
- Forecast movement is not labeled as a probability.
- Historical replay is distinguished from live inference.
- Unsupported attribution, propagation, shock-probability, and uncertainty outputs are never invented.
- The headline model facts shown are the repository's validated saved results, including 120 screened architectures, seven chronological origins, and the saved 7-day LightGBM log-ratio benchmark.

## Visual system

- 1920×1080, 30 fps
- background: `#F8FAFC`
- surfaces: white / slate-50
- text: slate-900 / slate-500
- accents: blue, cyan, green, amber, orange, red, violet
- no dark-mode scenes or black title cards

## Render

```bash
cd promo/manim
./render_all.sh ../out
```

The render script uses ManimGL for every visual frame. Xvfb/software OpenGL is used in CI; FFmpeg is used only to mux the generated Manim video with a synthetic, locally generated soundtrack and to extract thumbnails.

The GitHub Actions workflow uploads a `pasarpulse-promo-suite` artifact containing the five final MP4s, thumbnails, briefs, and source project.
