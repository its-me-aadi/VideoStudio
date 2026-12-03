"""Text -> wav with Piper. voice = file name in voices\\ without .onnx."""
import subprocess
import sys

from .paths import VOICES


def speak(text, voice, out_wav, dry=False):
    """dry=True makes silence of about the right length, so Piper is not needed."""
    if dry:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=22050:cl=mono", "-t", str(len(text.split()) / 2.7),
                        str(out_wav)], check=True)
    else:
        subprocess.run([sys.executable, "-m", "piper", "-m", str(VOICES / f"{voice}.onnx"),
                        "-f", str(out_wav)], input=text.encode("utf-8"), check=True)
    return out_wav
