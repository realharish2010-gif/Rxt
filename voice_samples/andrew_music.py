"""Temporary: a ~10 s audio-only sample of Andrew over a library track, with the live Reel mix."""
import json, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import voice, reels3d

out = pathlib.Path("voice_samples/out"); out.mkdir(parents=True, exist_ok=True)
say = ["Six dishes for him. Dal for me.", "My dal? Two hundred rupees.", "The bill? Twelve hundred.",
       "And then he says... let's split it equally?", "That's four hundred extra. For dal!"]
# lay the lines one after another with natural pauses, like Claude's timing check would
files = voice._speak(say)
lens = [len(voice._trim(voice._decode(f, 24000), 24000)) / 24000 for f in files]
t, lines, events = .25, [], []
for i, (s, n) in enumerate(zip(say, lens)):
    if i == len(say) - 1:
        t += .25                      # a beat of silence before the reveal
        events.append({"t": round(t, 2), "kind": "reveal"})
    else:
        events.append({"t": round(t, 2), "kind": "pop", "gain": .6})
    lines.append({"t": round(t, 2), "say": s})
    t += n + .3
d = round(t + .5, 1)
for name, track in [("knockout", "knockout"), ("blessed", "blessed")]:
    info = {"duration": d, "bpm": 94, "music": {"track": track}, "events": events, "voice": lines}
    wav = out / f"mix-{name}.wav"
    label = reels3d.soundtrack(info, 7, wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", reels3d.loudness_filter(wav),
                    "-ar", "48000", "-b:a", "192k", str(out / f"andrew-{name}.mp3")], check=True)
    wav.unlink()
    print(name, d, "s:", label)
(out / "info.json").write_text(json.dumps({"duration": d, "lines": lines}, indent=1))
