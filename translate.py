"""Offline OPUS-MT translation, with a separate cache for each model revision."""
from pathlib import Path
import hashlib
import re
import threading
import ctranslate2 as ct
import sentencepiece as sp

base = Path(__file__).parent
model = base / "models/opus-en-tr"
cache = base / "translations-opus-v1"
cache.mkdir(exist_ok=True)
engine = ct.Translator(str(model), device="cpu", compute_type="int8", intra_threads=4)
source = sp.SentencePieceProcessor(model_file=str(model / "source.spm"))
target = sp.SentencePieceProcessor(model_file=str(model / "target.spm"))
mutex = threading.Lock()


def segments(text):
    # Keep sentence boundaries and common English abbreviations intact.
    for sentence in re.split(r'(?<!\bMr\.)(?<!\bDr\.)(?<!\bMs\.)(?<!\bMrs\.)(?<!\b[A-Z]\.)(?<=[.!?])\s+(?=[A-Z“"])', text):
        tokens = source.encode(sentence, out_type=str)
        while len(tokens) > 350:
            end = next((i for i in range(349, 175, -1) if tokens[i] in [",", ";", ":"]), 319)
            yield tokens[:end+1] + ["</s>"]
            tokens = tokens[end+1:]
        if tokens:
            yield tokens + ["</s>"]


def translate(text):
    if not text.strip():
        return text
    path = cache / (hashlib.sha256(text.encode()).hexdigest() + ".txt")
    with mutex:
        if path.exists():
            return path.read_text("utf8")
        results = engine.translate_batch(list(segments(text)), beam_size=4,
                                         max_batch_size=8, max_decoding_length=512,
                                         repetition_penalty=1.03)
        out = " ".join(target.decode(r.hypotheses[0]) for r in results)
        if not out.strip():
            raise ValueError("Empty translation")
        temp = path.with_suffix(".tmp")
        temp.write_text(out, "utf8")
        temp.replace(path)
        return out


def localize(r):
    parts = re.split(r"\n\s*\n", r["body"])
    body = r.get("trBody") or "\n\n".join(map(translate, parts))
    return dict(r, title=r.get("trTitle") or translate(r["title"]),
                body=body, summary=r.get("trIntro") or body.split("\n")[0],
                intro=r.get("trIntro", ""),
                photos=[dict(f, caption=translate(f["caption"])) for f in r.get("photos", [])])
