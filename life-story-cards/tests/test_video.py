"""竖版视频模块单元测试（不真正编码视频）。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
for p in (SCRIPTS, SCRIPTS / "video"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import record as video  # noqa: E402
import scenes  # noqa: E402

FINAL_SPEC = ROOT / "examples" / "yuan-longping" / "spec.json"


def load_example():
    with open(FINAL_SPEC, "r", encoding="utf-8") as f:
        return json.load(f)


class VideoPlanTests(unittest.TestCase):
    def test_compute_plan_math(self):
        spec = load_example()
        glide = 0.6
        items, total = video.compute_plan(spec, glide=glide)
        self.assertEqual(len(items), 15)
        self.assertAlmostEqual(items[0]["arrive"], 0.0, places=3)
        for i in range(1, len(items)):
            self.assertAlmostEqual(items[i]["arrive"], items[i - 1]["leave"] + glide, places=2)
        self.assertAlmostEqual(total, items[-1]["leave"], places=2)
        n = len(items)
        self.assertAlmostEqual(items[0]["input_dur"], items[0]["hold"] + glide, places=2)
        self.assertAlmostEqual(items[1]["input_dur"], items[1]["hold"] + 2 * glide, places=2)
        self.assertAlmostEqual(items[n - 1]["input_dur"], items[n - 1]["hold"] + glide, places=2)

    def test_hold_override_and_scale(self):
        spec = load_example()
        spec["pages"][2]["hold"] = 1.5
        items, _ = video.compute_plan(spec, glide=0.5, hold_scale=2.0)
        self.assertAlmostEqual(items[2]["hold"], 1.5, places=2)
        base, _ = video.compute_plan(load_example(), glide=0.6, hold_scale=1.0)
        scaled, _ = video.compute_plan(load_example(), glide=0.6, hold_scale=0.5)
        self.assertAlmostEqual(scaled[0]["hold"], base[0]["hold"] * 0.5, places=1)

    def test_default_hold_bounds(self):
        self.assertGreaterEqual(video.default_hold("chapter", 0), 3.2)
        self.assertLessEqual(video.default_hold("event", 999), 12.0)
        self.assertGreater(video.default_hold("event", 80), video.default_hold("event", 10))

    def test_ffmpeg_command_shape(self):
        spec = load_example()
        items, _ = video.compute_plan(spec, glide=0.6)
        pngs = [Path(f"{i + 1:02d}.png") for i in range(len(items))]
        cmd = video.build_ffmpeg_cmd(pngs, items, Path("out.mp4"), glide=0.6, fps=30,
                                     width=1080, height=1440, crf=18)
        joined = " ".join(cmd)
        self.assertEqual(cmd.count("-loop"), len(items))
        self.assertEqual(joined.count("xfade="), len(items) - 1)
        self.assertIn("xfade=transition=slideup", joined)
        self.assertIn("scale=1080:1440", joined)
        self.assertIn("-c:v libx264", joined)
        self.assertIn("-pix_fmt yuv420p", joined)
        self.assertIn("-an", cmd)
        self.assertIn(f"offset={items[0]['leave']:.3f}", joined)

    def test_beats_file(self):
        items, total = video.compute_plan(load_example())
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "beats.txt"
            video.write_beats(p, items, total, 1080, 1440, 30)
            text = p.read_text(encoding="utf-8")
            self.assertIn("总时长", text)
            self.assertIn("袁隆平", text)
            self.assertIn("15 页", text)

    def test_cover_write(self):
        try:
            from PIL import Image
        except Exception:
            self.skipTest("需要 Pillow")
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td) / "01.png"
            Image.new("RGB", (108, 144), (200, 100, 50)).save(raw)
            cover = video.write_cover(raw, Path(td) / "demo.mp4")
            self.assertEqual(cover.name, "demo-cover.jpg")
            self.assertTrue(cover.exists() and cover.stat().st_size > 0)

    def test_video_mode_hides_swipe_hints(self):
        spec = load_example()
        html_img = scenes.build_document(spec, str(FINAL_SPEC.parent), video=False)
        html_vid = scenes.build_document(spec, str(FINAL_SPEC.parent), video=True)
        self.assertIn("<body>\n", html_img)
        self.assertNotIn('<body class="video">', html_img)
        self.assertIn('<body class="video">', html_vid)
        self.assertIn("body.video .cover-foot .swipe", html_vid)
        self.assertIn("foot-right hint", html_vid)

    def test_motion_script_only_in_video_mode(self):
        spec = load_example()
        html_img = scenes.build_document(spec, str(FINAL_SPEC.parent), video=False)
        html_vid = scenes.build_document(spec, str(FINAL_SPEC.parent), video=True)
        self.assertNotIn("window.__initMotion", html_img)
        self.assertIn("window.__initMotion", html_vid)
        self.assertIn("window.__seek", html_vid)
        self.assertIn("__initMotion", html_vid)

    def test_build_schedule(self):
        items, total = video.compute_plan(load_example())
        sched = video.build_schedule(items)
        self.assertEqual(sched["height"], 1440)
        self.assertEqual(len(sched["pages"]), 15)
        self.assertEqual(set(sched["pages"][0].keys()), {"arrive", "leave", "hold"})
        self.assertAlmostEqual(sched["pages"][0]["leave"], items[0]["leave"], places=2)

    def test_smooth_ffmpeg_cmd(self):
        cmd = video.build_smooth_ffmpeg_cmd(Path("out.mp4"), fps=30, width=1080, height=1440)
        joined = " ".join(cmd)
        self.assertIn("-f image2pipe", joined)
        self.assertIn("-vcodec mjpeg", joined)
        self.assertIn("in_range=full:out_range=tv", joined)
        self.assertIn("format=yuv420p", joined)
        self.assertIn("-c:v libx264", joined)
        self.assertIn("-an", cmd)
        cmd2 = video.build_smooth_ffmpeg_cmd(Path("out.mp4"), fps=30, width=750, height=1000)
        self.assertIn("scale=750:1000:flags=lanczos", " ".join(cmd2))

    def test_plan_cli(self):
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "video" / "record.py"), str(FINAL_SPEC), "--plan"],
            capture_output=True, text=True, encoding="utf-8", env=env,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("总时长", r.stdout)
        self.assertIn("15 页", r.stdout)


if __name__ == "__main__":
    unittest.main()
