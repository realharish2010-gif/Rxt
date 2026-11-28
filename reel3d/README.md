# 3D finance reel

`rxt_3d_finance_reel.mp4`: 1080x1920, 25 s, 30 fps.

Rebuild:
```
cd reel3d && npm i three@0.169.0
node render.js video.mp4 30          # Three.js scene in headless Chromium -> frames -> ffmpeg
python3 audio.py                     # generated music + sound effects -> music.wav
ffmpeg -i video.mp4 -i music.wav -c:v copy -c:a aac -b:a 192k -shortest rxt_3d_finance_reel.mp4
```
