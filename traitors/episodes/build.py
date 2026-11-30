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
HUSH = 24                         # the silent beat before a murder, banishment, reveal or the draw
_K = []


def kokoro():
    if not _K:
        from kokoro_onnx import Kokoro
        _K.append(Kokoro(str(ROOT / "models/kokoro-v1.0-timed.onnx"), str(ROOT / "models/voices-v1.0.bin")))
    return _K[0]


SAY_AS = {"Naidu": "Nye-doo", "Nuzvid": "Noo-zee-veed", "Iyer": "Eye-yer", "Sethi": "Saythee", "Mirza": "Meer-za",
          "Siddiqui": "Siddeekee", "Arjun": "Ar-joon", "Raghav": "Raa-guv", "Kabir": "Kuh-beer", "Ananya": "Ah-nun-ya",
          "Devi": "Day-vee", "Ms.": "Miz", "Mrs.": "Missus", "Tanvi": "Tun-vee", "Desai": "Day-sigh", "Meera": "Meeraa", "Qwen": "Kwen"}   # the voice only (render review: "Nidu", "Sethai")


def speakable(text):
    """What the TTS reads: the logged text with only typography normalised (quotes, dashes, emoji) and a few names
    respelled so the voices say them right; the subtitle shows the log text verbatim."""
    for k, v in SAY_AS.items():
        text = re.sub(rf"\b{re.escape(k)}(?!\w)", v, text)
    t = re.sub(r"[‘’]", "'", text)
    t = re.sub(r"[“”]", '"', t)
    t = re.sub(r"[–—]", ", ", t)
    t = re.sub(r"[^\w\s.,!?;:'\"()%₹&/-]", "", t)
    return t.strip()


def voice(text, v, speed, out_dir):
    tr = "traitor" in text.lower()
    key = hashlib.md5(f"{v}|{speed}|{speakable(text)}{'|ph1' if tr else ''}".encode()).hexdigest()[:12]
    p = out_dir / f"{key}.wav"
    if not p.exists():
        k = kokoro()
        if tr:   # American voices flap the t ("traders", in the EP1 review transcript): voice "Traitor" with a hard t
            ph = k.tokenizer.phonemize(speakable(text), "en-us")
            ph = ph.replace("tɹˈeɪɾɚ", "tɹˈeɪtɚ").replace("tɹeɪɾɚ", "tɹeɪtɚ")
            s, sr = k.create(ph, voice=v, speed=speed, lang="en-us", is_phonemes=True)
        else:
            s, sr = k.create(speakable(text), voice=v, speed=speed, lang="en-us")
        sf.write(p, s, sr)
    a, sr = sf.read(p)
    return p, len(a) / sr


# The Telugu edition: the contestants keep their own recorded English voices (Telugu subtitles are a translation, marked
# as such); the host's announcements are spoken in Telugu by one free local Parler voice (Bujji, Nov 28).
HOST_TE = "Prakash speaks in a deep, calm and dramatic voice, like the host of a TV mystery show, at a moderate pace. The recording is very clear, close-up, studio quality, with no background noise."
TE_NUM = {1: "వన్", 2: "టూ", 3: "త్రీ", 4: "ఫోర్", 5: "ఫైవ్", 6: "సిక్స్", 7: "సెవెన్"}
RULES_LONG = ("The rules. Three of them will secretly be Traitors; the rest are Faithfuls. Every night, the Traitors murder "
              "one Faithful. Every day, everyone votes one player out. The Faithfuls win if they banish every Traitor.")
RULES_SHORT = "Every player is a free AI model. Every night, the Traitors murder one Faithful. Every day, everyone votes one player out."
ZW = "\u200c"


def j(name, suffix):
    """Telugu case ending joined to a name, as it is written ("అనన్యకి", "విక్రమ్‌కి"), not "అనన్య కి" (Telugu review)."""
    return name + (ZW if name.endswith("్") else "") + suffix


