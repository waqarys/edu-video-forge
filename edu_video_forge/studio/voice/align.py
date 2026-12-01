"""Whisper word timestamps (mlx-whisper on Apple Silicon, faster-whisper CUDA/CPU elsewhere) + script matching. Adapted from waqarys/eduvid-pipeline-mac (voice/align.py)."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
        "seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if n < 1000:
        return _ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + num_words(n % 100))
    return str(n)


def norm_tokens(text: str) -> list[str]:
    text = text.lower().replace("²", " squared").replace("o(n)", "o of n").replace("->", " ").replace("%", " percent").replace("+", " plus ").replace("=", " equals ")
    text = re.sub(r"(\d)-(\d)", r"\1 \2", text)
    out = []
    for tok in re.findall(r"[a-z]+(?:'[a-z]+)?|\d+", text):
        if tok.isdigit():
            out += num_words(int(tok)).split()
        else:
            out.append(tok.replace("'", ""))
    return out


_MODEL_CACHE: dict = {}
_CPU_MODEL = "small.en"          # faster-whisper model name (set from cfg.asr.model)
_DEVICE = ("cpu", "int8")         # faster-whisper (device, compute_type) (set from gpu.asr_device(cfg))


def available() -> str | None:
    """Which ASR backend this machine has: 'mlx' (Mac GPU), 'cpu' (faster-whisper, CUDA or CPU) or None."""
    import importlib.util as u
    if u.find_spec("mlx_whisper"):
        return "mlx"
    if u.find_spec("faster_whisper"):
        return "cpu"
    return None


def transcribe(wav, model: str, language: str = "en", words: bool = True) -> dict:
    """mlx-whisper on the Mac GPU; faster-whisper elsewhere (CUDA float16 on the RTX laptop, CPU int8 otherwise).
    Same dict shape either way."""
    try:
        import mlx_whisper
    except ImportError:
        return _transcribe_cpu(wav, language, words)
    return mlx_whisper.transcribe(str(wav), path_or_hf_repo=model, language=language, word_timestamps=words,
                                  condition_on_previous_text=False, verbose=None)


def _transcribe_cpu(wav, language, words):
    from ..gpu import register_cuda_dlls
    register_cuda_dlls()
    from faster_whisper import WhisperModel
    key = ("fw", _CPU_MODEL, *_DEVICE)
    m = _MODEL_CACHE.get(key)
    if m is None:
        dev, ct = _DEVICE
        try:
            m = WhisperModel(_CPU_MODEL, device=dev, compute_type=ct)
        except Exception as e:            # missing cuBLAS/cuDNN, out of VRAM, ... -> CPU int8
            if dev == "cpu":
                raise
            import logging
            logging.getLogger("forge").warning("faster-whisper on %s/%s failed (%s); using CPU int8", dev, ct, str(e)[:200])
            m = WhisperModel(_CPU_MODEL, device="cpu", compute_type="int8")
        _MODEL_CACHE[key] = m
    import subprocess

    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    segs, _ = m.transcribe(np.frombuffer(pcm, np.float32), language=language, word_timestamps=words, condition_on_previous_text=False)
    out = []
    for s in segs:
        out.append({"text": s.text, "start": s.start, "end": s.end,
                    "words": [{"word": w.word, "start": w.start, "end": w.end} for w in (s.words or [])]})
    return {"text": " ".join(s["text"] for s in out), "segments": out}


def word_list(result: dict) -> list[dict]:
    out = []
    for seg in result.get("segments", []):
        for w in seg.get("words", []) or []:
            for t in norm_tokens(w["word"]):
                out.append({"w": t, "start": float(w["start"]), "end": float(w["end"])})
    return out


def match_lines(words: list[dict], lines: list[str]) -> list[dict | None]:
    """For each script line return {start, end, coverage} from the ASR words it matched (None if not found)."""
    script, owner = [], []
    for i, line in enumerate(lines):
        toks = norm_tokens(line)
        script += toks
        owner += [i] * len(toks)
    sm = SequenceMatcher(None, script, [w["w"] for w in words], autojunk=False)
    hits: dict[int, list[int]] = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            hits.setdefault(owner[a + k], []).append(b + k)
    res = []
    for i, line in enumerate(lines):
        idx = hits.get(i)
        n_tok = max(1, len(norm_tokens(line)))
        if not idx or len(idx) / n_tok < 0.4:
            res.append(None)
            continue
        res.append({"start": words[min(idx)]["start"], "end": words[max(idx)]["end"], "coverage": round(len(idx) / n_tok, 2)})
    return res


def wer(ref: str, hyp: str) -> float:
    r, h = norm_tokens(ref), norm_tokens(hyp)
    if not r:
        return 0.0 if not h else 1.0
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev, d[j] = d[j], cur
    return d[len(h)] / len(r)
