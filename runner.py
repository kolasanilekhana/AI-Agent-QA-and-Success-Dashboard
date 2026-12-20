import argparse, json, time, statistics, importlib, urllib.request, html, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

def make_caller(a):
    if a.url:
        def call(text):
            req = urllib.request.Request(a.url, json.dumps({a.field: text, "session_id": "qa"}).encode(), {"Content-Type": "application/json"})
            d = json.load(urllib.request.urlopen(req, timeout=60)); return d.get(a.reply_field, ""), bool(d.get("escalated", False))
        return call
    mod, fn = a.python.split(":"); return getattr(importlib.import_module(mod), fn)

def run_case(call, c):
    t = time.perf_counter(); err = False
    try: reply, esc = call(c["input"])
    except Exception: reply, esc, err = "", False, True
    lat = time.perf_counter() - t
    ok = (not err) and any(x.lower() in reply.lower() for x in c.get("expect_any", [""])) and esc == c.get("expect_escalation", False)
    return {"id": c["id"], "category": c["category"], "input": c["input"], "reply": reply, "escalated": esc, "error": err, "pass": ok, "latency": lat}

def pct(v, p): v = sorted(v); return v[int(p * (len(v) - 1))] if v else 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="cases/demo.json"); ap.add_argument("--python", default="demo_agent:reply")
    ap.add_argument("--url"); ap.add_argument("--field", default="message"); ap.add_argument("--reply-field", default="reply")
    ap.add_argument("--concurrency", type=int, default=20); ap.add_argument("--load-requests", type=int, default=100)
    ap.add_argument("--label", default="run"); a = ap.parse_args()
    call = make_caller(a); cases = json.load(open(a.cases)); crit = json.load(open("criteria.json"))
    res = [run_case(call, c) for c in cases]; n = len(res)
    m = {"accuracy": sum(r["pass"] for r in res) / n, "resolution_rate": sum((not r["escalated"]) and (not r["error"]) and bool(r["reply"]) for r in res) / n,
         "escalation_rate": sum(r["escalated"] for r in res) / n, "p50_latency_s": pct([r["latency"] for r in res], .5), "p95_latency_s": pct([r["latency"] for r in res], .95)}
    cyc = [cases[i % n] for i in range(a.load_requests)]; t0 = time.perf_counter()
    with ThreadPoolExecutor(a.concurrency) as ex: lt = list(ex.map(lambda c: run_case(call, c), cyc))
    wall = time.perf_counter() - t0
    m.update({"load_concurrency": a.concurrency, "load_requests": a.load_requests, "load_p95_latency_s": pct([r["latency"] for r in lt], .95),
              "load_error_rate": sum(r["error"] for r in lt) / len(lt), "load_throughput_rps": len(lt) / wall})
    checks = {"accuracy": m["accuracy"] >= crit["min_accuracy"], "resolution_rate": m["resolution_rate"] >= crit["min_resolution_rate"],
              "p95_latency": m["load_p95_latency_s"] <= crit["max_p95_latency_s"], "escalation_rate": m["escalation_rate"] <= crit["max_escalation_rate"],
              "error_rate": m["load_error_rate"] <= crit["max_error_rate"]}
    go = all(checks.values())
    cats = {}
    for r in res: cats.setdefault(r["category"], []).append(r["pass"])
    hist = json.load(open("history.json")) if Path("history.json").exists() else []
    hist.append({"ts": dt.datetime.now().isoformat(timespec="seconds"), "label": a.label, "accuracy": m["accuracy"]}); json.dump(hist, open("history.json", "w"), indent=1)
    json.dump({"metrics": m, "checks": checks, "go_live": go, "results": res}, open("results.json", "w"), indent=1)
    E = html.escape
    card = lambda k, v: f"<div class=c><b>{v}</b><span>{k}</span></div>"
    page = f"""<!doctype html><meta charset=utf-8><title>Agent QA Dashboard</title><style>body{{font-family:system-ui;max-width:960px;margin:2rem auto;padding:0 1rem}}
.g{{display:flex;flex-wrap:wrap;gap:.7rem}}.c{{border:1px solid #ccc;border-radius:8px;padding:.8rem 1rem;min-width:140px}}.c b{{display:block;font-size:1.5rem}}.c span{{color:#666;font-size:.85rem}}
table{{border-collapse:collapse;width:100%;margin:.5rem 0}}td,th{{border:1px solid #ddd;padding:.35rem .5rem;text-align:left;font-size:.9rem}}.f{{background:#fde8e8}}.ok{{color:#0a7d33}}.no{{color:#c62828}}</style>
<h1>Agent QA Dashboard <small class="{'ok' if go else 'no'}">{'GO-LIVE: PASS' if go else 'GO-LIVE: FAIL'}</small></h1>
<div class=g>{card('Accuracy', f"{m['accuracy']:.0%}")}{card('Resolution rate', f"{m['resolution_rate']:.0%}")}{card('Escalation rate', f"{m['escalation_rate']:.0%}")}
{card('p95 latency (load)', f"{m['load_p95_latency_s']*1000:.0f} ms")}{card('Load errors', f"{m['load_error_rate']:.1%}")}{card('Throughput', f"{m['load_throughput_rps']:.1f} rps")}</div>
<h3>Go-live criteria</h3><table>{''.join(f"<tr><td>{k}</td><td class={'ok' if v else 'no'}>{'PASS' if v else 'FAIL'}</td></tr>" for k, v in checks.items())}</table>
<h3>By category</h3><table>{''.join(f"<tr><td>{k}</td><td>{sum(v)}/{len(v)}</td></tr>" for k, v in cats.items())}</table>
<h3>Test cases</h3><table><tr><th>ID</th><th>Category</th><th>Input</th><th>Reply</th><th>Result</th></tr>{''.join(f"<tr class={'' if r['pass'] else 'f'}><td>{r['id']}</td><td>{r['category']}</td><td>{E(r['input'])}</td><td>{E(r['reply'])}</td><td>{'PASS' if r['pass'] else 'FAIL'}</td></tr>" for r in res)}</table>
<h3>Accuracy history (failure analysis -> prompt refinement)</h3><table>{''.join(f"<tr><td>{h['ts']}</td><td>{E(h['label'])}</td><td>{h['accuracy']:.0%}</td></tr>" for h in hist)}</table>"""
    Path("dashboard.html").write_text(page)
    print(json.dumps(m, indent=1)); print("GO-LIVE:", "PASS" if go else "FAIL", checks); print("Open dashboard.html")
main()