RULES_TE_LONG = ("రూల్స్ ఇవి: ట్రెయిటర్స్ కానివాళ్ళు ఫెయిత్‌ఫుల్స్. ప్రతి రాత్రి, ట్రెయిటర్స్ ఒకరిని చంపుతారు. "
                 "ప్రతి పగలు, అందరూ ఓటేసి ఒకరిని బయటకు పంపుతారు. ట్రెయిటర్స్ అందరూ బయటకు వెళ్తే, ఫెయిత్‌ఫుల్స్ గెలుస్తారు.")
RULES_TE_SHORT = "ప్రతి ప్లేయర్ ఒక ఫ్రీ కంప్యూటర్ మోడల్. రాత్రి, ట్రెయిటర్స్ ఒకరిని చంపుతారు. పగలు, అందరూ ఓటేసి ఒకరిని బయటకు పంపుతారు."
TE_WORD = {1: "ఒకటి", 2: "రెండు", 3: "మూడు", 4: "నాలుగు", 5: "ఐదు", 6: "ఆరు", 7: "ఏడు", 8: "ఎనిమిది"}
TE_PEOPLE = {2: "ఇద్దరికి", 3: "ముగ్గురికి", 4: "నలుగురికి", 5: "ఐదుగురికి", 6: "ఆరుగురికి"}


def te_count(pairs):
    """The spoken Telugu count in Telugu numbers: "విక్రమ్‌కి నాలుగు, ఫరాకి మూడు, మిగతా నలుగురికి తలా ఒకటి";
    two names with the same count take "చెరో" (Telugu review). The board shows every name."""
    groups = [(v, [k for k, w in pairs if w == v]) for v in sorted({w for _, w in pairs}, reverse=True)]
    out = []
    for i, (v, ks) in enumerate(groups):
        last = i == len(groups) - 1
        if len(ks) == 1:
            out.append(f"{j(ks[0], 'కి')} {TE_WORD.get(v, v)}")
        elif last and len(groups) > 1 and len(ks) > 2:
            out.append(f"మిగతా {TE_PEOPLE.get(len(ks), len(ks))} తలా {TE_WORD.get(v, v)}")
        elif len(ks) == 2:
            out.append(f"{j(ks[0], 'కి')}, {j(ks[1], 'కి')} చెరో {TE_WORD.get(v, v)}")
        else:
            out.append(", ".join(j(k, "కి") for k in ks) + f" తలా {TE_WORD.get(v, v)}")
    return ", ".join(out) + "."


TE_DAY = {1: "మొదటి", 2: "రెండో", 3: "మూడో", 4: "నాలుగో", 5: "ఐదో"}
TE_SHORT = {"lakshmi": "లక్ష్మి"}   # "లక్ష్మీ దేవి" alone can be heard as the goddess (Telugu review)


