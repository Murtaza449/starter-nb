"""Build docs/index.html from the committed metrics files.

Run from the repo root, after work/notebooks/capstone.ipynb:
    python work/scripts/build_paper.py
"""
import json
import re

REPO = "https://github.com/Murtaza449/starter-nb"
NB = REPO + "/blob/main/work/notebooks/"

cap = json.load(open("work/outputs/capstone_metrics.json"))
w06 = json.load(open("work/outputs/w06_validation_metrics.json"))
w07 = json.load(open("work/outputs/w07_playbook_metrics.json"))
R, F, W, G = cap["results_100_splits"], cap["facts"], cap["warehouse"], cap["gain_pages"]
RULE, COMB = R["Rule (baseline)"], R["Combined ranking"]
pct = lambda v: f"{100 * v:.1f}%"

rows = ""
for name, r in R.items():
    wins = "–" if r["better"] is None else f"{r['better']:.0f} / {r['equal']:.0f} / {r['worse']:.0f}"
    cover = "–" if r["coverage"] is None else pct(r["coverage"])
    rows += (f"<tr{' class=pick' if name == 'Combined ranking' else ''}><th scope=row>{name}</th><td>{pct(r['p50'])}</td>"
             f"<td>{100 * r['p50_sd']:.1f}</td><td>{cover}</td><td>{r['auc']:.3f}</td><td>{wins}</td></tr>\n")

ACTIONS = [("Ranks well, few clicks", "Average position 1–10", "Review the title and snippet"),
           ("Seen but deep", "Average position beyond 20", "Check whether ranking is the real problem first"),
           ("Just off page one", "Average position 11–20", "Review the content and search intent"),
           ("Zero clicks", "No clicks where at least 5 were expected", "Check tracking, then the results page"),
           ("Too little evidence", "Fewer than 5 clicks expected", "Monitor only")]
groups = {g["group"]: g for g in w07["groups"]}
actions = "".join(f"<tr><th scope=row>{n}</th><td class=t>{how}</td><td class=t>{act}</td><td>{groups[n]['stayed_low']:.0%}</td>"
                  f"<td>{groups[n]['judged']:,}</td><td>{groups[n]['missed_clicks']:,.0f}</td></tr>\n" for n, how, act in ACTIONS)
floor = w06["impression_floor_test"][-1]
gb = w06["before_after"]["gradient boosting"]
c25 = next(c for c in w07["capacity"] if c["pages reviewed"] == 25)
age = {a["age_tier"]: a for a in w07["decay_by_age"]}

values = {
    "rows": rows, "actions": actions, "NB": NB, "REPO": REPO,
    "base": pct(R["Random picking"]["p50"]), "rule": pct(RULE["p50"]), "comb": pct(COMB["p50"]),
    "gain": f"{G['mean']:.0f}", "better": f"{COMB['better']:.0f}", "equal": f"{COMB['equal']:.0f}", "worse": f"{COMB['worse']:.0f}",
    "gbm": pct(R["Gradient boosting"]["p50"]), "gbm_cover": pct(R["Gradient boosting"]["coverage"]), "log_cover": pct(R["Logistic regression"]["coverage"]),
    "rule_cover": pct(RULE["coverage"]), "comb_cover": pct(COMB["coverage"]),
    "pages": f"{F['starter_pages']:,}", "allclients": F["starter_clients"], "eligible": f"{F['eligible']:,}", "judged": f"{F['judged']:,}",
    "clients": F["clients"], "ctr": f"{F['usual_ctr_pct']:.2f}%", "top3": f"{F['top3_client_share']:.0%}", "judgedbase": pct(F["base_rate"]),
    "wrows": f"{W['rows'] / 1e6:.1f} million", "wpages": f"{W['judged_pages']:,.0f}", "wclients": f"{W['clients']:.0f}",
    "wtest": f"{W['test_pages']:,.0f}", "wtestclients": f"{W['test_clients']:.0f}", "wbase": pct(W["base_rate"]),
    "wrule": pct(W["rule_p50"]), "wmodel": pct(W["model_p50"]),
    "gb_before": f"{gb['P@50 before']:.0%}", "gb_after": f"{gb['P@50 after']:.0%}",
    "leak": f"{w06['leak_test']['+ ctr_vs_tier_last (label source)']['ROC AUC']:.3f}",
    "honest": f"{w06['leak_test']['my features (honest)']['ROC AUC']:.3f}", "ctr90": f"{w06['leak_test']['+ ctr (90 days, overlaps label)']['ROC AUC']:.3f}",
    "floor_rule": f"{floor['rule P@50']:.0%}", "floor_comb": f"{floor['combined P@50']:.0%}",
    "h25": f"{c25['hours']:.0f}", "p25": f"{25 * c25['stayed low']:.0f}",
    "old": f"{age['365+']['dropped']:.0%}", "young": f"{age['91-180']['dropped']:.0%}",
    "old2": f"{age['365+']['same_client']:.0%}", "young2": f"{age['91-180']['same_client']:.0%}",
    "vers": ", ".join(f"{k} {v}" for k, v in cap["versions"].items()),
}

PAGE = open("work/scripts/paper_template.html", encoding="utf-8").read()
html = re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m.group(1)]), PAGE)
assert "{{" not in html
open("docs/index.html", "w", encoding="utf-8").write(html)
open("docs/.nojekyll", "w").close()          # serve the files exactly as they are
print(f"Wrote docs/index.html ({len(html):,} characters)")
