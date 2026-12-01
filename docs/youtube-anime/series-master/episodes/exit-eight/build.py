"""Rebuild the adopted cut from the archived illustration layers and recorded performances."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

EPISODE = Path(__file__).resolve().parent
destination = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd() / "exit-eight-final.mp4"
if destination.exists():
    raise SystemExit(f"Choose a new output filename: {destination}")
destination.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix="exit-eight-") as scratch:
    workspace = Path(scratch) / "source"
    shutil.copytree(EPISODE / "source", workspace)
    episode = workspace / "歌枠乗っ取り編"
    for step in ("本編.py", "アンコール.py", "スマホ越し.py", "エンディング.py"):
        print(f"Rendering {step}", flush=True)
        subprocess.run([sys.executable, "-X", "utf8", str(episode / step)], cwd=episode, check=True)
    shutil.copyfile(episode / "ダンスエンディング編/無職ミクの８番出口・ネクタイのアンコール.mp4", destination)
print(destination)
