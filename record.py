"""Record reproducible, synthetic model outputs for the presentation."""
import json
import re
import llm
from benchmark import ROOT, read, DOCS
from replies import options

path = ROOT / "data" / "recordings.json"
out = {"model":llm.VERSION, "extract":{}, "draft":{}}
for i in [0,1,2,5]:
    mail = read("scenarios.json")[i]["mail"]
    text = mail["subject"]+"\n"+mail["body"]
    result = llm.extract(text, re.findall(r"SML-\d+", text), re.findall(r"SK-\d+", text))
    print(i, result, flush=True)
    out["extract"][text] = result
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
for doc, policy in [("P01","SML-1042"),("P02","SML-1042"),("P03","SML-1077"),("P01","SML-1077")]:
    facts = {"policy":policy}
    passage = next(row[2] for row in DOCS if row[0]==doc)
    draft = llm.compose(facts, passage, options(doc, facts))
    out["draft"][doc+policy] = {"passage":passage,"text":draft}
    print(doc, draft, flush=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
