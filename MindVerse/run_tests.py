"""MindVerse measurements for the paper. Run from the folder that contains `tutor`.

  python run_tests.py check      one lesson, to see that the key and model work
  python run_tests.py generate   Tables V, VIII, IX (MindVerse, two agents, single prompt)
  python run_tests.py grade      Tables V, X
  python run_tests.py load       Table XII
  python run_tests.py report     writes results/RESULTS.md

Every step saves as it goes. If it stops (quota, closed browser), run it again and it continues.
"""
import argparse, csv, datetime, json, os, platform, random, re, shutil, statistics as st
import subprocess, sys, threading, time, urllib.parse, urllib.request
from pathlib import Path

# ---- Edit these BEFORE the first real run, then leave them alone ----
TOPICS = ["Photosynthesis", "Python loops", "CPU scheduling in operating systems",
          "Causes of World War II", "Database normalization"]
LEVELS = ["Beginner", "Intermediate", "Advanced"]
RUNS = 1            # runs per topic and level
REPEATS = 3         # how many times each submission is graded
LOAD = {1: 5, 5: 1, 10: 1}   # users: rounds (10 requests for each row of Table XII)
LOAD_TOPICS = ["Gravity", "Volcanoes", "Binary search", "The water cycle", "Supply and demand",
               "Computer networks", "The human heart", "Electric circuits", "The French Revolution", "Probability"]
# ---------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
WORK = OUT / "work"
WORK.mkdir(parents=True, exist_ok=True)
GEN, GRADE, LOADF = OUT / "generations.jsonl", OUT / "gradings.jsonl", OUT / "load.jsonl"
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
sys.path.insert(0, str(ROOT))
FIELDS = ["introduction", "topic_1", "topic_2", "topic_3", "conclusion"]
CONFIGS = ["mindverse", "two_agents", "single_prompt"]


