import importlib.util
import pathlib
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("el_gaze_voice_recognition", ROOT / "scripts" / "voice_recognition.py")
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)


class LocalSpeakerProfileTests(unittest.TestCase):
    def test_enroll_verify_and_delete_keep_owner_only_embedding_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "speaker.json"
            with patch.object(voice, "profile_path", return_value=target), patch.object(voice, "_embedding", return_value=[0.6, 0.8]):
                result = voice.enroll(b"RIFF" + b"x" * 48)
                self.assertTrue(result["enrolled"])
                self.assertFalse(result["rawAudioStored"])
                self.assertEqual(target.stat().st_mode & 0o777, 0o600)
                match = voice.verify(b"RIFF" + b"x" * 48)
                self.assertTrue(match["matched"])
                self.assertIn("replay/deepfake", match["securityNote"])
                self.assertTrue(voice.delete_profile())
                self.assertFalse(target.exists())

    def test_verify_requires_enrollment_and_audio_is_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(voice, "profile_path", return_value=pathlib.Path(tmp) / "missing.json"):
                with self.assertRaisesRegex(ValueError, "No voice profile"):
                    voice.verify(b"RIFF" + b"x" * 48)
        with self.assertRaisesRegex(ValueError, "no larger than 2 MB"):
            voice._embedding(b"x" * (voice.MAX_AUDIO_BYTES + 1))


if __name__ == "__main__":
    unittest.main()
