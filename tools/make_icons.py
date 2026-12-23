"""Generate AMF_Manager.icns and AMF_Manager.ico from assets/logo.png
(1024x1024 PNG with transparency). Needs Pillow.  Usage: python tools/make_icons.py"""
import sys
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
src = root / "assets" / "logo.png"
if not src.exists():
    print("assets/logo.png not found - skipping icon generation")
    sys.exit(0)

img = Image.open(src).convert("RGBA")
if img.size != (1024, 1024):
    img = img.resize((1024, 1024), Image.LANCZOS)

img.save(root / "assets" / "AMF_Manager.ico",
         sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
img.save(root / "assets" / "AMF_Manager.icns")
print("Icons written to assets/")
