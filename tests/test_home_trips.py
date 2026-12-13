import unittest
from unittest.mock import patch

from server import render_home


class HomeTripsTests(unittest.TestCase):
    @patch("server.get_trips", side_effect=RuntimeError("Supabase unavailable"))
    def test_shows_example_trips_when_supabase_is_unavailable(self, _get_trips):
        page = render_home()

        self.assertIn("Supabase холболтгүй тул жишээ аяллуудыг харуулж байна.", page)
        self.assertIn("Говийн гайхамшиг", page)
        self.assertIn("Хөвсгөл нуурын амралт", page)
        self.assertIn("Тэрэлжийн амралт", page)
        self.assertEqual(page.count('<article class="card trip-card">'), 3)


if __name__ == "__main__":
    unittest.main()
