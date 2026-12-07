"""把透明猴子贴图 base64 内联进 game.src.html，产出单文件 index.html。"""
import base64
import os

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "sprites")

def data(name):
    with open(os.path.join(S, name), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()

src = open(os.path.join(HERE, "game.src.html"), encoding="utf-8").read()
src = src.replace("__SPRITE_PEEK__", data("monkey_peek.png"))
src = src.replace("__SPRITE_RUN__",  data("monkey_run.png"))
src = src.replace("__SPRITE_BOSS__", data("monkey_boss.png"))
qr = open(os.path.join(HERE, "qr.js"), encoding="utf-8").read()
if "</script>" in qr.lower():
    raise SystemExit("qr.js 含 </script>，不能直接内联")
src = src.replace("__QR_LIB__", qr)
out = os.path.join(HERE, "index.html")
open(out, "w", encoding="utf-8").write(src)
print("built", out, round(os.path.getsize(out) / 1024), "KB")
print("placeholders left:", src.count("__SPRITE_"))
