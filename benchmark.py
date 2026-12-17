"""Srovnání hustých embeddingů. Nevyžaduje spuštěný web ani LLM."""
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
MODELS = {"SBERT": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
          "BGE-M3": "BAAI/bge-m3"}
REPORT = ROOT / "benchmark.json"


def read(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


DOCS = read("postupy.json")
QUESTIONS = read("dotazy.json")
CORPUS = [title + ". " + body for _, title, body in DOCS]
SIGNALS = ["Odvezli ho na pohotovost.", "Po nárazu má zlomenou ruku.", "Přijela sanitka pro zraněného."]
SAMPLES = [s["mail"]["body"] for s in read("scenarios.json")]
FINGERPRINT = hashlib.sha256(json.dumps([DOCS, QUESTIONS, MODELS, SIGNALS, SAMPLES]).encode()).hexdigest()


def measure(scores):
    rows = []
    for (question, target), line in zip(QUESTIONS, scores, strict=True):
        order = [DOCS[i][0] for i in sorted(range(len(DOCS)), key=lambda i: -line[i])]
        rows.append(dict(query=question, expected=target, rank=order.index(target)+1, top=order[:3]))
    return dict(first=sum(r["rank"] == 1 for r in rows),
                three=sum(r["rank"] <= 3 for r in rows), rows=rows)


def report():
    if REPORT.exists():
        result = json.loads(REPORT.read_text(encoding="utf-8"))
        if result["fingerprint"] == FINGERPRINT:
            return result


def compare():
    import gc
    from sentence_transformers import SentenceTransformer
    from huggingface_hub import model_info
    scores = {}
    for key, name in MODELS.items():
        revision = model_info(name).sha
        print(name, revision, flush=True)
        model = SentenceTransformer(name, revision=revision, device="cpu", trust_remote_code=False)
        vectors = model.encode(CORPUS + [q for q, _ in QUESTIONS],
                               batch_size=8, normalize_embeddings=True)
        scores[key] = dict(model=name, revision=revision,
                           **measure(vectors[len(DOCS):] @ vectors[:len(DOCS)].T))
        demo = model.encode(SAMPLES + SIGNALS, normalize_embeddings=True)
        scores[key]["demo"] = (demo[:len(SAMPLES)] @
                                __import__("numpy").vstack([vectors[:len(DOCS)], demo[len(SAMPLES):]]).T).round(5).tolist()
        del model
        gc.collect()
        print(key, scores[key]["first"], scores[key]["three"], "/", len(QUESTIONS))
    ranking = {k: (v["first"], v["three"]) for k, v in scores.items()}
    best = [k for k in ranking if ranking[k] == max(ranking.values())]
    return dict(date=datetime.now(timezone.utc).isoformat(), count=len(QUESTIONS),
                fingerprint=FINGERPRINT, results=scores, winner=best[0] if len(best)==1 else None)


if __name__ == "__main__":
    result = compare()
    import base64, zlib
    print("REPORT64=" + base64.b64encode(zlib.compress(json.dumps(result).encode())).decode())
    tmp = REPORT.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(REPORT)
