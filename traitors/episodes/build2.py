# AI Traitors, run 2: episode timelines cut by story (traitors/episodes/edit_s1r2.json). As build.py, it never changes a
# word: a line is cut to whole sentences only. New for run 2 (Vamsi, Nov 30): the players' secret plans and private
# notes are shown next to their public lines and voiced as an inner voice; one-to-one talks; accusations, defences and
# answers at the round table; the Traitors' murder-and-frame plan; and the meme layer (MEME_STYLE.md): reaction
# sticker beats, ghosts, counters, roast-round bells, synthesized sound effects and a music bed for each kind of scene.
#   python3 traitors/episodes/build2.py --run traitors/runs/s1r2 --edit traitors/episodes/edit_s1r2.json [--lang te] [--ep N]
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402
from score2 import make_score2  # noqa: E402

ROOT, FPS, LEAD, TAIL, HUSH = B.ROOT, B.FPS, B.LEAD, B.TAIL, B.HUSH
HOST = B.HOST_VOICE
BEAT = 66   # frames of a meme beat (render review: long enough to read both lines)
BED = {"tower": "villain", "plot": "villain", "chat": "sneaky", "room": "bouncy", "plan": "secret", "think": "secret",
       "rt": "tense", "vote": "drum", "count": "drum", "diary": "soft", "banish": "drama", "reveal": "drama",
       "title": "tense", "rules": "tense", "end": "rise", "result": "rise", "meme": "bouncy", "hush": None, "host": "sad"}
BEATS = ("punch", "split", "crickets", "elevate", "score", "sides")


