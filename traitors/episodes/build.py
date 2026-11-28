# AI Traitors: build episode timelines from a run's log (traitors/DESIGN.md, section 8). The edit file lists, per
# episode, which logged events (by seq number) go in; this script never changes a word: every spoken line is the log's
# text, voiced with that contestant's locked Kokoro voice; host lines are fixed announcements filled from the log.
#   python3 traitors/episodes/build.py --run traitors/runs/s1 --edit traitors/episodes/edit_s1.json [--lang en|te] [--ep N]
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import make_score  # noqa: E402

FPS = 30
SR = 24000
HOST_VOICE = ("bm_fable", 0.98)   # the host: a 13th Kokoro voice, used by no contestant
LEAD, TAIL = 6, 10                # frames before and after each spoken line
_K = []


def kokoro():
    if not _K:
        from kokoro_onnx import Kokoro
        _K.append(Kokoro(str(ROOT / "models/kokoro-v1.0-timed.onnx"), str(ROOT / "models/voices-v1.0.bin")))
    return _K[0]


def speakable(text):
    """What the TTS reads: the logged text with only typography normalised (quotes, dashes, emoji); the subtitle shows
    the log text verbatim."""
    t = re.sub(r"[‘’]", "'", text)
    t = re.sub(r"[“”]", '"', t)
    t = re.sub(r"[–—]", ", ", t)
    t = re.sub(r"[^\w\s.,!?;:'\"()%₹&/-]", "", t)
    return t.strip()


