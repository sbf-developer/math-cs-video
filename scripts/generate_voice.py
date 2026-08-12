import asyncio
import json
import subprocess
from pathlib import Path

asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
import edge_tts

ROOT = Path(__file__).resolve().parents[1]
REQUEST = json.loads((ROOT / "audio_request.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "assets" / "voice"
OUT_DIR.mkdir(parents=True, exist_ok=True)


async def main():
    voice = "en-US-GuyNeural"
    rate = "-8%"
    files = []
    durations = []
    for line in REQUEST["lines"]:
        out = OUT_DIR / f"{line['id']}.mp3"
        communicate = edge_tts.Communicate(line["text"], voice=voice, rate=rate)
        await communicate.save(str(out))
        files.append(out)
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(out)],
            capture_output=True,
            text=True,
            check=True,
        )
        durations.append(float(probe.stdout.strip()))
        print(f"voice {line['id']}: {durations[-1]:.3f}s")

    ffmpeg = ["ffmpeg", "-y"]
    for path in files:
        ffmpeg += ["-i", str(path)]
    ffmpeg += ["-filter_complex", f"concat=n={len(files)}:v=0:a=1[out]", "-map", "[out]", "-ar", "44100", "-ac", "1", str(OUT_DIR / "full-voiceover.wav")]
    subprocess.run(ffmpeg, check=True)
    (ROOT / "voice_durations.json").write_text(json.dumps({"voice": voice, "rate": rate, "durations": durations, "total": sum(durations)}, indent=2), encoding="utf-8")


asyncio.run(main())