def rows(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []

def add(p, row):
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

def load_app():
    os.chdir(WORK)      # the app keeps its database in the current folder
    from tutor.src.tutor import api
    import importlib.metadata as md
    try: ver = md.version("crewai")
    except Exception: ver = "unknown"
    info = {"model": api.GEMINI_MODEL, "crewai": ver, "python": platform.python_version(),
            "machine": f"{platform.system()} {platform.machine()}, {os.cpu_count()} CPU cores"}
    p = OUT / "setup.json"
    old = json.loads(p.read_text()) if p.exists() else None
    if old and any(old[k] != info[k] for k in ("model", "crewai")):
        sys.exit(f"Model or CrewAI version changed since the first run ({old['model']}, {old['crewai']}).\n"
                 "Do not mix them in one paper. Rename the results folder to start again.")
    info["dates"] = sorted(set((old or {}).get("dates", [])) | {datetime.date.today().isoformat()})
    p.write_text(json.dumps(info, indent=1))
    return api

def patient(fn):
    """Wait and retry on quota or outage errors, so they are not counted as bad model output."""
    for wait in (30, 60, 120, None):
        try:
            return fn()
        except Exception as e:
            msg = str(getattr(e, "detail", "")) + " " + str(e)
            if re.search(r"API.?key|PERMISSION_DENIED|NOT_FOUND|UNAUTHENTICATED", msg, re.I):
                sys.exit(f"\nSTOPPED: key or model problem. Check tutor/.env\n{msg[:600]}")
            if not re.search(r"\b429\b|RESOURCE_EXHAUSTED|\b503\b|UNAVAILABLE|overloaded", msg, re.I):
                raise
            if wait is None:
                sys.exit(f"\nSTOPPED: Gemini quota or outage. Run the same command later to continue.\n{msg[:400]}")
            print(f"Gemini is busy or over quota, waiting {wait}s")
            time.sleep(wait)

# ---------- validity ----------
norm = lambda s: " ".join(str(s).lower().split())
norms = lambda xs: [norm(x) for x in xs] if isinstance(xs, list) else None
filled = lambda xs: isinstance(xs, list) and len(xs) > 0 and all(isinstance(x, str) and x.strip() for x in xs)

def lesson_ok(l, level):
    c = (l or {}).get("lesson_content") or {}
    return bool(l and str(l.get("lesson_name") or "").strip() and l.get("lesson_level") == level
                and all(isinstance(c.get(f), str) and c[f].strip() for f in FIELDS))

def kind(g):
    if not isinstance(g, dict): return None
    if "sentence" in g: return "blanks"
    if "tiles" in g: return "tiles"
    if "blocks" in g: return "puzzle"

def game_ok(g):
    k = kind(g)
    if k == "tiles":
        return bool(g.get("question")) and filled(g["tiles"]) and filled(g.get("answers")) and set(norms(g["answers"])) <= set(norms(g["tiles"]))
    if k == "blanks":
        return bool(g["sentence"]) and filled(g.get("blanks")) and filled(g.get("answers")) and len(g["blanks"]) == len(g["answers"]) and all(b in g["sentence"] for b in g["blanks"])
    if k == "puzzle":
        return filled(g["blocks"]) and len(g["blocks"]) > 1 and filled(g.get("correct_order")) and sorted(norms(g["blocks"])) == sorted(norms(g["correct_order"]))
    return False

def key_ok(g, ev):
    key = (ev or {}).get("answer_key") if isinstance(ev, dict) else None
    if not isinstance(key, dict) or not game_ok(g): return False
    f = "correct_order" if kind(g) == "puzzle" else "answers"
    a, b = norms(key.get(f)), norms(g[f])
    return a is not None and (sorted(a) == sorted(b) if kind(g) == "tiles" else a == b)

# ---------- generation ----------
def usage(llm):
    try:
        u = llm.get_token_usage_summary()
        return [u.prompt_tokens, u.completion_tokens, u.total_tokens]
    except Exception:
        return None

SINGLE = """Create a detailed {level} lesson on {topic}, one educational game based on the lesson, and the answer key.
Return STRICT JSON ONLY:
{{"lesson_name": "string", "lesson_level": "{level}",
 "lesson_content": {{"introduction": "string", "topic_1": "string", "topic_2": "string", "topic_3": "string", "conclusion": "string"}},
 "game_data": one of
   {{"question": "string", "tiles": ["string"], "answers": ["string"]}}
   {{"sentence": "string with <BLANK_1>, <BLANK_2> placeholders", "blanks": ["<BLANK_1>", "<BLANK_2>"], "answers": ["string", "string"]}}
   {{"blocks": ["string"], "correct_order": ["string"]}},
 "evaluation_data": {{"answer_key": {{"answers": [...]}} or {{"correct_order": [...]}}, "evaluation_guidelines": "string"}}}}"""

def parse(text):
    text = str(text)
    try: return json.loads(text[text.find("{"):text.rfind("}") + 1])
    except ValueError: return None

def generate_one(api, config, topic, level):
    """Returns the record for one lesson. Each attempt starts from an empty database."""
    def attempt():
        db = WORK / "course_content.db"
        if db.exists(): db.unlink()
        api.init_db()
        marks, box, error = [], {}, None
        real = api.Crew
        def crew(**kw):
            if config == "two_agents":
                kw["agents"], kw["tasks"] = kw["agents"][:2], kw["tasks"][:2]
            box["llm"] = kw["agents"][0].llm
            kw["task_callback"] = lambda _o: marks.append((time.perf_counter(), usage(box["llm"])))
            return real(**kw)
        t0 = time.perf_counter()
        lesson = None
        if config == "single_prompt":
            llm = box["llm"] = api.LLM(model=api.GEMINI_MODEL)
            lesson = parse(llm.call(SINGLE.format(topic=topic, level=level)))
        else:
            api.Crew = crew
            try:
                api.generate_single_lesson(topic, level)
            except Exception as e:
                error = str(getattr(e, "detail", e))[:500]
                if re.search(r"\b429\b|RESOURCE_EXHAUSTED|\b503\b|UNAVAILABLE|overloaded|API.?key|PERMISSION_DENIED|NOT_FOUND|UNAUTHENTICATED", error, re.I):
                    raise
            finally:
                api.Crew = real
        total = time.perf_counter() - t0
        if config != "single_prompt":
            found = [l for l in api.get_lessons_by_topic(topic) if l["lesson_level"] == level]
            lesson = found[-1] if found else None
        stages, pt, pu = [], t0, [0, 0, 0]
        for t, u in marks:
            stages.append({"time": t - pt, "tokens": u[2] - pu[2] if u else None})
            pt, pu = t, u or pu
        lesson = lesson if isinstance(lesson, dict) else None
        g, ev = (lesson or {}).get("game_data"), (lesson or {}).get("evaluation_data")
        return {"lesson": lesson, "time": total, "usage": usage(box.get("llm")), "stages": stages, "error": error,
                "lesson_ok": lesson_ok(lesson, level), "game_ok": game_ok(g),
                # without a separate Evaluator, the game's own answers are the key
                "key_ok": game_ok(g) if config == "two_agents" else key_ok(g, ev)}
    return patient(attempt)

def cmd_check(api):
    r = generate_one(api, "mindverse", "Photosynthesis", "Beginner")
    print("\n" + "=" * 60)
    print(f"Model {api.GEMINI_MODEL}: lesson valid {r['lesson_ok']}, game valid {r['game_ok']}, key valid {r['key_ok']}")
    print(f"Time {r['time']:.1f}s, tokens {r['usage'][2] if r['usage'] else 'not reported'}, error: {r['error']}")
    print("This check is not saved as a result.")

def cmd_generate(api):
    done = {(r["config"], r["topic"], r["level"], r["run"]) for r in rows(GEN)}
    todo = [(c, t, l, n) for n in range(1, RUNS + 1) for t in TOPICS for l in LEVELS for c in CONFIGS if (c, t, l, n) not in done]
    for i, (c, t, l, n) in enumerate(todo, 1):
        print(f"\n##### {i}/{len(todo)}  {c} | {t} | {l} | run {n}")
        add(GEN, {"config": c, "topic": t, "level": l, "run": n, **generate_one(api, c, t, l)})
        time.sleep(15)
    make_rating_sheets()
    print("\nGeneration finished. Rating sheets: results/ratings_rater1.csv and ratings_rater2.csv")

SCORES = ["correctness_1to5", "completeness_1to5", "level_fit_1to5", "game_match_1to5"]
def make_rating_sheets():
    if (OUT / "ratings_key_DO_NOT_SHOW_RATERS.json").exists(): return
    items = [r for r in rows(GEN) if r["run"] == 1 and r["lesson_ok"] and r["game_ok"]]
    random.Random(7).shuffle(items)
    key = {}
    sheet = []
    for i, r in enumerate(items, 1):
        key[str(i)] = r["config"]
        l = r["lesson"]
        sheet.append([i, r["topic"], r["level"], l["lesson_name"] + "\n" + "\n".join(l["lesson_content"][f] for f in FIELDS),
                      json.dumps(l["game_data"], ensure_ascii=False, indent=1)] + [""] * 6)
    for n in (1, 2):
        with (OUT / f"ratings_rater{n}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows([["id", "topic", "level", "lesson", "game_and_answers"] + SCORES + ["factual_error_yes_no", "error_repeated_in_game_yes_no"]] + sheet)
    (OUT / "ratings_key_DO_NOT_SHOW_RATERS.json").write_text(json.dumps(key))

# ---------- grading ----------
def rule(g, sub):
    k = kind(g)
    if k == "tiles": return sorted(norms(sub["selected_tiles"])) == sorted(norms(g["answers"]))
    if k == "blanks": return norms(sub["answers"]) == norms(g["answers"])
    return norms(sub["ordered_blocks"]) == norms(g["correct_order"])

def submissions(g):
    """One correct submission and up to two incorrect ones, built from the game's own answers."""
    k = kind(g)
    if k == "puzzle":
        o = g["correct_order"]; return [{"ordered_blocks": x} for x in (o, [o[1], o[0]] + o[2:], o[:-1])]
    a = g["answers"]
    if k == "blanks":
        return [{"answers": x} for x in (a, ["incorrect"] + a[1:], a[:-1] + [""])]
    others = [t for t in g["tiles"] if norm(t) not in norms(a)]
    out = [a] + ([a[:-1] + [others[0]]] if others else []) + ([a[:-1]] if len(a) > 1 else [])
    return [{"selected_tiles": x} for x in out]

VARIANTS = """A fill-in-the-blanks game has this sentence: {s}
The official answers, in order, are: {a}
Write two test submissions a student could type, one string per blank, in the same order:
- "reworded": different wording, such as a synonym or another form of the answers
- "partial": incomplete or ambiguous answers
Return STRICT JSON ONLY: {{"reworded": ["..."], "partial": ["..."]}}"""

def cmd_grade(api):
    subs_file = OUT / "submissions.json"
    games = [r for r in rows(GEN) if r["config"] == "mindverse" and r["lesson_ok"] and r["game_ok"]]
    if len([r for r in rows(GEN)]) < len(TOPICS) * len(LEVELS) * RUNS * len(CONFIGS):
        sys.exit("Finish `python run_tests.py generate` first.")
    subs = json.loads(subs_file.read_text(encoding="utf-8")) if subs_file.exists() else {}
    for r in games:
        gid = f"{r['topic']}|{r['level']}|{r['run']}"
        if gid in subs: continue
        g = r["lesson"]["game_data"]; k = kind(g)
        mine = [{"type": k if k != "blanks" else "blanks_exact", "sub": s, "label": rule(g, s)} for s in submissions(g)]
        if k == "blanks":
            v = parse(patient(lambda: api.LLM(model=api.GEMINI_MODEL).call(VARIANTS.format(s=g["sentence"], a=g["answers"])))) or {}
            for name in ("reworded", "partial"):
                if isinstance(v.get(name), list) and len(v[name]) == len(g["answers"]):
                    mine.append({"type": f"blanks_{name}", "sub": {"answers": v[name]}, "label": None})
        subs[gid] = mine
        subs_file.write_text(json.dumps(subs, ensure_ascii=False, indent=1), encoding="utf-8")
    # sheets for the two people, without the AI verdict
    by = {f"{r['topic']}|{r['level']}|{r['run']}": r for r in games}
    sheet = [[f"{gid}|{i}", by[gid]["lesson"]["game_data"]["sentence"], " ; ".join(by[gid]["lesson"]["game_data"]["answers"]), " ; ".join(map(str, s["sub"]["answers"])), ""]
             for gid, ss in subs.items() for i, s in enumerate(ss) if s["label"] is None]
    for n in (1, 2):
        p = OUT / f"labels_person{n}.csv"
        if not p.exists():
            with p.open("w", newline="", encoding="utf-8-sig") as f:
                csv.writer(f).writerows([["id", "sentence", "official_answers", "student_answers", "correct_yes_no"]] + sheet)
    done = {(x["id"], x["rep"]) for x in rows(GRADE)}
    todo = [(gid, i, s, n) for gid, ss in subs.items() for i, s in enumerate(ss) for n in range(1, REPEATS + 1) if (f"{gid}|{i}", n) not in done]
    for c, (gid, i, s, n) in enumerate(todo, 1):
        l = by[gid]["lesson"]; topic, level, _ = gid.rsplit("|", 2)
        print(f"\n##### grading {c}/{len(todo)}")
        def go():
            t0 = time.perf_counter()
            try:
                v = api._run_submission_evaluation(topic, level, l["lesson_name"], l["game_type"], l["game_data"], l["evaluation_data"], s["sub"]).get("is_correct")
            except Exception as e:
                if "invalid JSON" not in str(getattr(e, "detail", e)): raise
                v = None
            return (v if isinstance(v, bool) else None), time.perf_counter() - t0
        v, t = patient(go)
        add(GRADE, {"id": f"{gid}|{i}", "rep": n, "type": s["type"], "label": s["label"], "rule": rule(l["game_data"], s["sub"]), "verdict": v, "time": t})
        time.sleep(5)
    print("\nGrading finished. Two people now fill results/labels_person1.csv and labels_person2.csv")

# ---------- load ----------
def cmd_load(api):
    port = 8123
    done = {(r["users"], r["round"]) for r in rows(LOADF)}
    for users, rounds in LOAD.items():
        for rnd in range(1, rounds + 1):
            if (users, rnd) in done: continue
            print(f"\n##### load: {users} user(s), round {rnd}/{rounds}")
            d = WORK / "load"; shutil.rmtree(d, ignore_errors=True); d.mkdir()
            env = {**os.environ, "PYTHONPATH": str(ROOT) + os.pathsep + os.environ.get("PYTHONPATH", "")}
            with (OUT / "load_server.log").open("a", encoding="utf-8") as log:
                srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "tutor.src.tutor.api:app", "--port", str(port)], cwd=d, env=env, stdout=log, stderr=log)
            base, got = f"http://127.0.0.1:{port}", []
            try:
                for _ in range(120):
                    try: urllib.request.urlopen(base + "/courses", timeout=5); break
                    except Exception:
                        if srv.poll() is not None: sys.exit("Server did not start. See results/load_server.log")
                        time.sleep(1)
                else: sys.exit("Server did not start. See results/load_server.log")
                gate = threading.Barrier(users)
                def one(i):
                    topic = LOAD_TOPICS[(rnd - 1 + i) % len(LOAD_TOPICS)] if users == 1 else LOAD_TOPICS[((rnd - 1) * users + i) % len(LOAD_TOPICS)]
                    gate.wait(); t0 = time.perf_counter(); err = None
                    try:
                        req = urllib.request.Request(f"{base}/generate-lesson/{urllib.parse.quote(topic)}/Beginner", method="POST")
                        body = json.load(urllib.request.urlopen(req, timeout=3600))
                        ok = lesson_ok(body, "Beginner") and game_ok(body.get("game_data"))
                        if not ok: err = "incomplete or invalid lesson/game"
                    except Exception as e:
                        ok, err = False, (e.read().decode(errors="replace")[:400] if hasattr(e, "read") else str(e))
                    got.append({"ok": ok, "time": time.perf_counter() - t0, "error": err})
                ts = [threading.Thread(target=one, args=(i,)) for i in range(users)]
                [t.start() for t in ts]; [t.join() for t in ts]
            finally:
                srv.terminate(); srv.wait()
            add(LOADF, {"users": users, "round": rnd, "requests": got})
    print("\nLoad test finished.")

