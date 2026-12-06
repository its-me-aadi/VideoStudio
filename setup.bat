@echo off
rem Run once. If it installs Python or ffmpeg, open a NEW window and run again.
cd /d "%~dp0"
python --version >nul 2>nul || goto :nopy
where ffmpeg >nul 2>nul || goto :noff

if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -U pip
pip install -r requirements.txt

mkdir voices videos tokens tmp accounts secrets plans stories 2>nul
set HF=https://huggingface.co/rhasspy/piper-voices/resolve/main
call :voice en/en_US/amy/medium en_US-amy-medium
call :voice hi/hi_IN/pratham/medium hi_IN-pratham-medium

dir voices
echo Done. Both voices must show .onnx and .onnx.json above.
pause
exit /b

:voice
if not exist voices\%2.onnx curl -fL -o voices\%2.onnx %HF%/%1/%2.onnx || del voices\%2.onnx 2>nul
if not exist voices\%2.onnx.json curl -fL -o voices\%2.onnx.json %HF%/%1/%2.onnx.json || del voices\%2.onnx.json 2>nul
exit /b

:nopy
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
echo Python installed. Close this window, open a new one, run setup.bat again.
pause
exit /b

:noff
winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
echo ffmpeg installed. Close this window, open a new one, run setup.bat again.
pause
exit /b
