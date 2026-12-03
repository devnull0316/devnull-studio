"""Web 版（build/web）をヘッドレス Chromium で確かめる。

  python demo/check_web.py [build]          各スライドの最終状態を build/check/sNN.png と一覧 sheet.jpg に
  python demo/check_web.py [build] --run    1枚目から最後まで、クリック待ちの所だけ押して通し再生し、
                                            各スライドに入った時刻を出す（自動で進むはずの所で止まらないか）
  ... --run --video                         上に加えて録画（build/check/run.webm。Playwright の ffmpeg が要る）

Playwright（pip install playwright）を使う。Chromium は PLAYWRIGHT_CHROMIUM か ms-playwright の既存のものを探す。
"""
from __future__ import annotations

import functools
import glob
import http.server
import json
import os
import shutil
import sys
import threading

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
BUILD = os.path.abspath(args[0] if args else os.path.join(HERE, "..", "build"))
WEB = os.path.join(BUILD, "web")
OUT = os.path.join(BUILD, "check")


def chromium():
    exe = os.environ.get("PLAYWRIGHT_CHROMIUM")
    if exe:
        return exe
    c = sorted(glob.glob(os.path.expanduser("~/AppData/Local/ms-playwright/chromium-*/chrome-win64/chrome.exe")))
    return c[-1] if c else None


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Quiet, directory=WEB)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def wait_ready(page):
    page.wait_for_selector("#loading", state="hidden", timeout=60000)


def main():
    from playwright.sync_api import sync_playwright
    shutil.copyfile(os.path.join(HERE, "..", "player", "index.html"), os.path.join(WEB, "index.html"))
    deck = json.load(open(os.path.join(WEB, "deck.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    srv, url = serve()
    run = "--run" in sys.argv
    video = run and "--video" in sys.argv
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chromium())
        ctx = b.new_context(viewport={"width": 1280, "height": 760},
                            record_video_dir=OUT if video else None, record_video_size={"width": 1280, "height": 760})
        page = ctx.new_page()
        if not run:
            shots = []
            for i, s in enumerate(deck["slides"]):
                page.goto(f"{url}?n={i}#s{i + 1}")
                wait_ready(page)
                auto = sum(g["len"] for g in s["timeline"] if g["auto"])
                if s["timeline"] and not s["timeline"][0]["auto"]:   # click-built slides: play every group
                    for _ in s["timeline"]:
                        page.keyboard.press("ArrowRight")
                        page.wait_for_timeout(300)
                # ArrowRight on an auto slide would skip; just wait for the auto group to finish
                page.wait_for_timeout(min(auto, 9000) + 600)
                f = os.path.join(OUT, f"s{i + 1:02d}.png")
                page.locator("#stage").screenshot(path=f)
                shots.append(f)
            tw, th = 480, 270
            sheet = Image.new("RGB", (tw * 4, th * ((len(shots) + 3) // 4)), (20, 20, 20))
            for i, f in enumerate(shots):
                sheet.paste(Image.open(f).convert("RGB").resize((tw, th)), ((i % 4) * tw, (i // 4) * th))
                ImageDraw.Draw(sheet).text(((i % 4) * tw + 6, (i // 4) * th + 4), str(i + 1), fill=(255, 80, 80))
            sheet.save(os.path.join(OUT, "sheet.jpg"), quality=85)
            print("sheet", os.path.join(OUT, "sheet.jpg"))
        else:
            page.goto(url + "#s1")
            wait_ready(page)
            n = len(deck["slides"])
            # a presenter clicks only on slides that wait for a click (no advance_after)
            waits = [i for i, s in enumerate(deck["slides"])
                     if not (s["transition"] and s["transition"]["advance_after"] is not None)]
            cur = lambda: int(page.inner_text("#count").split("/")[0]) - 1
            import time
            log, t, t0, seen = [], 0, time.time(), -1
            while True:
                i = cur()
                if i != seen:
                    log.append(f"{time.time() - t0:6.1f}s  slide {i + 1}" + ("" if i in waits else "  (auto)"))
                    seen = i
                s = deck["slides"][i]
                if i in waits:
                    auto = sum(g["len"] for g in s["timeline"] if g["auto"])
                    page.wait_for_timeout(max(2500, min(auto, 9000) + 1500) + (s["transition"] or {}).get("dur", 0))
                    if i == n - 1:
                        break
                    page.keyboard.press("ArrowRight")
                    page.wait_for_timeout(200)
                    if cur() == i:   # the click played the next build group instead
                        continue
                else:
                    page.wait_for_timeout(250)
                t += 1
                if t > 2000:
                    raise SystemExit("stuck at slide %d" % (i + 1))
            print("\n".join(log))
            if video:
                vid = page.video.path()
                ctx.close()
                dst = os.path.join(OUT, "run.webm")
                shutil.move(vid, dst)
                print("video", dst)
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
