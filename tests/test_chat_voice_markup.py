import unittest

from server import render_chat


class ChatVoiceMarkupTests(unittest.TestCase):
    def test_microphone_posts_audio_without_exposing_provider_token(self):
        page = render_chat([])

        self.assertIn('id="voice-button"', page)
        self.assertIn('fetch("/transcribe"', page)
        self.assertIn('id="chat-question"', page)
        self.assertNotIn("CHIMEGE_TOKEN", page)


if __name__ == "__main__":
    unittest.main()
