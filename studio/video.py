"""Scene image + voice -> clip, clips -> one mp4, mp4 -> audio."""
import subprocess
import wave

from .settings import FPS, H, PAD, W


def _ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], check=True)


def scene_clip(png, wav, out, i):
    with wave.open(str(wav)) as w:
        dur = w.getnframes() / w.getframerate() + PAD
    n = int(dur * FPS)
    # slow zoom, alternating in and out
    zoom = "min(zoom+0.0007,1.2)" if i % 2 == 0 else "if(eq(on,1),1.2,max(zoom-0.0007,1.0))"
    _ff("-loop", "1", "-i", png, "-i", wav,
        "-vf", f"scale=2160:-1,zoompan=z='{zoom}':d={n}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS}",
        "-af", f"apad=pad_dur={PAD}", "-t", f"{dur:.2f}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", out)
    return out


def join(clips, out):
    lst = clips[0].parent / "list.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
    _ff("-f", "concat", "-i", lst, "-c", "copy", out)


def extract_audio(video, wav):
    _ff("-i", video, "-vn", "-ac", "1", wav)
