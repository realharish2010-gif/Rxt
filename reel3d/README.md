# reel3d: RXT's 3D Reels

Every Reel slot, Claude (Claude Code, logged in with the Claude subscription via the
`CLAUDE_CODE_OAUTH_TOKEN` secret) directs a brand-new 3D Reel: it reads `DIRECTOR.md`, writes a
Three.js scene from scratch, previews frames, fixes what it sees, and `reels3d.py` renders it to a
1080x1920 MP4 with generated music and sound effects. See `../reels3d.py` for the whole flow.

- `DIRECTOR.md`: Claude's brief (trends, retention, rules, the scene contract, the kit)
- `kit.js`: the toolbox (renderer, brand themes, coins, the Coinu mascot, jar, 3D text, kinetic text)
- `world.js`: the RXT house style (coin buddy with moods and costumes, silver rival, night town and
  crowd, growing coin towers, confetti, gems, sunburst, and the HUD: live counters, captions, bubbles,
  tags, slams, VHS rewind, countdown)
- `toons.js`: a 2D cartoon layer (SVG piggy bank, price tags, springs, marker captions, whip cuts)
- `blocks.js`: ready-made shots; also the backup Reel when Claude is not available
- `studio.html`: the page the scenes run in (headless Chromium, WebGL via SwiftShader)
- `samples/`: complete example scenes (`same-salary/scene.js` is the house style; `save-500-a-day/scene.js`) and a blocks story

Try it locally (needs Python with playwright + numpy + pillow, ffmpeg, Node):
```
cd reel3d && npm ci && cd ..
python reels3d.py stills reel3d/samples/same-salary/scene.js     # frames + stills/sheet.jpg
python reels3d.py render reel3d/samples/same-salary/scene.js out.mp4
```

`index.html`, `render.js`, `audio.py` and `rxt_3d_finance_reel.mp4` are the original hand-made 3D
Reel from 2026-11-28 that this style grew out of.
