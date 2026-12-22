"""life-story-cards 核心单元测试。

运行：
    python -m unittest discover -s tests -v
    uv run --with playwright python -m unittest discover -s tests -v   # 含端到端检查
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import blocks as B  # noqa: E402
import generate_art as art  # noqa: E402
import icons  # noqa: E402
import render  # noqa: E402
import scenes  # noqa: E402
from spec import hanzi_count, validate, prepare  # noqa: E402

EXAMPLE = ROOT / "examples" / "yuan-longping" / "spec.vector.json"
FINAL_SPEC = ROOT / "examples" / "yuan-longping" / "spec.json"
PROMPTS_DIR = ROOT / "examples" / "yuan-longping" / "prompts"


def load_example():
    with open(EXAMPLE, "r", encoding="utf-8") as f:
        return json.load(f)


def minimal_spec():
    return {
        "person": "测试人物",
        "theme": "ink",
        "meta": {"birth": 1960.2, "end": 2020.8, "life_line": "一句话", "route": ["甲", "乙"]},
        "phases": [
            {"id": "a", "name": "少年", "to": 1980.5},
            {"id": "b", "name": "工作", "to": 2020.8},
        ],
        "pages": [
            {"type": "cover"},
            {"type": "chapter", "phase": "a", "lines": ["第一段"]},
            {"type": "event", "at": 1970.5, "title": "一件事", "blocks": [{"type": "text", "lines": ["写点字"]}]},
            {"type": "event", "at": 1990.5, "title": "另一件", "blocks": [{"type": "stat", "items": [{"num": "1", "label": "件"}]}]},
            {"type": "quote", "text": "一句话"},
            {"type": "ending", "title": "结尾"},
        ],
    }


class ValidateTests(unittest.TestCase):
    def test_example_is_valid(self):
        errors, warnings = validate(load_example(), str(EXAMPLE.parent), icons.ICON_NAMES)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_minimal_spec_valid(self):
        errors, _ = validate(minimal_spec(), base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertEqual(errors, [])

    def test_too_many_pages(self):
        spec = load_example()
        spec["pages"] = spec["pages"][:-1] + [{"type": "event", "at": 1950, "title": "补页", "blocks": [{"type": "text", "text": "字"}]}] * 6 + spec["pages"][-1:]
        errors, _ = validate(spec, str(EXAMPLE.parent), icons.ICON_NAMES)
        self.assertTrue(any("18" in e for e in errors))

    def test_missing_cover_and_ending(self):
        spec = minimal_spec()
        spec["pages"] = spec["pages"][1:-1]
        errors, _ = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertTrue(any("cover" in e for e in errors))
        self.assertTrue(any("ending" in e for e in errors))

    def test_unknown_theme_and_block(self):
        spec = minimal_spec()
        spec["theme"] = "neon"
        spec["pages"][2]["blocks"] = [{"type": "unknown"}]
        errors, _ = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertTrue(any("theme" in e for e in errors))
        self.assertTrue(any("unknown" in e for e in errors))

    def test_dense_page_is_error(self):
        spec = minimal_spec()
        spec["pages"][2]["blocks"] = [{"type": "text", "lines": ["字" * 130]}]
        errors, _ = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertTrue(any("汉字" in e for e in errors))

    def test_monotone_warning(self):
        spec = minimal_spec()
        spec["pages"][2]["blocks"] = [{"type": "text", "text": "只有字"}]
        spec["pages"][3]["blocks"] = [{"type": "text", "text": "还是只有字"}]
        errors, warnings = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertEqual(errors, [])
        self.assertTrue(any("MONOTONE" in w for w in warnings))

    def test_publish_title_limit(self):
        spec = minimal_spec()
        spec["publish"] = {"title": "字" * 21, "body": "正文"}
        errors, _ = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertTrue(any("20" in e for e in errors))

    def test_icons_must_exist(self):
        spec = minimal_spec()
        spec["pages"][2]["blocks"] = [{"type": "icons", "items": [{"icon": "nope", "label": "不存在"}]}]
        errors, _ = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertTrue(any("nope" in e for e in errors))

    def test_missing_image_is_error(self):
        spec = minimal_spec()
        spec["pages"][2]["blocks"] = [{"type": "image", "src": "no-such-file.png"}]
        errors, _ = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertTrue(any("找不到文件" in e for e in errors))

    def test_bad_cover_shape_is_error(self):
        spec = minimal_spec()
        spec["pages"][0]["count"] = "九十一岁"
        errors, _ = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertTrue(any("cover.count" in e for e in errors))

    def test_cover_image_missing_file_is_error(self):
        spec = minimal_spec()
        spec["pages"][0]["image"] = {"src": "no-such-cover.png"}
        errors, _ = validate(spec, base_dir=".", icon_names=icons.ICON_NAMES)
        self.assertTrue(any("cover.image" in e for e in errors))


class PrepareTests(unittest.TestCase):
    def test_phase_ranges_and_colors(self):
        sp = prepare(load_example())
        phases = sp["phases"]
        self.assertEqual(phases[0]["from"], sp["meta"]["birth"])
        self.assertEqual(phases[1]["from"], phases[0]["to"])
        self.assertTrue(all(p.get("color") for p in phases))
        self.assertEqual(phases[-1]["to"], sp["meta"]["end"])

    def test_event_age_and_phase(self):
        sp = prepare(load_example())
        events = [p for p in sp["pages"] if p["type"] == "event"]
        first = events[0]
        self.assertEqual(first["_phase"]["id"], "study")
        self.assertEqual(first["_age"], int(first["at"] - sp["meta"]["birth"]))

    def test_cover_defaults(self):
        sp = prepare(minimal_spec())
        cover = sp["pages"][0]
        self.assertEqual(cover["name"], "测试人物")
        self.assertEqual(cover["_span"], "1960—2020")
        self.assertEqual(cover["count"]["value"], 60)


class RenderTests(unittest.TestCase):
    def test_build_document_has_all_pages(self):
        spec = load_example()
        pages, _ = scenes.build_pages(spec, str(EXAMPLE.parent))
        self.assertEqual(len(pages), len(spec["pages"]))
        html = scenes.build_document(spec, str(EXAMPLE.parent))
        self.assertEqual(html.count('<article class="page'), len(spec["pages"]))
        self.assertIn("袁隆平", html)
        self.assertIn("回到稻田", html)

    def test_cover_image_renders_data_uri(self):
        spec = load_example()
        spec["pages"][0]["image"] = {
            "src": "assets/cover-rice-field.jpg",
            "alt": "金色稻田",
            "height": 420,
            "ai_generated": True,
        }
        html = scenes.build_document(spec, str(EXAMPLE.parent))
        self.assertIn('class="cover-art"', html)
        self.assertIn("data:image/jpeg;base64,", html)
        self.assertIn('class="ai-badge">AI 生成', html)

    def test_image_block_ai_badge(self):
        ctx = {"meta": {"birth": 1960.0, "end": 1970.0}, "theme": "ink",
               "base_dir": str(EXAMPLE.parent)}
        html = B.render_block({
            "type": "image", "src": "assets/single-rice-plant.jpg",
            "height": 300, "caption": "场景示意", "ai_generated": True,
        }, ctx)
        self.assertIn('class="ai-badge"', html)
        self.assertIn("data:image/jpeg;base64,", html)

    def test_final_hybrid_spec_is_valid(self):
        final_path = FINAL_SPEC
        spec = json.loads(final_path.read_text(encoding="utf-8"))
        errors, warnings = validate(spec, str(final_path.parent), icons.ICON_NAMES)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        assets = render._ai_assets(spec)
        self.assertEqual([p for p, _, _ in assets], [1, 4, 6, 8])

    def test_manifest_and_publish_note(self):
        final_path = FINAL_SPEC
        spec = json.loads(final_path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            manifest = render._write_manifest(spec, out)
            self.assertIsNotNone(manifest)
            text = manifest.read_text(encoding="utf-8")
            self.assertIn("cover-rice-field.jpg", text)
            self.assertIn("school-hunan.jpg", text)
            self.assertIn("single-rice-plant.jpg", text)
            self.assertIn("wild-rice-hainan.jpg", text)
            self.assertIn("引语：", text)
            publish = render._write_publish(spec, out)
            self.assertIn("第 01、04、06、08 页含 AI 生成场景插画", publish.read_text(encoding="utf-8"))

    def test_hanzi_count(self):
        self.assertEqual(hanzi_count("你好，abc 123 世界"), 4)

    def test_life_grid_renders_years(self):
        ctx = {"meta": {"birth": 1960.0, "end": 1969.0}, "theme": "ink", "base_dir": ""}
        html = B.render_block({"type": "life_grid", "from": 1962, "to": 1965, "note": "走了 {n} 年"}, ctx)
        self.assertEqual(html.count('class="cell past"'), 2)
        self.assertEqual(html.count('class="cell on"'), 4)
        self.assertEqual(html.count('class="cell future"'), 4)
        self.assertIn("走了 3 年", html)

    def test_bars_and_compare(self):
        ctx = {"meta": {"birth": 1960.0, "end": 1969.0}, "theme": "ink", "base_dir": ""}
        bars = B.render_block({"type": "bars", "items": [{"label": "A", "value": 50}, {"label": "B", "value": 100}]}, ctx)
        self.assertIn("height:50.0%", bars)
        self.assertIn("height:100.0%", bars)
        cmp = B.render_block({"type": "compare", "items": [{"label": "A", "value": 1}, {"label": "B", "value": 4}]}, ctx)
        self.assertIn("width:25.0%", cmp)

    def test_html_only_render_cli(self):
        with tempfile.TemporaryDirectory() as td:
            rc = render.render(str(EXAMPLE), td, html_only=True, sheet=False, no_check=True, strict=True)
            self.assertEqual(rc, 0)
            html_path = Path(td) / "cards.html"
            self.assertTrue(html_path.exists())
            self.assertIn('data-type="ending"', html_path.read_text(encoding="utf-8"))

    def test_strict_fails_on_warnings(self):
        spec = minimal_spec()
        spec["pages"][2]["blocks"] = [{"type": "text", "text": "只有字"}]
        spec["pages"][3]["blocks"] = [{"type": "text", "text": "还是只有字"}]
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "warn.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(render.render(str(sp), td, html_only=True, sheet=False, no_check=True, strict=False), 0)
            self.assertEqual(render.render(str(sp), td, html_only=True, sheet=False, no_check=True, strict=True), 1)


class GenerateArtTests(unittest.TestCase):
    def test_build_payload(self):
        payload = art.build_payload({"prompt": "rice field", "size": "2K", "ratio": "21:9"}, "m1")
        self.assertEqual(payload["model"], "m1")
        self.assertEqual(payload["size"], "2K")
        self.assertEqual(payload["ratio"], "21:9")
        self.assertEqual(payload["extra_body"]["response_format"], "url")
        payload2 = art.build_payload({"prompt": "x", "model": "m2", "image": ["https://a/b.png"]}, "m1")
        self.assertEqual(payload2["model"], "m2")
        self.assertEqual(payload2["extra_body"]["image"], ["https://a/b.png"])

    def test_output_path(self):
        p = art.output_path({"out": "a.jpg", "out_dir": "assets"}, Path("x.json"), None)
        self.assertEqual(p.as_posix(), "assets/a.jpg")
        p2 = art.output_path({}, Path("foo.json"), "tmp")
        self.assertEqual(p2.as_posix(), "tmp/foo.png")
        p3 = art.output_path({"out": "a.jpg", "out_dir": "assets"}, Path("x.json"), "override")
        self.assertEqual(p3.as_posix(), "override/a.jpg")

    def test_collect_prompt_files(self):
        files = art.collect_prompt_files([str(PROMPTS_DIR)])
        self.assertEqual(len(files), 4)
        names = {f.name for f in files}
        self.assertIn("cover.json", names)

    def test_convert_image_resizes(self):
        try:
            from PIL import Image
        except Exception:
            self.skipTest("需要 Pillow")
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td) / "raw.png"
            out = Path(td) / "out.jpg"
            Image.new("RGB", (400, 200), (200, 100, 50)).save(raw)
            art.convert_image(raw, out, width=200, quality=90)
            with Image.open(out) as im:
                self.assertEqual(im.size, (200, 100))
            self.assertTrue(out.exists() and out.stat().st_size > 0)

    def test_dry_run_cli_without_key(self):
        env = dict(os.environ)
        env.pop("AGNES_API_KEY", None)
        env.pop("AI_IMAGE_API_KEY", None)
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "generate_art.py"), str(PROMPTS_DIR), "--dry-run"],
            capture_output=True, text=True, encoding="utf-8", env=env,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("[dry-run]", r.stdout)
        self.assertIn("apihub.agnes-ai.com/v1/images/generations", r.stdout)
        self.assertIn("4 个提示词", r.stdout)


def _playwright_available():
    try:
        import playwright  # noqa: F401
        return True
    except Exception:
        return False


@unittest.skipUnless(_playwright_available(), "需要 playwright（uv run --with playwright ...）")
class EndToEndTests(unittest.TestCase):
    def test_example_passes_browser_check(self):
        import check as checker

        with tempfile.TemporaryDirectory() as td:
            rc = render.render(str(EXAMPLE), td, html_only=True, sheet=False, no_check=True, strict=True)
            self.assertEqual(rc, 0)
            html_path = Path(td) / "cards.html"
            result = checker.collect(str(html_path))
            self.assertEqual(result["pageCount"], 15)
            errors = [i for i in result["issues"] if i["level"] == "error"]
            warnings = [i for i in result["issues"] if i["level"] != "error"]
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])


if __name__ == "__main__":
    unittest.main()
