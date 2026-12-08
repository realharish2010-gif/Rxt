"""Voice samples for picking a Reel narrator. python voice_samples/make.py <engine> <outdir>"""
import asyncio, base64, json, os, re, sys, wave
from pathlib import Path

L = json.loads(Path(__file__).with_name("lines.json").read_text())
STYLE = "energetic Instagram Reel storyteller, punchy and playful, building suspense then a confident reveal"


def plain(t):
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def save_pcm(path, pcm, sr=24000):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm)


def gemini(out):
    from google import genai
    from google.genai import types
    c = genai.Client()
    jobs = [("gemini-puck-en", "Puck", "en"), ("gemini-fenrir-en", "Fenrir", "en"),
            ("gemini-aoede-en", "Aoede", "en"), ("gemini-sadachbia-en", "Sadachbia", "en"),
            ("gemini-puck-hinglish", "Puck", "hinglish"), ("gemini-aoede-hinglish", "Aoede", "hinglish")]
    for name, voice, lang in jobs:
        ok = False
        for model in ("gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
            try:
                try:
                    r = c.interactions.create(
                        model=model,
                        input=[{"type": "user_input", "content": [{"type": "text", "text": L[lang],
                                "annotations": [{"type": "speech_metadata", "style": STYLE}]}]}],
                        response_format={"type": "audio"},
                        generation_config={"speech_config": [{"voice": voice}]})
                    data = base64.b64decode(r.output_audio.data)
                    (out / f"{name}.wav").write_bytes(data)
                except AttributeError:
                    r = c.models.generate_content(
                        model=model, contents=f"Say this as an {STYLE}: {L[lang]}",
                        config=types.GenerateContentConfig(response_modalities=["AUDIO"],
                            speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
                    save_pcm(out / f"{name}.wav", r.candidates[0].content.parts[0].inline_data.data)
                print(name, "ok with", model); ok = True; break
            except Exception as e:
                print(name, model, "failed:", repr(e)[:300])
        if not ok:
            print(name, "FAILED")


def chatterbox(out):
    import torch, torchaudio as ta
    from chatterbox.tts import ChatterboxTTS
    m = ChatterboxTTS.from_pretrained(device="cpu")
    text = plain(L["en"])
    for name, ex, cfg in [("chatterbox-en-expressive", .75, .3), ("chatterbox-en-calm", .5, .5)]:
        torch.manual_seed(7)
        wav = m.generate(text, exaggeration=ex, cfg_weight=cfg)
        ta.save(str(out / f"{name}.wav"), wav, m.sr); print(name, "ok")
    try:
        from chatterbox.tts_turbo import ChatterboxTurboTTS
        t = ChatterboxTurboTTS.from_pretrained(device="cpu")
        torch.manual_seed(7)
        wav = t.generate(text)
        ta.save(str(out / "chatterbox-turbo-en.wav"), wav, t.sr); print("turbo ok")
    except Exception as e:
        print("turbo skipped:", repr(e)[:300])


def edge(out):
    import edge_tts

    async def go():
        for name, voice, lang in [("edge-ava-en", "en-US-AvaMultilingualNeural", "en"),
                                  ("edge-andrew-en", "en-US-AndrewMultilingualNeural", "en"),
                                  ("edge-madhur-hinglish", "hi-IN-MadhurNeural", "hinglish")]:
            try:
                await edge_tts.Communicate(plain(L[lang]), voice, rate="+8%").save(str(out / f"{name}.mp3"))
                print(name, "ok")
            except Exception as e:
                print(name, "failed:", repr(e)[:300])
    asyncio.run(go())


def kokoro(out):
    import soundfile as sf
    from kokoro import KPipeline
    import numpy as np
    p = KPipeline(lang_code="a")
    for name, voice in [("kokoro-heart-en", "af_heart"), ("kokoro-michael-en", "am_michael")]:
        audio = [a for _, _, a in p(plain(L["en"]), voice=voice, speed=1.08)]
        sf.write(str(out / f"{name}.wav"), np.concatenate(audio), 24000); print(name, "ok")


if __name__ == "__main__":
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    globals()[sys.argv[1]](out)