def host_te(kind, cast, **kw):
    n = lambda pid: TE_SHORT.get(pid) or cast[pid].get("name_te", cast[pid]["name"])
    if kind == "title":
        return kw.get("premise") or f"ట్రెయిటర్స్. ఎపిసోడ్ {TE_NUM.get(kw['n'], kw['n'])}."
    if kind == "murder":
        v = n(kw["victim"])
        d = f"{TE_DAY[kw['day']]} రోజు, " if kw.get("day") in TE_DAY else ""
        return f"{d}{v}, పొద్దున్న బ్రేక్‌ఫాస్ట్‌కి రాలేదు. రాత్రి, ట్రెయిటర్స్ {j(v, 'ని')} చంపేశారు. {v}, ఒక ఫెయిత్‌ఫుల్."
    if kind == "banish":
        return f"రౌండ్ టేబుల్, {j(n(kw['victim']), 'ని')} బయటకు పంపింది."
    if kind == "reveal":
        return f"{n(kw['victim'])}, ఒక {'ట్రెయిటర్' if kw['role'] == 'traitor' else 'ఫెయిత్‌ఫుల్'}."
    if kind == "draw":
        return "రోల్స్ రహస్యంగా పంచారు. ముగ్గురు ట్రెయిటర్స్ ఎవరో, చూస్తున్న మనకు మాత్రమే తెలుసు: " + ", ".join(n(x) for x in kw["traitors"]) + "."
    if kind == "tie":
        return "ఓట్లు సమానంగా వచ్చాయి: " + ", ".join(n(x) for x in kw["tied"]) + ". మళ్ళీ ఓటింగ్. టై అయిన ఇద్దరూ ఈసారి ఓటు వేయరు."
    if kind == "result":
        return ("చివరి వరకు నిలిచిన ఇద్దరు: డేనియల్, జెమ్మా త్రీ మోడల్; కబీర్, గ్రానైట్ మోడల్, ఇంట్లో అతి చిన్న సైజు. "
                "ముగ్గురు ట్రెయిటర్స్‌నీ రౌండ్ టేబుల్ పట్టుకుంది.")
    if kind == "end":
        return "ఫెయిత్‌ఫుల్స్ గెలిచారు." if kw["winner"] == "faithful" else "ట్రెయిటర్స్ గెలిచారు."
    return ""


def voice_te(text, out_dir):
    key = hashlib.md5(f"parler|{HOST_TE}|{text}".encode()).hexdigest()[:12]
    p = out_dir / f"{key}.wav"
    if not p.exists():
        sys.path.insert(0, str(ROOT / "pipeline"))
        from parler_tts_local import say
        say("te", text, p, voice=HOST_TE, pause=0.2)
    a, sr = sf.read(p)
    return p, len(a) / sr


ABBR = {"mr", "ms", "mrs", "dr", "st", "vs"}


def sentences(text):
    """Split into sentences on . ! ? (and closing quotes), but not after Mr. / Ms. / Mrs. / Dr."""
    out, start = [], 0
    for m in re.finditer(r"[.!?]+[\"'\u2019\u201d)]*(\s+|$)", text):
        word = re.findall(r"(\w+)$", text[start:m.start()])
        if word and word[-1].lower() in ABBR and text[m.start()] == ".":
            continue
        if re.match(r"\s*[a-z]", text[m.end() - len(m.group(1)):]):   # a sentence never ends before a lowercase word
            continue
        out.append(text[start:m.end()].strip())
        start = m.end()
    if text[start:].strip():
        out.append(text[start:].strip())
    return out


