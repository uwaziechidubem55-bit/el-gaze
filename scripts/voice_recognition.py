"""Local ECAPA-TDNN speaker verification. Raw audio is never persisted."""
from __future__ import annotations
import json, math, os, tempfile, threading
from pathlib import Path

MODEL_SOURCE = "speechbrain/spkrec-ecapa-voxceleb"
MODEL_REVISION = "0f99f2d0ebe89ac095bcc5903c4dd8f72b367286"
MATCH_THRESHOLD = 0.25  # conservative starting point; never suitable as sole authentication
MAX_AUDIO_BYTES = 2_000_000
_MODEL_CACHE = None
_MODEL_LOCK = threading.Lock()


def profile_path() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "el-gaze" / "voice" / "speaker-profile.json"


def _load_model():
    global _MODEL_CACHE
    with _MODEL_LOCK:
        if _MODEL_CACHE is not None:
            return _MODEL_CACHE
        return _load_model_uncached()


def _load_model_uncached():
    global _MODEL_CACHE
    import sys
    runtime = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "el-gaze" / "speaker-recognition" / ".venv" / "lib"
    for package_dir in runtime.glob("python*/site-packages"):
        if str(package_dir) not in sys.path:
            sys.path.insert(0, str(package_dir))
    try:
        import torch
        import torchaudio
        from speechbrain.inference.speaker import EncoderClassifier
    except ImportError as exc:
        raise RuntimeError("Local speaker model is not installed. Run `el-gaze setup install speaker-recognition`.") from exc
    cache = profile_path().parent / "model"
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    classifier = EncoderClassifier.from_hparams(source=MODEL_SOURCE, savedir=str(cache), revision=MODEL_REVISION, run_opts={"device": "cpu"})
    _MODEL_CACHE = (torch, torchaudio, classifier)
    return _MODEL_CACHE


def _embedding(wav: bytes) -> list[float]:
    if not isinstance(wav, bytes) or not 44 <= len(wav) <= MAX_AUDIO_BYTES:
        raise ValueError("Voice sample must be a WAV audio clip no larger than 2 MB.")
    torch, torchaudio, model = _load_model()
    fd, name = tempfile.mkstemp(prefix="el-gaze-voice-", suffix=".wav")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(wav)
        signal, rate = torchaudio.load(name)
        if rate != 16000:
            signal = torchaudio.functional.resample(signal, rate, 16000)
        if signal.ndim != 2 or signal.shape[0] < 1 or signal.shape[1] < 32000 or signal.shape[1] > 16000 * 20:
            raise ValueError("Record 2 to 20 seconds of clear speech.")
        signal = signal.mean(dim=0, keepdim=True)
        with torch.no_grad():
            vector = model.encode_batch(signal).reshape(-1).float().cpu().tolist()
        norm = math.sqrt(sum(x*x for x in vector)) or 1.0
        return [round(x / norm, 8) for x in vector]
    finally:
        try: os.unlink(name)
        except OSError: pass


def enroll(wav: bytes) -> dict:
    vector = _embedding(wav)
    target = profile_path(); target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    payload = json.dumps({"version": 1, "model": MODEL_SOURCE, "revision": MODEL_REVISION, "embedding": vector}, separators=(",", ":"))
    fd, temporary = tempfile.mkstemp(prefix=".speaker-profile-", dir=target.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(payload); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, target)
        os.chmod(target, 0o600)
    finally:
        try: os.unlink(temporary)
        except OSError: pass
    return {"enrolled": True, "model": MODEL_SOURCE, "embeddingDimensions": len(vector), "rawAudioStored": False}


def verify(wav: bytes) -> dict:
    target = profile_path()
    try: profile = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError as exc: raise ValueError("No voice profile enrolled on this device.") from exc
    if profile.get("version") != 1 or profile.get("model") != MODEL_SOURCE or profile.get("revision") != MODEL_REVISION or not isinstance(profile.get("embedding"), list):
        raise ValueError("Saved speaker profile is invalid; delete it and enroll again.")
    current = _embedding(wav); reference = profile["embedding"]
    if len(reference) != len(current): raise ValueError("Saved speaker profile model dimensions do not match.")
    score = sum(float(a)*b for a,b in zip(reference,current))
    return {"matched": score >= MATCH_THRESHOLD, "similarity": round(score, 4), "threshold": MATCH_THRESHOLD, "model": MODEL_SOURCE, "rawAudioStored": False, "securityNote": "Speaker verification is probabilistic and vulnerable to replay/deepfake attacks; do not use as sole authentication."}


def delete_profile() -> bool:
    target = profile_path()
    try: target.unlink(); return True
    except FileNotFoundError: return False


def profile_status() -> dict:
    return {"enrolled": profile_path().is_file(), "model": MODEL_SOURCE, "available": _dependencies_available()}


def _dependencies_available() -> bool:
    import sys
    runtime = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "el-gaze" / "speaker-recognition" / ".venv" / "lib"
    for package_dir in runtime.glob("python*/site-packages"):
        if str(package_dir) not in sys.path: sys.path.insert(0, str(package_dir))
    try:
        import torch, torchaudio
        from speechbrain.inference.speaker import EncoderClassifier
        return True
    except ImportError:
        return False
