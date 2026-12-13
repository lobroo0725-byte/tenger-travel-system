import io
import unittest
from unittest.mock import patch

import speech_to_text


class SpeechToTextTests(unittest.TestCase):
    def test_sends_audio_to_chimege_and_returns_transcript(self):
        response = io.BytesIO("Аяллын үнэ хэд вэ?".encode("utf-8"))
        with patch.object(speech_to_text, "CHIMEGE_TOKEN", "test-token"), \
                patch.object(speech_to_text, "open_https", return_value=response) as open_https:
            result = speech_to_text.transcribe(b"x" * speech_to_text.MIN_AUDIO_BYTES)

        request = open_https.call_args.args[0]
        self.assertEqual(result, "Аяллын үнэ хэд вэ?")
        self.assertEqual(request.full_url, speech_to_text.CHIMEGE_URL)
        self.assertEqual(request.get_header("Token"), "test-token")
        self.assertEqual(request.data, b"x" * speech_to_text.MIN_AUDIO_BYTES)

    def test_requires_server_side_token(self):
        with patch.object(speech_to_text, "CHIMEGE_TOKEN", ""):
            with self.assertRaises(speech_to_text.TranscriptionError):
                speech_to_text.transcribe(b"x" * speech_to_text.MIN_AUDIO_BYTES)

    def test_rejects_audio_above_provider_limit(self):
        with patch.object(speech_to_text, "CHIMEGE_TOKEN", "test-token"):
            with self.assertRaises(speech_to_text.TranscriptionError) as error:
                speech_to_text.transcribe(b"x" * (speech_to_text.MAX_AUDIO_BYTES + 1))

        self.assertEqual(error.exception.status, 413)


if __name__ == "__main__":
    unittest.main()