def cut(text, n=None, start=1):
    """Editing by length only (DESIGN.md section 8): keep the first `n` sentences, verbatim; a line the length cap cut
    mid-word ends at its last full sentence. Either way a shortened line is marked with an ellipsis."""
    text = (text or "").strip()
    parts = sentences(text)
    trimmed = False
    if len(parts) > 1 and not re.search(r"[.!?][\"'\u2019\u201d)]*$", parts[-1]):
        parts = parts[:-1]; trimmed = True   # the cap's cut-off fragment
    lead = start > 1 and len(parts) >= start
    if lead:
        parts = parts[start - 1:]
    if n and len(parts) > n:
        parts = parts[:n]; trimmed = True
    if len(parts) == 1 and not re.search(r"[.!?…][\"'\u2019\u201d)]*$", parts[0]):
        trimmed = True   # one sentence the cap cut off: mark it as cut
    out = " ".join(parts)
    return ("… " if lead else "") + out + (" …" if trimmed else "")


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

        def add(kind, text=None, v=None, frames_min=45, te_host=None, **kw):
            nonlocal t
            seg = {"kind": kind, "from": t, **kw}
            if a.lang == "te" and v == HOST_VOICE and te_host:   # the host speaks Telugu on the Telugu page
                text = te_host
                p, dur = voice_te(text, out_dir)
                sf_ = round(dur * FPS)
                seg.update({"audio": f"traitors/{eid}/{p.name}", "sayFrom": LEAD, "sayFrames": sf_, "frames": max(frames_min, LEAD + sf_ + TAIL)})
                speech.append(((t + LEAD) / FPS, (t + LEAD + sf_) / FPS))
                seg["text"] = text
                segs.append(seg)
                t += seg["frames"]
                return seg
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
            return tr_sub.get(str(e["seq"]), cut(e.get("text", "")) if e.get("text") else "")

        # the cold open: the premise, said aloud from the first second, over the whole cast (render review)
        first_seq = min((y["seq"] if isinstance(y, dict) else y) for y in ep["seqs"])
        gone = [x for x in cast if x not in alive_at[first_seq]]
        add("title", ep["premise"], HOST_VOICE, frames_min=75, title=ep["title"], mark=n > 1, dead=gone, te_host=host_te("title", cast, n=n, premise=ep.get("premise_te")))
        add("rules", RULES_LONG if n == 1 else RULES_SHORT, HOST_VOICE, frames_min=60, n=n, te_host=RULES_TE_LONG if n == 1 else RULES_TE_SHORT)
        tally = {}
        shown = {(y["seq"] if isinstance(y, dict) else y) for y in ep["seqs"]}

        def count():   # the big count after a round of votes (render review: make the tally readable)
            if not tally:
                return
            top = sorted(tally.items(), key=lambda kv: -kv[1])
            first = lambda k, te=False: (cast[k].get("name_te", cast[k]["name"]) if te else cast[k]["name"]).split(" ")[0]
            groups = [(v, [k for k, w in top if w == v]) for v in sorted({w for _, w in top}, reverse=True)]
            parts = []
            for v, ks in groups:
                if len(ks) == 1:
                    parts.append(f"{first(ks[0])}, {v}")
                else:
                    parts.append(", ".join(first(k) for k in ks[:-1]) + f" and {first(ks[-1])}, {v} each")
            add("count", ". ".join(parts) + ".", HOST_VOICE, title="THE COUNT", tally=dict(tally), present=[k for k, _ in top], frames_min=60,
                te_host=te_count([(first(k, True), v) for k, v in top]))
        for item in ep["seqs"]:
            spec_i = item if isinstance(item, dict) else {"seq": item}
            e = dict(by_seq[spec_i["seq"]]) if spec_i["seq"] in by_seq else None
            if e is None or (a.lang != "en" and spec_i["seq"] in ep.get(f"{a.lang}_skip", [])):
                continue   # the Telugu host lines run longer; a few lines are left out of that edition to stay under 3 minutes
            if e.get("text") and e["type"] not in ("announce", "tie", "tie_break", "end", "role_reveal", "banish", "draw"):
                e["text"] = cut(e["text"], spec_i.get("sentences"), spec_i.get("from", 1))
            note = spec_i.get("note")
            typ, who, day = e["type"], e.get("speaker"), e.get("day")
            living = alive_at[e["seq"]]
            mark = bool(traitors) and e["seq"] > (draw["seq"] if draw else 10 ** 9)
            if typ == "intro":
                add("intro", e["text"], cv(who), who=who, n=sum(1 for x in ep["seqs"][:ep["seqs"].index(item) + 1] if by_seq.get(x["seq"] if isinstance(x, dict) else x, {}).get("type") == "intro"), of=len(cast), mark=False, sub=sub(e))
            elif typ == "diary":
                add("diary", e["text"], cv(who), who=who, mark=mark, sub=sub(e), note=note)
            elif typ == "draw":
                names = ", ".join(cast[x]["name"] for x in sorted(draw["traitors"], key=list(cast).index))
                add("hush", frames_min=HUSH, room="tower")
                add("draw", f"The roles have been drawn in secret. Only you, watching, know the three Traitors: {names}.", HOST_VOICE, traitors=draw["traitors"], frames_min=150, te_host=host_te("draw", cast, traitors=sorted(draw["traitors"], key=list(cast).index)))
            elif typ == "night_say":
                add("tower", e["text"], cv(who), who=who, present=[x for x in living if x in traitors], n=day + 1, mark=True, sub=sub(e), note=note)
            elif typ == "announce" and any(x["type"] == "night_say" and x["day"] == day - 1 and x["seq"] in shown for x in evs):
                # the Traitors' vote that night (render review: show the tower's tally), then the announcement
                nv = [x for x in evs if x["day"] == day - 1 and x["phase"] == "night" and (x["type"] == "night_vote" or (x["type"] == "pass" and x.get("kind") == "night_vote"))]
                t2 = {}
                for x in nv:
                    if x["type"] == "night_vote":
                        t2[x["murder"]] = t2.get(x["murder"], 0) + 1
                lost = [cast[x["speaker"]]["name"].split(" ")[0] for x in nv if x["type"] == "pass"]
                ids = [c for c in cast if cast[c]["name"] in t2]
                ids.sort(key=lambda c: -t2[cast[c]["name"]])
                line = ". ".join(f"{cast[c]['name']}, {t2[cast[c]['name']]} {'vote' if t2[cast[c]['name']] == 1 else 'votes'}" for c in ids) + "."
                add("count", line, HOST_VOICE, title="THE TRAITORS' VOTE", tally={c: t2[cast[c]["name"]] for c in ids}, present=ids, frames_min=60, mark=True,
                    note=f"A computer fault lost {lost[0]}'s vote this night (disclosed in our log)." if lost else None,
                    te_host=te_count([(cast[c].get('name_te', cast[c]['name']).split(' ')[0], t2[cast[c]['name']]) for c in ids]))
                m = next((x for x in reversed(evs[:e["seq"]]) if x["type"] == "murder"), None)
                add("hush", frames_min=HUSH, room="breakfast")
                add("host", e["text"], HOST_VOICE, who=m["victim"] if m else None, role="murder", room="breakfast", title="MURDERED IN THE NIGHT", mark=mark, te_host=host_te("murder", cast, victim=m["victim"]) if m else None)
            elif typ == "announce":
                m = next((x for x in reversed(evs[:e["seq"]]) if x["type"] == "murder"), None)
                add("hush", frames_min=HUSH, room="breakfast")
                add("host", e["text"], HOST_VOICE, who=m["victim"] if m else None, role="murder", room="breakfast", title="MURDERED IN THE NIGHT", mark=mark, te_host=host_te("murder", cast, victim=m["victim"]) if m else None)
            elif typ in ("say",):
                room = e.get("room")
                pres = rooms_day.get(day, {}).get(room, living)
                add("room", e["text"], cv(who), who=who, room=room, present=[x for x in pres if x in living], n=day, mark=mark, sub=sub(e), note=note)
            elif typ == "whisper":
                add("whisper", e["text"], cv(who), who=who, to=e["to"], n=day, mark=mark, sub=sub(e), note=note)
            elif typ in ("rt_say", "rt_reply"):
                add("rt", e["text"], cv(who), who=who, present=living, n=day, mark=mark, sub=sub(e), note=note)
            elif typ == "vote_reveal":
                tgt = next(x for x in cast if cast[x]["name"] == e["vote"])
                tally[tgt] = tally.get(tgt, 0) + 1
                # the roll call moves fast; the reason stays up only for the Traitors' votes and the flagged ones (render review)
                slow = who in traitors or bool(note)
                add("vote", cast[tgt]["name"].split(" ")[0] + ".", cv(who), who=who, vote=tgt, reason=tr_sub.get(f"{e['seq']}r", cut(e.get("reason", ""), 1)) if slow else None,
                    tally=dict(tally), present=living, n=day, mark=mark, frames_min=75 if slow else 40, note=note)
            elif typ == "tie":
                count()
                tally = {}
                tied = [x for x in cast if cast[x]["name"] in e.get("among", [])]
                add("host", e["text"] + " The two tied players sit out the revote.", HOST_VOICE, title="A TIE", room="board", present=tied, mark=mark, te_host=host_te("tie", cast, tied=tied))
            elif typ == "tie_break":
                add("host", f"{e.get('text', '')} {e.get('result', '')}.", HOST_VOICE, title="THE DRAW", room="board", mark=mark)
            elif typ == "banish":
                count()
                tally = {}
                lw = next((x for x in evs if x["type"] == "last_word" and x["speaker"] == e["victim"] and x["seq"] > e["seq"]), None)
                add("hush", frames_min=HUSH, room="round_table")
                add("host", f"{cast[e['victim']]['name']} has been banished.", HOST_VOICE, who=e["victim"], title="BANISHED", room="round_table", mark=mark, te_host=host_te("banish", cast, victim=e["victim"]))
                if lw and lw.get("text"):
                    lwt = cut(lw["text"], ep.get("last_words"))
                    add("banish", lwt, cv(e["victim"]), who=e["victim"], mark=mark, sub=tr_sub.get(str(lw["seq"]), lwt))
            elif typ == "role_reveal":
                rv = e["victim"]
                add("hush", frames_min=HUSH, room="round_table")
                add("reveal", f"{cast[rv]['name']} was a {'Traitor' if e['role'] == 'traitor' else 'Faithful'}.", HOST_VOICE, who=rv, role=e["role"], frames_min=80, mark=mark, te_host=host_te("reveal", cast, victim=rv, role=e["role"]))
            elif typ == "end":
                add("hush", frames_min=HUSH, room="title")
                add("end", e["text"], HOST_VOICE, title=e["text"], sub=ep.get("end_sub", ""), frames_min=75, te_host=host_te("end", cast, winner=e.get("winner")))
                if ep.get("result"):
                    alive_end = [x for x in alive_at[e["seq"]]]
                    tr = sorted(traitors, key=list(cast).index)
                    out_day = {x["victim"]: x["day"] for x in evs if x["type"] == "banish"}
                    add("result", ep["result"], HOST_VOICE, frames_min=150, winners=alive_end, traitors=tr, outDay=out_day,
                        title="SEASON 1 RESULT", te_host=host_te("result", cast))
        if ep.get("end_card"):
            add("end", ep["end_card"], HOST_VOICE, title=ep["end_card"], sub=ep.get("end_sub", ""), frames_min=90, te_host=ep.get("end_card_te"))
        total = t + 15
        hits = [s["from"] / FPS for s in segs if s["kind"] in ("host", "reveal", "draw", "title", "end", "result")]
        drops = [s["from"] / FPS for i, s in enumerate(segs) if i and segs[i - 1]["kind"] == "hush"]
        ends = [s["from"] / FPS for s in segs if s["kind"] in ("end", "result")]
        ticks = [(s["from"] + s.get("sayFrom", 0)) / FPS for s in segs if s["kind"] == "vote"]
        night = [(s["from"] / FPS, (s["from"] + s["frames"]) / FPS) for s in segs if s["kind"] == "tower" or (s["kind"] == "count" and s.get("title") == "THE TRAITORS' VOTE")]
        stings = [s["from"] / FPS for s in segs if s["kind"] in ("reveal", "draw") or (s["kind"] == "end" and n == 6)]
        score = make_score(total / FPS, speech, hits, seed=n, drops=drops, ticks=ticks, night=night, stings=stings, lift=ends[0] if ends else None)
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
    files = sorted(p.stem for p in (ROOT / "video/src/traitors/eps").glob("*.json"))
    lines = ["// Written by traitors/episodes/build.py: every AI Traitors episode timeline.", 'import type { EpTL } from "../TraitorsEp";']
    lines += [f'import t{i} from "./{f}.json";' for i, f in enumerate(files)]
    lines += ["export const episodes: EpTL[] = [" + ", ".join(f"t{i} as unknown as EpTL" for i in range(len(files))) + "];", ""]
    (ROOT / "video/src/traitors/eps/index.ts").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