# ---------- report ----------
def pct(xs):
    xs = list(xs); return f"{100 * sum(map(bool, xs)) / len(xs):.1f}" if xs else "–"
def msd(xs, d=1):
    xs = [x for x in xs if x is not None]
    return "–" if not xs else f"{st.mean(xs):.{d}f}" + (f" ± {st.stdev(xs):.{d}f}" if len(xs) > 1 else "")
def mean(xs, d=0):
    xs = [x for x in xs if x is not None]; return f"{st.mean(xs):.{d}f}" if xs else "–"
def p95(xs):
    xs = sorted(xs); k = .95 * (len(xs) - 1); i = int(k)
    return xs[i] + (xs[min(i + 1, len(xs) - 1)] - xs[i]) * (k - i)
def kappa(a, b, weighted=False):
    n = len(a); cats = sorted(set(a) | set(b))
    if not n: return "–"
    w = (lambda x, y: (x - y) ** 2) if weighted else (lambda x, y: x != y)
    o = sum(w(x, y) for x, y in zip(a, b)) / n
    e = sum(w(x, y) * a.count(x) * b.count(y) for x in cats for y in cats) / n ** 2
    return f"{1 - o / e:.2f}" if e else "not defined (everyone gave the same answer)"
def table(head, body):
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head)] + body) + "\n"
def read_csv(p):
    if not p.exists(): return []
    with p.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def yes(s):
    s = (s or "").strip().lower(); return True if s in ("yes", "y") else False if s in ("no", "n") else None

