from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


class DashboardSmokeTests(unittest.TestCase):
    def test_dashboard_renders_without_streamlit_exceptions(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertEqual(len(app.exception), 0, [str(item.message) for item in app.exception])
        self.assertTrue(any("APL Logistics" in title.value for title in app.title))


if __name__ == "__main__":
    unittest.main()
