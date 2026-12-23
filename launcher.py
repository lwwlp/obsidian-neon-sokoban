"""Windows launcher with Unicode console messages."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

try:
    import pygame
except ImportError:
    print("正在安装游戏依赖……", flush=True)
    result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    if result.returncode:
        print("依赖安装失败，请检查网络和 Python 环境。", flush=True)
        sys.exit(result.returncode)

print("正在启动曜石霓虹……", flush=True)
sys.exit(subprocess.call([sys.executable, "main.py"]))