def voice(text, v, speed, out_dir):
    key = hashlib.md5(f"{v}|{speed}|{text}".encode()).hexdigest()[:12]
    p = out_dir / f"{key}.wav"
    if not p.exists():
        s, sr = kokoro().create(speakable(text), voice=v, speed=speed, lang="en-us")
        sf.write(p, s, sr)
    a, sr = sf.read(p)
    return p, len(a) / sr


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
    draw = next((e for e in evs if e["type"] == "draw"), None)
    traitors = set(draw["traitors"]) if draw else set()
    edit = json.loads(Path(a.edit).read_text())
    tr_sub = json.loads((run / f"subs_{a.lang}.json").read_text()) if a.lang != "en" and (run / f"subs_{a.lang}.json").exists() else {}

    # who is alive at each seq, and the rooms of each day (from the log)
    alive, alive_at, rooms_day = set(cast), {}, {}
    for e in evs:
        alive_at[e["seq"]] = sorted(alive, key=list(cast).index)
        if e["type"] == "murder" or e["type"] == "role_reveal":
            alive.discard(e["victim"])
        if e["type"] == "rooms":
            rooms_day[e["day"]] = e["rooms"]

    eps = edit["episodes"] if not a.ep else [x for x in edit["episodes"] if x["n"] == a.ep]
    index = []
    for ep in eps:
        n = ep["n"]
        eid = f"s1e{n}{'' if a.lang == 'en' else a.lang}"
        out_dir = ROOT / f"video/public/traitors/{eid}"
        out_dir.mkdir(parents=True, exist_ok=True)
        segs, t = [], 0
        speech = []   # (start s, end s) for the music ducking

        def add(kind, text=None, v=None, frames_min=45, **kw):
            nonlocal t
            seg = {"kind": kind, "from": t, **kw}
            if text and v:
                p, dur = voice(text, v[0], v[1], out_dir)
                sf_ = round(dur * FPS)
                seg.update({"audio": f"traitors/{eid}/{p.name}", "sayFrom": LEAD, "sayFrames": sf_, "frames": max(frames_min, LEAD + sf_ + TAIL)})
                speech.append(((t + LEAD) / FPS, (t + LEAD + sf_) / FPS))
            else:
                seg["frames"] = frames_min
            seg["text"] = kw.get("sub", None) or text or seg.get("text")
            segs.append(seg)
            t += seg["frames"]
            return seg

        def cv(pid):
            vv = cast[pid]["voice_en"]
            return (vv["kokoro"], vv["speed"])

        def sub(e):
            return tr_sub.get(str(e["seq"]), e.get("text", ""))

        add("title", ep["host_title"], HOST_VOICE, frames_min=75, title=ep["title"], sub=ep.get("subtitle", ""))
        tally = {}
        for item in ep["seqs"]:
            e = by_seq[item] if isinstance(item, int) else None
            if e is None:
                continue
            typ, who, day = e["type"], e.get("speaker"), e.get("day")
            living = alive_at[e["seq"]]
            mark = bool(traitors) and e["seq"] > (draw["seq"] if draw else 10 ** 9)
            if typ == "intro":
                add("intro", e["text"], cv(who), who=who, n=ep["seqs"].index(item) + 1, of=len(cast), mark=False, sub=sub(e))
            elif typ == "diary":
                add("diary", e["text"], cv(who), who=who, mark=mark, sub=sub(e))
            elif typ == "draw":
                names = ", ".join(cast[x]["name"] for x in sorted(draw["traitors"], key=list(cast).index))
                add("draw", f"The roles have been drawn in secret. Only you, watching, know the three Traitors: {names}.", HOST_VOICE, traitors=draw["traitors"], frames_min=90)
            elif typ == "night_say":
                add("tower", e["text"], cv(who), who=who, present=[x for x in living if x in traitors], n=day + 1, mark=True, sub=sub(e))
            elif typ == "announce":
                victim = next(x["victim"] for x in evs if x["type"] == "murder" and x["seq"] < e["seq"] and x["day"] == day - 1) if False else None
                m = next((x for x in reversed(evs[:e["seq"]]) if x["type"] == "murder"), None)
                add("host", e["text"], HOST_VOICE, who=m["victim"] if m else None, role="murder", room="breakfast", title="MURDERED IN THE NIGHT", mark=mark)
            elif typ in ("say",):
                room = e.get("room")
                pres = rooms_day.get(day, {}).get(room, living)
                add("room", e["text"], cv(who), who=who, room=room, present=[x for x in pres if x in living], n=day, mark=mark, sub=sub(e))
            elif typ == "whisper":
                add("whisper", e["text"], cv(who), who=who, to=e["to"], n=day, mark=mark, sub=sub(e))
            elif typ in ("rt_say", "rt_reply"):
                add("rt", e["text"], cv(who), who=who, present=living, n=day, mark=mark, sub=sub(e))
            elif typ == "vote_reveal":
                tgt = next(x for x in cast if cast[x]["name"] == e["vote"])
                tally[tgt] = tally.get(tgt, 0) + 1
                add("vote", cast[tgt]["name"].split(" ")[0] + ".", cv(who), who=who, vote=tgt, reason=tr_sub.get(f"{e['seq']}r", e.get("reason", "")), tally=dict(tally), present=living, n=day, mark=mark, frames_min=75)
            elif typ == "tie":
                tied = [x for x in cast if cast[x]["name"] in e.get("among", [])]
                add("host", e["text"], HOST_VOICE, title="A TIE", room="board", present=tied, mark=mark)
            elif typ == "tie_break":
                add("host", f"{e.get('text', '')} {e.get('result', '')}.", HOST_VOICE, title="THE DRAW", room="board", mark=mark)
            elif typ == "banish":
                tally = {}
                lw = next((x for x in evs if x["type"] == "last_word" and x["speaker"] == e["victim"] and x["seq"] > e["seq"]), None)
                add("host", f"{cast[e['victim']]['name']} has been banished.", HOST_VOICE, who=e["victim"], title="BANISHED", room="round_table", mark=mark)
                if lw and lw.get("text"):
                    add("banish", lw["text"], cv(e["victim"]), who=e["victim"], mark=mark, sub=sub(lw))
            elif typ == "role_reveal":
                rv = e["victim"]
                add("reveal", f"{cast[rv]['name']} was a {'Traitor' if e['role'] == 'traitor' else 'Faithful'}.", HOST_VOICE, who=rv, role=e["role"], frames_min=80, mark=mark)
            elif typ == "end":
                add("end", e["text"], HOST_VOICE, title=e["text"], sub=ep.get("end_sub", ""), frames_min=120)
        if ep.get("end_card"):
            add("end", ep["end_card"], HOST_VOICE, title=ep["end_card"], sub=ep.get("end_sub", ""), frames_min=90)
        total = t + 15
        score = make_score(total / FPS, speech, [s["from"] / FPS for s in segs if s["kind"] in ("host", "reveal", "draw", "title")], seed=n)
        sf.write(out_dir / "score.wav", score, 44100)
        roster = []
        for pid, c in cast.items():
            m = models[c["model"]]
            roster.append({"id": pid, "name": c["name"], "age": c["age"], "gender": c["gender"], "model": m["label"], "maker": m["maker"],
                           "archetype": c["archetype"], "traits": c["traits"], "avatar": c["avatar"], "traitor": pid in traitors})
        tl = {"id": eid, "episode": n, "lang": a.lang, "totalFrames": total, "music": f"traitors/{eid}/score.wav", "cast": roster, "segs": segs}
        (ROOT / f"video/src/traitors/eps/{eid}.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
        print(eid, round(total / FPS, 1), "s", len(segs), "segments", flush=True)
        index.append(eid)
    # the composition index: every timeline file present
    files = sorted(p.stem for p in (ROOT / "video/src/traitors/eps").glob("s1e*.json"))
    lines = ["// Written by traitors/episodes/build.py: every AI Traitors episode timeline.", 'import type { EpTL } from "../TraitorsEp";']
    lines += [f'import t{i} from "./{f}.json";' for i, f in enumerate(files)]
    lines += ["export const episodes: EpTL[] = [" + ", ".join(f"t{i} as unknown as EpTL" for i in range(len(files))) + "];", ""]
    (ROOT / "video/src/traitors/eps/index.ts").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
