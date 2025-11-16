
# AI Highlight Extractor — Windows package (source + build scripts)

This package contains the source code and build scripts to create a Windows executable (.exe)
that extracts "interesting moments" from a movie and produces short highlight clips with burned-in subtitles.

## What is included
- highlight_gui.py — main GUI application (PyQt5)
- requirements.txt — Python packages required
- build_exe.bat — batch script to build a single-file executable using PyInstaller
- install.nsi — optional NSIS installer script (example)
- README.md — this file

## How to build the .exe (simple)
1. Install Python 3.10+ for Windows (x64 recommended).
2. Open Command Prompt and navigate to this folder.
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Install PyInstaller:
   ```
   pip install pyinstaller
   ```
5. Run the batch file `build_exe.bat` by double-clicking it or run manually:
   ```
   pyinstaller --noconfirm --onefile --windowed highlight_gui.py
   ```
6. After the build completes, the executable appears in the `dist` folder: `dist\highlight_gui.exe`.
   You can copy this file anywhere and run it on Windows without Python installed.

## Optional: Create an installer (NSIS)
Install NSIS and use `install.nsi` as an example script. You can customise installer name, icons, shortcuts.

## Privacy & Offline use
- All analysis runs locally on your PC (no upload) as long as you run the built executable on your machine.
- The program uses local models (Whisper local weight) and OpenCV/FER for emotion detection. No cloud calls are made.

## Hardware notes and recommendations
- CPU-only mode works but may be slow for long films. Recommended:
  - CPU: 6+ cores, modern generation
  - RAM: 16 GB+
  - Disk: plenty of free space for temporary audio and output clips
  - If you have an NVIDIA GPU and want faster transcription, consider building with CUDA-enabled Whisper forks separately (not included here).

## Troubleshooting
- If ffmpeg is missing: install ffmpeg and make sure `ffmpeg.exe` is in your PATH.
- If packaging fails: try `pyinstaller` in non-onefile mode (omit `--onefile`) to debug missing resources.
- If GUI fails to start: run the .exe from command prompt to see console errors.

If you want, I can also prepare a ready-to-run GitHub Actions workflow that will build the executable automatically when you push the source to GitHub.
