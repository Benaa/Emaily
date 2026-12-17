"""Cosine similarities, cached demo queries or online CPU inference."""
from functools import lru_cache
import os
from benchmark import DOCS, CORPUS, SIGNALS, SAMPLES, report


@lru_cache(maxsize=1)
def encoder(name, revision):
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(name, revision=revision, device="cpu", trust_remote_code=False)
    return model, model.encode(CORPUS+SIGNALS, normalize_embeddings=True)


def sparse(s):
    s = s.lower()
    return {s[i:i+3] for i in range(len(s)-2)}


def lookup(body):
    result = report()
    key = result and result["winner"]
    live = os.getenv("EMAILY_DENSE") == "1"
    if key and (body in SAMPLES or live):
        item = result["results"][key]
        if live:
            model, vectors = encoder(item["model"], item["revision"])
            scores = (vectors @ model.encode(body,normalize_embeddings=True)).tolist()
            label = key
        else:
            scores = item["demo"][SAMPLES.index(body)]
            label = key+" · záznam"
    else:
        q = sparse(body)
        scores = [len(q & s)/max(1,len(q)*len(s))**0.5 for s in map(sparse,CORPUS+SIGNALS)]
        label = "Textová shoda"
    order = sorted(range(len(DOCS)), key=lambda i:-scores[i])
    return dict(engine=label, dense=label!="Textová shoda", signal=round(max(scores[len(DOCS):]),3),
                order=[DOCS[i][0] for i in order],
                scores={d[0]:round(scores[i],3) for i,d in enumerate(DOCS)})