def cmd_report(price_in, price_out):
    gen, gr, ld = rows(GEN), rows(GRADE), rows(LOADF)
    setup = json.loads((OUT / "setup.json").read_text()) if (OUT / "setup.json").exists() else {}
    R = ["# MindVerse results\n\nA dash means not measured yet. Do not put estimates in its place.\n"]
    want = len(TOPICS) * len(LEVELS) * RUNS * len(CONFIGS)
    if len(gen) < want: R.append(f"**INCOMPLETE: {len(gen)} of {want} generations done.**\n")
    mv = [r for r in gen if r["config"] == "mindverse"]
    allok = lambda r: r["lesson_ok"] and r["game_ok"] and r["key_ok"]

    labs = [{r["id"]: yes(r["correct_yes_no"]) for r in read_csv(OUT / f"labels_person{n}.csv")} for n in (1, 2)]
    both = [i for i in labs[0] if labs[0][i] is not None and labs[1].get(i) is not None]
    agreed = {i: labs[0][i] for i in both if labs[0][i] == labs[1][i]}
    for x in gr:
        if x["label"] is None: x["label"] = agreed.get(x["id"])
    lab = [x for x in gr if x["label"] is not None]
    auto = [x for x in gr if x["type"] in ("tiles", "puzzle", "blanks_exact")]

    R += ["## Table V\n", table(["Metric", "Result"], [
        ["Lesson schema validity (%)", pct(r["lesson_ok"] for r in mv)], ["Game schema validity (%)", pct(r["game_ok"] for r in mv)],
        ["Generation time (s), mean ± SD", msd([r["time"] for r in mv])], ["Grading time (s), mean ± SD", msd([x["time"] for x in gr])],
        ["Evaluator agreement (%), key-derived labels only", pct(x["verdict"] == x["label"] for x in auto)], ["Usability (SUS)", "from the student study"]])]
    R += ["## Table VI\n", table(["Item", "Value"], [
        ["Model", setup.get("model", "–")], ["CrewAI / Python", f"{setup.get('crewai', '–')} / {setup.get('python', '–')}"],
        ["Test topics", f"{len(TOPICS)}: " + ", ".join(TOPICS)], ["Runs per topic and level", RUNS],
        ["Total lessons generated", f"{len(mv)} with MindVerse, {len(gen)} including both baselines (load test not counted)"],
        ["Graded submissions", f"{len({x['id'] for x in gr})} submissions, {len(gr)} gradings"],
        ["Raters / students", "fill in yourself"], ["Machine, dates", f"{setup.get('machine', '–')}; {', '.join(setup.get('dates', []))}"]])]
    body = []
    for i, (name, f) in enumerate((("Teacher", lambda r: r["lesson_ok"]), ("Game Generator", lambda r: r["game_ok"]), ("Evaluator (key)", lambda r: r["key_ok"]), ("Full pipeline", allok))):
        s = [r["stages"][i] for r in mv if i < 3 and len(r["stages"]) > i]
        body.append([name] + [pct(f(r) for r in mv if r["level"] == l) for l in LEVELS] +
                    ([msd([x["time"] for x in s]), mean([x["tokens"] for x in s])] if i < 3 else [msd([r["time"] for r in mv]), mean([r["usage"][2] if r["usage"] else None for r in mv])]))
    R += ["## Table VIII\n", table(["Stage", "Beg. valid %", "Int. valid %", "Adv. valid %", "Time (s)", "Tokens"], body)]
    ks = [kind((r["lesson"] or {}).get("game_data")) for r in mv]
    R.append(f"Games chosen: tiles {pct(k == 'tiles' for k in ks)}%, blanks {pct(k == 'blanks' for k in ks)}%, puzzles {pct(k == 'puzzle' for k in ks)}%. "
             f"Failures (a lesson can have several): lesson {sum(not r['lesson_ok'] for r in mv)}, game {sum(not r['game_ok'] for r in mv)}, key {sum(not r['key_ok'] for r in mv)}.\n")

    kp = OUT / "ratings_key_DO_NOT_SHOW_RATERS.json"
    key = json.loads(kp.read_text()) if kp.exists() else {}
    sheets = [{r["id"]: r for r in read_csv(OUT / f"ratings_rater{n}.csv")} for n in (1, 2)]
    def score(r, c):
        v = (r.get(c) or "").strip()
        if not v: return None
        if v not in "12345" or len(v) != 1: sys.exit(f"Rating '{v}' in row {r['id']} must be a whole number from 1 to 5.")
        return int(v)
    head = ["Single prompt", "Two agents", "MindVerse"]; order = CONFIGS[::-1]
    G = {c: [r for r in gen if r["config"] == c] for c in order}
    def cost(r):
        return (r["usage"][0] * price_in + r["usage"][1] * price_out) / 1e6 if r["usage"] and price_in is not None and price_out is not None else None
    body = [["Valid lesson, game and key (%)"] + [pct(map(allok, G[c])) for c in order]]
    for name, col in zip(("Factual correctness", "Completeness", "Fit to level", "Game–lesson match"), SCORES):
        body.append([name + " (1–5)"] + [msd([score(r, col) for s in sheets for i, r in s.items() if key.get(i) == c], 2) for c in order])
    body += [["Generation time (s)"] + [msd([r["time"] for r in G[c]]) for c in order],
             ["Tokens per lesson"] + [mean([r["usage"][2] if r["usage"] else None for r in G[c]]) for c in order],
             ["API cost per lesson (USD)"] + [mean([cost(r) for r in G[c]], 4) for c in order]]
    R += ["## Table IX\n", table(["Metric"] + head, body)]
    pairs = [(score(sheets[0][i], c), score(sheets[1][i], c)) for i in sheets[0] if i in sheets[1] for c in SCORES]
    pairs = [p for p in pairs if None not in p]
    mvids = [i for i in key if key[i] == "mindverse"]
    flag = lambda i, c: [yes(s.get(i, {}).get(c)) for s in sheets]
    rated = [i for i in mvids if None not in flag(i, "factual_error_yes_no")]
    errs = [i for i in rated if any(flag(i, "factual_error_yes_no"))]
    R.append(f"Ratings cover run 1 only, and only lessons with a valid lesson and game ({len(key)} items). "
             f"Inter-rater agreement (quadratic weighted kappa, all four scores pooled): {kappa([a for a, _ in pairs], [b for _, b in pairs], True)}. "
             f"MindVerse lessons where at least one rater found a factual error: {pct(i in errs for i in rated)}% of {len(rated)}; "
             f"of those, repeated in the game or key: {pct(any(flag(i, 'error_repeated_in_game_yes_no')) for i in errs)}%.\n")

    body = []
    for t, name in (("tiles", "Tiles"), ("puzzle", "Puzzle"), ("blanks_exact", "Blanks, exact"), ("blanks_reworded", "Blanks, reworded"), ("blanks_partial", "Blanks, partial or ambiguous")):
        a = [x for x in gr if x["type"] == t]; l = [x for x in a if x["label"] is not None]; ids = {}
        for x in a: ids.setdefault(x["id"], []).append(x["verdict"])
        body.append([name, len({x["id"] for x in l}), pct(x["rule"] == x["label"] for x in l), pct(x["verdict"] == x["label"] for x in l),
                     pct(len(set(v)) == 1 and v[0] is not None for v in ids.values()), msd([x["time"] for x in a])])
    R += ["## Table X\n", table(["Submission type", "n (labelled)", "Rule %", "LLM %", "Same verdict on repeat %", "Time (s)"], body)]
    R.append(f"Each submission was graded {REPEATS} times; LLM % counts every grading. Rule % is 100 by construction for tiles, puzzles and exact blanks, because those labels come from the rule. "
             f"Wrongly accepted: {pct(x['verdict'] is True for x in lab if not x['label'])}% of gradings of incorrect submissions. Wrongly rejected: {pct(x['verdict'] is False for x in lab if x['label'])}% of gradings of correct ones. "
             f"Gradings with no usable verdict: {sum(x['verdict'] is None for x in gr)}. "
             f"Agreement between the two people: kappa = {kappa([labs[0][i] for i in both], [labs[1][i] for i in both])} on {len(both)} answers; {len(both) - len(agreed)} where they disagreed are left out of the table.\n")

    body = []
    for u in LOAD:
        q = [x for r in ld if r["users"] == u for x in r["requests"]]; ok = [x["time"] for x in q if x["ok"]]
        body.append([u, len(q), f"{st.median(ok):.1f}" if ok else "–", f"{p95(ok):.1f}" if ok else "–", pct(not x["ok"] for x in q)])
    R += ["## Table XII\n", table(["Simultaneous users", "Requests", "Median time (s)", "95th percentile (s)", "Failed %"], body), "Times are for successful requests.\n"]
    bad = sorted({x["error"] for r in ld for x in r["requests"] if x["error"]})
    if bad: R.append("Load errors seen:\n" + "\n".join("- " + b[:200].replace("\n", " ") for b in bad) + "\n")
    (OUT / "RESULTS.md").write_text("\n".join(R), encoding="utf-8")
    print("Written: results/RESULTS.md")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["check", "generate", "grade", "load", "report"])
    ap.add_argument("--price-in", type=float, help="USD per million input tokens")
    ap.add_argument("--price-out", type=float, help="USD per million output tokens")
    a = ap.parse_args()
    if a.step == "report": cmd_report(a.price_in, a.price_out)
    else: globals()["cmd_" + a.step](load_app())