def inner(path):
    """The inner voice (plans, private thoughts): the same voice, band-limited, with a short room echo."""
    out = path.with_name(path.stem + "_in.wav")
    if not out.exists():
        x, sr = sf.read(path)
        y = sosfilt(butter(2, [200, 5200], btype="band", fs=sr, output="sos"), x)
        e = np.zeros_like(y)
        for d, g in ((0.07, 0.22), (0.14, 0.1)):
            k = int(d * sr)
            e[k:] += y[:-k] * g
        sf.write(out, np.clip((y + e) * 1.15, -0.99, 0.99), sr)
    a, sr = sf.read(out)
    return out, len(a) / sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--edit", required=True)
    ap.add_argument("--cast", default=str(ROOT / "traitors/cast.json"))
    ap.add_argument("--lang", default="en")
    ap.add_argument("--ep", type=int, default=0)
    a = ap.parse_args()
    run = Path(a.run)
    evs = [json.loads(l) for l in open(run / "log.jsonl")]
    by_seq = {e["seq"]: e for e in evs}
    cdata = json.loads(Path(a.cast).read_text())
    cast = {c["id"]: c for c in cdata["cast"]}
    models = cdata["models"]
    res = next(e for e in evs if e["type"] == "resume")
    traitors = set(res["traitors"])
    first = lambda pid: cast[pid]["name"].split(" ")[0]
    pid_of = lambda name: next((k for k, c in cast.items() if c["name"] == name), None)
    edit = json.loads(Path(a.edit).read_text())
    te = a.lang == "te"
    tr_sub = json.loads((run / "subs_te.json").read_text()) if te and (run / "subs_te.json").exists() else {}

    alive, alive_at = set(cast), {}
    for e in evs:
        alive_at[e["seq"]] = sorted(alive, key=list(cast).index)
        if e["type"] in ("murder", "role_reveal"):
            alive.discard(e["victim"])

    eps = edit["episodes"] if not a.ep else [x for x in edit["episodes"] if x["n"] == a.ep]
    for ep in eps:
        n = ep["n"]
        eid = f"r2e{n}{'' if a.lang == 'en' else a.lang}"
        out_dir = ROOT / f"video/public/traitors/{eid}"
        out_dir.mkdir(parents=True, exist_ok=True)
        segs, t = [], 0
        speech, sfx = [], []   # (start, end) spoken; (time, effect, gain)

        def add(kind, text=None, v=None, frames_min=45, te_host=None, inner_voice=False, **kw):
            nonlocal t
            seg = {"kind": kind, "from": t, **kw}
            if te and v == HOST and te_host:
                text = te_host
                p, dur = B.voice_te(text, out_dir)
            elif text and v:
                p, dur = B.voice(text, v[0], v[1], out_dir)
                if inner_voice:
                    p, dur = inner(p)
            else:
                p = None
            if p is not None:
                sf_ = round(dur * FPS)
                seg.update({"audio": f"traitors/{eid}/{p.name}", "sayFrom": LEAD, "sayFrames": sf_, "frames": max(frames_min, LEAD + sf_ + TAIL)})
                speech.append(((t + LEAD) / FPS, (t + LEAD + sf_) / FPS))
            else:
                seg["frames"] = frames_min
            if te and v == HOST and te_host:
                seg["text"] = te_host
            else:
                seg["text"] = kw.get("sub") or text
            segs.append(seg)
            t += seg["frames"]
            return seg

        def cv(pid):
            vv = cast[pid]["voice_en"]
            return (vv["kokoro"], vv["speed"])

        cur = {}

        def sub(e, shown):   # an item may carry its own subtitle key (the same line cut two ways)
            key = cur.get("sub_key") if cur.get("seq") == e["seq"] and cur.get("sub_key") else str(e["seq"])
            return tr_sub.get(key, shown) if te else shown

        def cap(m):   # a meme caption in this page's language: English, or Tenglish on the Telugu page
            return m.get("te", m.get("en")) if te else m.get("en")

        def meme(m, anchor):
            kind = m["type"]
            if kind in BEATS:
                seg = add("meme", None, None, frames_min=m.get("frames", BEAT), meme=kind, who=m.get("who"), mood=m.get("mood", "shock"),
                          prop=m.get("prop"), cap=cap(m), quotes=m.get("quotes"), tally=m.get("tally"), sides=m.get("sides"), mark=True)
                if m.get("say_en"):   # a filmy punch line in the host's voice
                    seg2 = add("meme", m["say_en"], HOST, frames_min=30, meme="say", who=m.get("who"), cap=None, mark=True,
                               te_host=m.get("say_te"))
                    seg2["text"] = seg2["text"]
                for s_ in m.get("sfx", ["boom"]):
                    sfx.append((seg["from"] / FPS, s_, 1.0))
            else:   # overlays on the line just added
                anchor.setdefault("over", []).append({"type": kind, "who": m.get("who"), "cap": cap(m), "n": m.get("n"), "at": m.get("at", 20)})
                for s_ in m.get("sfx", []):
                    sfx.append(((anchor["from"] + m.get("at", 20)) / FPS, s_, 0.55))

        # the cold open: the premise, then the short rules with the cap legend
        first_seq = min(it["seq"] for it in ep["items"] if "seq" in it)
        gone = [x for x in cast if x not in alive_at[first_seq]]
        items = [dict(x, _cold=True) for x in ep.get("cold_open", [])] + [{"_title": True}] + ep["items"]

        def add_title():
            add("title", ep["premise"], HOST, frames_min=75, title=ep["title"], mark=True, dead=gone, te_host=ep.get("premise_te"))
            if n > 3:   # from EP4 the legend sits in the corner instead (render review)
                return
            add("rules", "Black cap means Traitor. Everyone else is a Faithful. Every player is a free AI model.", HOST, frames_min=60, n=n,
                rows=[["CAP", "Black cap = Traitor. Everyone else: Faithful.", "#fca5a5"], ["AI", "Every player is a free AI model.", "#93c5fd"]],
                te_host="నల్ల టోపీ అంటే ట్రెయిటర్. మిగతా వాళ్ళు ఫెయిత్‌ఫుల్స్. ప్రతి ప్లేయర్ ఒక ఫ్రీ కంప్యూటర్ మోడల్.")
            sfx.append((segs[-2]["from"] / FPS, "dhin", 0.9))
        tally = {}

        def count(title="THE COUNT"):
            if not tally:
                return
            top = sorted(tally.items(), key=lambda kv: -kv[1])
            groups = [(v, [k for k, w in top if w == v]) for v in sorted({w for _, w in top}, reverse=True)]
            parts = []
            for v, ks in groups:
                parts.append(f"{first(ks[0])}, {v}" if len(ks) == 1 else ", ".join(first(k) for k in ks[:-1]) + f" and {first(ks[-1])}, {v} each")
            add("count", ". ".join(parts) + ".", HOST, title=title, tally=dict(tally), present=[k for k, _ in top], frames_min=60, mark=True,
                te_host=B.te_count([(cast[k].get("name_te", cast[k]["name"]).split(" ")[0], v) for k, v in top]))

        for it in items:
            cur.clear(); cur.update(it)
            if it.get("_title"):
                add_title()
                continue
            if te and it.get("seq") in ep.get("te_skip", []):
                continue
            if it.get("card") == "meme":   # a meme beat on its own, not tied to a line
                for m in it.get("memes", []):
                    meme(m, None)
                continue
            if "card" in it and it["card"] == "plot":   # the Traitors' plan for a night: murder votes and frame picks
                night = it["night"]
                nv = [x for x in evs if x["type"] == "night_vote" and x["day"] == night - 1]
                murder, frame = {}, {}
                for x in nv:
                    murder[pid_of(x["murder"])] = murder.get(pid_of(x["murder"]), 0) + 1
                    frame[pid_of(x["frame"])] = frame.get(pid_of(x["frame"]), 0) + 1
                victim = next((x["victim"] for x in evs if x["type"] == "murder" and x["day"] == night - 1), None)
                ms = sorted(murder, key=lambda k: (-murder[k], k != victim)); fs = sorted(frame, key=lambda k: -frame[k])   # a tie shows who the draw picked
                line = f"Tonight's target: {cast[ms[0]]['name']}. Tomorrow's scapegoat: {cast[fs[0]]['name']}." if ms and fs else ""
                tv = {x["speaker"]: pid_of(x["murder"]) for x in nv}
                seg = add("plot", line, HOST, frames_min=90, murder=murder, frame=frame, victim=victim, votes=tv, mark=True,
                          te_host=f"ఈ రాత్రి టార్గెట్: {cast[ms[0]].get('name_te')}. రేపు బలిపశువు: {cast[fs[0]].get('name_te')}." if ms and fs else None)
                for m in it.get("memes", []):
                    meme(m, seg)
                continue
            e = dict(by_seq[it["seq"]])
            typ, who, day = e["type"], e.get("speaker"), e.get("day")
            living = alive_at[e["seq"]]
            raw = e.get("text", "") or ""
            if typ_ := e["type"] == "note":   # a note may start with its own "(day 2)" label: a label, not a sentence
                raw = re.sub(r"^(\s*\((?:day|night)[^)]*\)\s*)+", "", raw)
            text = B.cut(raw, it.get("sentences"), it.get("from", 1)) if raw else ""
            note = it.get("note")
            anchor = None
            if it.get("think"):   # the private note written with this answer, shown first: what they think, then what they say
                nt = next((x for x in reversed(evs[:e["seq"] - 1]) if x["type"] == "note" and x.get("speaker") == who and x["seq"] >= e["seq"] - 3), None)
                if nt:
                    tt = B.cut(re.sub(r"^(\s*\((?:day|night)[^)]*\)\s*)+", "", nt["text"]), it.get("think_sentences"))
                    th = add("think", tt, cv(who), who=who, mark=True, inner_voice=True, sub=sub(nt, tt))
                    for m in it.get("think_memes", []):
                        meme(m, th)
            if typ == "night_say":
                anchor = add("tower", text, cv(who), who=who, present=[x for x in living if x in traitors], n=day + 1, mark=True, sub=sub(e, text), note=note)
            elif typ == "breakfast_say":
                anchor = add("room", text, cv(who), who=who, room="breakfast", present=living, n=day, mark=True, sub=sub(e, text), note=note)
            elif typ == "plan":
                anchor = add("plan", text, cv(who), who=who, suspect=pid_of(e["suspect"]), talk=pid_of(e["talk_to"]), mark=True, inner_voice=True, sub=sub(e, text), note=note)
            elif typ == "note" and it.get("silent"):   # a note the voices can't read (Meera's model wrote it in Chinese): shown, with a translation
                anchor = add("think", None, None, frames_min=it.get("frames", 105), who=who, mark=True, raw=text,
                             sub=(it.get("tr_te") if te else it.get("tr_en")))
            elif typ == "note":
                anchor = add("think", text, cv(who), who=who, mark=True, inner_voice=True, sub=sub(e, text), note=note)
            elif typ == "chat":
                anchor = add("chat", text, cv(who), who=who, to=e["to"], n=day, mark=True, sub=sub(e, text), note=note)
            elif typ in ("rt_say", "defense", "rebuttal"):
                tag = it.get("tag") or {"rt_say": None, "defense": "DEFENDS", "rebuttal": "HITS BACK"}[typ]
                acc = pid_of(e.get("accuse")) if e.get("accuse") not in (None, "nobody") and not it.get("hide_accuse") else None
                anchor = add("rt", text, cv(who), who=who, present=living, n=day, mark=True, accuse=acc, tag=tag, sub=sub(e, text), note=note)
            elif typ == "diary":
                anchor = add("diary", text, cv(who), who=who, mark=True, sub=sub(e, text), note=note)
            elif typ == "announce":
                m = next((x for x in reversed(evs[:e["seq"]]) if x["type"] == "murder"), None)
                add("hush", frames_min=HUSH, room="breakfast")
                anchor = add("host", e["text"], HOST, who=m["victim"] if m else None, role="murder", room="breakfast", title="MURDERED IN THE NIGHT", mark=True,
                             te_host=B.host_te("murder", cast, victim=m["victim"], day=day) if m else None)
                sfx.append((anchor["from"] / FPS + 0.3, "reed", 0.7))
            elif typ == "vote_reveal":
                tgt = pid_of(e["vote"])
                tally[tgt] = tally.get(tgt, 0) + 1
                slow = (who in traitors or bool(note) or it.get("slow")) and not it.get("fast")
                anchor = add("vote", first(tgt) + ".", cv(who), who=who, vote=tgt, present=living, n=day, mark=True, frames_min=75 if slow else 40, note=note,
                             reason=(tr_sub.get(f"{e['seq']}r", B.cut(e.get("reason", ""), 1)) if te else B.cut(e.get("reason", ""), 1)) if slow else None)
                sfx.append(((anchor["from"] + LEAD) / FPS, "tick", 0.6))
            elif typ == "tie":
                count()
                tally = {}
                tied = [pid_of(x) for x in e.get("among", [])]
                anchor = add("host", e["text"] + " The two tied players sit out the revote.", HOST, title="A TIE", room="board", present=tied, mark=True,
                             te_host=B.host_te("tie", cast, tied=tied))
                sfx.append((anchor["from"] / FPS, "dundun", 0.9))
            elif typ == "tie_break":
                anchor = add("host", f"{e.get('text', '')} {e.get('result', '')}.", HOST, title="THE DRAW", room="board", mark=True)
            elif typ == "banish":
                count()
                tally = {}
                lw = next((x for x in evs if x["type"] == "last_word" and x["speaker"] == e["victim"] and x["seq"] > e["seq"]), None)
                add("hush", frames_min=HUSH, room="round_table")
                anchor = add("host", f"{cast[e['victim']]['name']} has been banished.", HOST, who=e["victim"], title="BANISHED", room="round_table", mark=True,
                             te_host=B.host_te("banish", cast, victim=e["victim"]))
                if lw and lw.get("text"):
                    lwt = B.cut(lw["text"], it.get("last_words", 2))
                    anchor = add("banish", lwt, cv(e["victim"]), who=e["victim"], mark=True, sub=sub(lw, lwt))
            elif typ == "role_reveal":
                rv = e["victim"]
                add("hush", frames_min=HUSH, room="round_table")
                anchor = add("reveal", f"{cast[rv]['name']} was a {'Traitor' if e['role'] == 'traitor' else 'Faithful'}.", HOST, who=rv, role=e["role"], frames_min=80, mark=True,
                             te_host=B.host_te("reveal", cast, victim=rv, role=e["role"]))
                sfx.append((anchor["from"] / FPS, "boom", 1.0))
                sfx.append((anchor["from"] / FPS + 0.7, "dhin" if e["role"] == "traitor" else "wahwah", 1.0))
            elif typ == "end":
                add("hush", frames_min=HUSH, room="title")
                anchor = add("end", e["text"], HOST, title=e["text"], sub=ep.get("end_sub", ""), frames_min=75, te_host=B.host_te("end", cast, winner=e.get("winner")))
                sfx.append((anchor["from"] / FPS, "boom", 1.0))
                sfx.append((anchor["from"] / FPS + 0.2, "dhin", 1.0))
                sfx.append((anchor["from"] / FPS + 0.5, "whistles", 1.0))
                if ep.get("result"):   # the season result: who won, played by which model
                    out_how = {x["victim"]: ("murdered" if x["type"] == "murder" else "banished") for x in evs if x["type"] in ("murder", "role_reveal")}
                    res = add("result", ep["result"], HOST, frames_min=150, winner=e.get("winner"), traitors=sorted(traitors, key=list(cast).index),
                              winners=[x for x in e.get("survivors", []) if x not in traitors], outHow=out_how, title="SEASON 1 RESULT", mark=True,
                              te_host=ep.get("result_te"))
                    sfx.append((res["from"] / FPS, "dhin", 1.0))
            if anchor is not None:
                for m in it.get("memes", []):
                    meme(m, anchor)
        if ep.get("end_card"):
            add("end", ep["end_card"], HOST, title=ep["end_card"], sub=ep.get("end_sub", ""), frames_min=90, te_host=ep.get("end_card_te"))
        total = t + 15
        beds = [(s["from"] / FPS, (s["from"] + s["frames"]) / FPS, BED.get(s["kind"])) for s in segs]
        drops = [s["from"] / FPS for i, s in enumerate(segs) if i and segs[i - 1]["kind"] == "hush"]
        score = make_score2(total / FPS, speech, beds, sfx, drops=drops, seed=n)
        sf.write(out_dir / "score.wav", score, 44100)
        roster = []
        for pid, c in cast.items():
            m = models[c["model"]]
            roster.append({"id": pid, "name": c["name"], "age": c["age"], "gender": c["gender"], "model": m["label"], "maker": m["maker"],
                           "archetype": c["archetype"], "traits": c["traits"], "avatar": c["avatar"], "traitor": pid in traitors})
        tl = {"id": eid, "episode": n, "lang": a.lang, "totalFrames": total, "music": f"traitors/{eid}/score.wav", "cast": roster, "segs": segs}
        (ROOT / f"video/src/traitors/eps/{eid}.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
        print(eid, round(total / FPS, 1), "s", len(segs), "segments", flush=True)
    files = sorted(p.stem for p in (ROOT / "video/src/traitors/eps").glob("*.json"))
    lines = ["// Written by traitors/episodes/build.py and build2.py: every AI Traitors episode timeline.", 'import type { EpTL } from "../TraitorsEp";']
    lines += [f'import t{i} from "./{f}.json";' for i, f in enumerate(files)]
    lines += ["export const episodes: EpTL[] = [" + ", ".join(f"t{i} as unknown as EpTL" for i in range(len(files))) + "];", ""]
    (ROOT / "video/src/traitors/eps/index.ts").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
