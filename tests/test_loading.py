import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit not installed")
class LoadingScreenTests(unittest.TestCase):
    def test_overlay_reports_progress_and_stages(self):
        from views.loading import SEGMENTS, STAGES, _html
        html = _html(28, 40, 2, "Ranking roles <against> your goals", "Scoring 171 listings", 0.2, "Tip: hi")
        self.assertIn("40%", html)
        self.assertEqual(html.count('class="ia-seg on"'), round(SEGMENTS * 0.4))
        self.assertIn("Ranking roles &lt;against&gt; your goals", html)  # labels are escaped
        self.assertIn("Scoring 171 listings", html)
        self.assertIn("animation:ia-ld-in .25s ease 0.20s both", html)  # fades in only after a short wait
        for name in STAGES:
            self.assertIn(name, html)
        self.assertEqual(html.count('class="done"'), 2)

    def test_later_steps_continue_the_fade(self):
        from views.loading import _html
        html = _html(40, 72, 3, "Finding alumni", "", -1.5, "Tip")
        self.assertIn("animation:ia-ld-in .25s ease -1.50s both", html)  # already visible: no restart from transparent


if __name__ == "__main__":
    unittest.main()


class BrandWaveTests(unittest.TestCase):
    def test_wave_images_are_small_and_inline(self):
        from pathlib import Path
        folder = Path(__file__).resolve().parent.parent / "static"
        for name in ("hero", "curve", "band"):
            data = (folder / f"wave-{name}.png").read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG"))
            self.assertLess(len(data), 15000)

    @unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit not installed")
    def test_loading_screen_uses_the_wave(self):
        from views.loading import _html
        self.assertIn("data:image/png;base64,", _html(0, 10, 0, "Opening", "", 0.3, "Tip"))
