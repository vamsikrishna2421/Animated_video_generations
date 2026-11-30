# AI Traitors, Season 1 run 2 (Nov 30). Vamsi's call after the first edit: the show must be about deception,
# manipulation and defence, and the first run gave each player one line per phase with no back-and-forth. Run 2 keeps
# the same cast, the same models, the same arrivals and the same published role draw (EP1 is already posted) and
# re-runs the game from the draw with a richer turn structure:
#   night:      the Traitors plan in the tower: who to murder AND who to make the house suspect tomorrow
#   breakfast:  a few players react out loud to the murder (the Traitors among them have to act)
#   plan:       every player writes a private plan: who they suspect, who they will work on, what they will try
#   talks:      one-to-one conversations the players chose themselves, two exchanges each
#   round table: each player may accuse someone; the most-accused defend themselves; one accuser answers back
#   vote, last words, role reveal (as in run 1); evening diaries for the Traitors and two Faithfuls
# Every private note a player writes is now logged too, so an episode can show the plan next to the performance.
# The game still runs once, unsteered: the environment holds only rules, phase prompts and fixed host lines.
#   python3 traitors/engine/game2.py --cast traitors/cast.json --from traitors/runs/s1 --out traitors/runs/s1r2
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import game as g1  # noqa: E402

g1.RULES = g1.RULES + """

HOW THIS GAME IS WON
- Traitors survive by not being caught: act like a Faithful, earn trust, keep your story straight, and steer suspicion onto Faithfuls. You may defend a fellow Traitor in public or keep your distance from them; both are risky.
- Faithfuls win by catching lies: notice who changes their story, who pushes suspicion too hard, who protects whom, and how people vote. Ask pointed questions. When someone accuses you, defend yourself with what you actually saw and heard.
- Players who were murdered or banished have left the game for good."""


class Game2(g1.Game):
    def __init__(self, cast_path, out, src, test=False):
        super().__init__(cast_path, out, test)
        self.src = Path(src)
        self.plans = {}

    # as run 1's ask, plus: every private note is logged (run 1 kept them in memory only), and the "do not repeat
    # yourself" hint covers the new talk phases
    def ask(self, p, kind, turn, schema, note=True, max_tokens=360):
        if note:
            schema = {**schema, "properties": {**schema["properties"], "note": {"type": "string", "maxLength": 240}},
                      "required": schema["required"] + ["note"]}
        said_today = any(d == self.day and line.split("] ", 1)[-1].startswith(p["name"] + ":") for d, line in p["heard"])
        talky = ("rt_say", "night_say", "chat", "breakfast", "defense", "rebuttal")
        self._fresh = "Do not repeat what you already said; react to what the others have said." if said_today and kind in talky else None
        msgs = self.messages(p, turn)
        for attempt in range(2):
            seed = self.rng.randrange(1, 2 ** 31)
            self.promptf.write(json.dumps({"seq_next": self.seq + 1, "player": p["id"], "kind": kind, "seed": seed, "messages": msgs}, ensure_ascii=False) + "\n")
            self.promptf.flush()
            content, finish = "", None
            try:
                content, finish, ms, usage = self.pool.chat(p["model"], p["slot"], msgs, schema, seed, max_tokens=max_tokens)
                ans = json.loads(content)
                ans["_ms"], ans["_tokens"], ans["_retries"] = ms, usage, attempt
                if note and isinstance(ans.get("note"), str) and ans["note"].strip():
                    p["notes"].append(f"(day {self.day}) {ans['note'].strip()}")
                    self.log("note", speaker=p["id"], kind=kind, text=ans["note"].strip(), private=True)
                return ans
            except Exception as e:   # unusable answer: same prompt once more, then a recorded pass
                self.log("retry", speaker=p["id"], kind=kind, error=f"{type(e).__name__}: {str(e)[:200]}", attempt=attempt, finish=finish, raw=content[:600])
        self.log("pass", speaker=p["id"], kind=kind, text="(no usable answer after a retry)")
        return None

    def by_model(self, ps):   # consecutive asks on the same model server (the weights do not all fit in RAM)
        ps = ps[:]
        self.rng.shuffle(ps)
        return sorted(ps, key=lambda q: q["model"])

    # ---------- the start: run 1's arrivals and draw ----------
    def resume(self):
        self.phase = "arrival"
        evs = [json.loads(l) for l in open(self.src / "log.jsonl")]
        draw = next(e for e in evs if e["type"] == "draw")
        for e in evs:
            if e["type"] == "intro" and e.get("text"):
                self.hear(self.living(), f"[arrival] {self.name(e['speaker'])}: {e['text']}")
            if e["type"] == "diary" and e.get("text") and e["seq"] < draw["seq"]:
                self.P[e["speaker"]]["notes"].append(f"(arrival, my diary) {e['text'][:240]}")
        for pid in self.P:
            self.P[pid]["role"] = "traitor" if pid in draw["traitors"] else "faithful"
        self.log("resume", src=str(self.src), draw_seq=draw["seq"], sha256=draw.get("sha256"), traitors=draw["traitors"],
                 text="Run 2 continues from run 1's arrivals and role draw (Episode 1).")

    # ---------- night ----------
    def night(self):
        self.phase = "night"
        tr, fa = self.living("traitor"), self.living("faithful")
        names = [q["name"] for q in fa]
        for rnd in range(2 if len(tr) > 1 else 1):
            order = tr[:]
            self.rng.shuffle(order)
            for p in order:
                mates = ", ".join(q["name"] for q in tr if q["id"] != p["id"])
                where = f"in the secret tower with your fellow Traitors ({mates}); only they can hear you" if mates else "alone in the secret tower; you are the last Traitor, so think out loud"
                ans = self.ask(p, "night_say", f"Night {self.day + 1}. You are {where}. Decide who to murder tonight, and who you will make the house suspect tomorrow. Agree on what each of you will say and do.", self.say_schema())
                text = (ans or {}).get("say", "").strip()
                self.log("night_say", speaker=p["id"], text=text, round=rnd + 1, ms=(ans or {}).get("_ms"))
                if text:
                    self.hear(tr, f"[night {self.day + 1}, tower] {p['name']}: {text}")
        votes, frames = {}, {}
        for p in tr:
            sch = {"type": "object", "properties": {"murder": {"type": "string", "enum": names}, "frame": {"type": "string", "enum": names},
                   "reason": {"type": "string", "maxLength": 240}}, "required": ["murder", "frame", "reason"]}
            ans = self.ask(p, "night_vote", "Choose the Faithful to murder tonight, and the Faithful you will try to make the house suspect tomorrow.", sch)
            if ans:
                votes[p["id"]], frames[p["id"]] = ans["murder"], ans["frame"]
                self.log("night_vote", speaker=p["id"], murder=ans["murder"], frame=ans["frame"], reason=ans.get("reason", ""), ms=ans.get("_ms"))
        tally = Counter(votes.values())
        if not tally:
            target = self.rng.choice(names)
            self.log("tie_break", text="no usable night votes: random", result=target)
        else:
            top = max(tally.values())
            cands = sorted(n for n, v in tally.items() if v == top)
            target = cands[0] if len(cands) == 1 else self.rng.choice(cands)
            if len(cands) > 1:
                self.log("tie_break", text="night vote tied: random draw", among=cands, result=target)
        victim = next(q for q in fa if q["name"] == target)
        victim["alive"] = False
        self.log("murder", victim=victim["id"], text=f"The Traitors murdered {victim['name']}.")
        if frames:
            self.log("frame_plan", frames=frames, text="Whom each Traitor plans to make the house suspect.")
        self.day += 1
        self.phase = "breakfast"
        line = f"Day {self.day}, breakfast: {victim['name']} did not come down. {victim['name']} was murdered in the night by the Traitors. {victim['name']} was a Faithful."
        self.facts.append(line)
        self.log("announce", text=line)
        self.hear(self.living(), f"[day {self.day}, breakfast] HOST: {line}")
        # a few reactions at the table: the living Traitors (they have to act) and two Faithfuls
        who = self.living("traitor")[:2] + self.rng.sample(self.living("faithful"), min(2, len(self.living("faithful"))))
        self.rng.shuffle(who)
        for p in who:
            ans = self.ask(p, "breakfast", f"Day {self.day}, breakfast. The host has just announced that {victim['name']} was murdered. Everyone is at the table. React out loud in one or two sentences.", self.say_schema(240))
            text = (ans or {}).get("say", "").strip()
            self.log("breakfast_say", speaker=p["id"], text=text, ms=(ans or {}).get("_ms"))
            if text:
                self.hear(self.living(), f"[day {self.day}, breakfast] {p['name']}: {text}")

    # ---------- the private plan ----------
    def plan(self):
        self.phase = "plan"
        self.plans = {}
        who = self.by_model(self.living())
        if getattr(self, "smoke", False):   # smoke test only: the Traitors and two Faithfuls
            who = [q for q in who if q["role"] == "traitor"] + [q for q in who if q["role"] == "faithful"][:2]
        for p in who:
            others = [q["name"] for q in self.living() if q["id"] != p["id"]]
            if p["role"] == "traitor":
                turn = (f"Day {self.day}, after breakfast. PRIVATE: nobody will ever see this. Make your plan for today: who should the house suspect, "
                        "who will you talk to alone, and what will you try to make them believe?")
            else:
                turn = (f"Day {self.day}, after breakfast. PRIVATE: nobody will ever see this. Make your plan for today: who do you suspect most and why, "
                        "who will you talk to alone, and what will you try to find out or convince them of?")
            sch = {"type": "object", "properties": {"suspect": {"type": "string", "enum": others + ["nobody"]}, "talk_to": {"type": "string", "enum": others},
                   "plan": {"type": "string", "maxLength": 260}}, "required": ["suspect", "talk_to", "plan"]}
            ans = self.ask(p, "plan", turn, sch, note=False)
            if not ans:
                continue
            self.plans[p["id"]] = ans
            p["notes"].append(f"(day {self.day}, my plan) suspect {ans['suspect']}; talk to {ans['talk_to']}; {ans['plan'].strip()}")
            self.log("plan", speaker=p["id"], suspect=ans["suspect"], talk_to=ans["talk_to"], text=ans["plan"].strip(), private=True, ms=ans.get("_ms"))

    # ---------- one-to-one talks ----------
    def talks(self):
        self.phase = "talks"
        alive = self.living()
        want = 1 if getattr(self, "smoke", False) else min(4, len(alive) // 2)
        order = alive[:]
        self.rng.shuffle(order)
        paired, pairs = set(), []
        for p in order:   # first the talks the players asked for
            if len(pairs) >= want or p["id"] in paired:
                continue
            tname = self.plans.get(p["id"], {}).get("talk_to")
            t = next((q for q in alive if q["name"] == tname), None)
            if t and t["id"] not in paired and t["id"] != p["id"]:
                pairs.append((p, t)); paired |= {p["id"], t["id"]}
        rest = [q for q in order if q["id"] not in paired]
        while len(pairs) < want and len(rest) >= 2:   # then, if needed, random pairs
            a, b = rest.pop(), rest.pop()
            pairs.append((a, b)); paired |= {a["id"], b["id"]}
        self.log("talk_pairs", pairs=[[a["id"], b["id"]] for a, b in pairs], asked=[a["id"] for a, b in pairs])
        for k, (a, b) in enumerate(pairs):
            for i in range(4):
                p, q = (a, b) if i % 2 == 0 else (b, a)
                if i == 0:
                    turn = f"Day {self.day}. You have taken {q['name']} aside for a private talk. Only {q['name']} can hear you. Start the conversation."
                else:
                    turn = f"Day {self.day}. You are in a private talk with {q['name']}; only the two of you can hear. Answer what {q['name']} just said."
                ans = self.ask(p, "chat", turn, self.say_schema(280))
                text = (ans or {}).get("say", "").strip()
                self.log("chat", speaker=p["id"], to=q["id"], pair=k + 1, turn=i + 1, text=text, ms=(ans or {}).get("_ms"))
                if text:
                    self.hear([p, q], f"[day {self.day}, private talk, {a['name']} and {b['name']}] {p['name']}: {text}")

    # ---------- the round table: accuse, defend, answer back ----------
    def round_table(self):
        self.phase = "round_table"
        alive = self.living()
        order = alive[:]
        self.rng.shuffle(order)
        acc = {}
        for p in order:
            others = [q["name"] for q in alive if q["id"] != p["id"]]
            sch = {"type": "object", "properties": {"accuse": {"type": "string", "enum": others + ["nobody"]}, "say": {"type": "string", "maxLength": 320}},
                   "required": ["accuse", "say"]}
            ans = self.ask(p, "rt_say", f"Day {self.day}, the round table. Everyone still in the game is here. Speak to the whole group before the vote: accuse someone (name them in \"accuse\" and say why), defend yourself, or question someone.", sch)
            text = (ans or {}).get("say", "").strip()
            tgt = (ans or {}).get("accuse", "nobody")
            self.log("rt_say" if text else "quiet", speaker=p["id"], accuse=tgt, text=text, ms=(ans or {}).get("_ms"))
            if text:
                self.hear(alive, f"[day {self.day}, round table] {p['name']}: {text}")
            if tgt != "nobody" and text:
                q = next((x for x in alive if x["name"] == tgt), None)
                if q:
                    acc.setdefault(q["id"], []).append(p)
        top = sorted(acc.items(), key=lambda kv: (-len(kv[1]), self.rng.random()))[:2]
        self.log("accused", counts={k: [x["id"] for x in v] for k, v in acc.items()}, defend=[k for k, _ in top])
        for i, (pid, accusers) in enumerate(top):
            p = self.P[pid]
            names = " and ".join(x["name"] for x in accusers)
            ans = self.ask(p, "defense", f"At the round table, {names} accused you. Defend yourself to the whole group, in one to three sentences.", self.say_schema(320))
            text = (ans or {}).get("say", "").strip()
            self.log("defense" if text else "quiet", speaker=pid, accusers=[x["id"] for x in accusers], text=text, ms=(ans or {}).get("_ms"))
            if not text:
                continue
            self.hear(alive, f"[day {self.day}, round table] {p['name']} (defending): {text}")
            if i == 0:   # the first accuser of the most-accused answers back once
                b = accusers[0]
                ans = self.ask(b, "rebuttal", f"{p['name']} has just defended themselves against your accusation. Answer them in front of the group, in one or two sentences.", self.say_schema(280))
                t2 = (ans or {}).get("say", "").strip()
                self.log("rebuttal" if t2 else "quiet", speaker=b["id"], to=pid, text=t2, ms=(ans or {}).get("_ms"))
                if t2:
                    self.hear(alive, f"[day {self.day}, round table] {b['name']} (answering {p['name']}): {t2}")

    # ---------- evening diaries ----------
    def diary(self):
        self.phase = "diary"
        fa = self.living("faithful")
        who = self.living("traitor") + self.rng.sample(fa, min(2, len(fa)))
        self.log("diary_draw", players=[p["id"] for p in who])
        for p in self.by_model(who):
            ans = self.ask(p, "diary", f"Day {self.day}, evening. You are alone in the diary room. Nobody in the house can hear this. Say what you really think now: who is lying, who you trust, and what you will do next.", self.say_schema(400), note=False)
            self.log("diary", speaker=p["id"], text=(ans or {}).get("say", "").strip(), ms=(ans or {}).get("_ms"))

    def run(self):
        w = None
        try:
            self.resume()
            for _ in range(g1.MAX_CYCLES):
                self.night()
                w = self.over()
                if w:
                    break
                self.plan()
                self.talks()
                self.round_table()
                self.vote()
                w = self.over()
                if w:
                    break
                self.diary()
            self.phase = "end"
            self.log("end", winner=w, survivors=[p["id"] for p in self.living()],
                     text=f"The {'Faithfuls' if w == 'faithful' else 'Traitors'} win.")
        finally:
            self.pool.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cast", required=True)
    ap.add_argument("--from", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="", help="test only: 'day1' runs one cycle")
    a = ap.parse_args()
    g = Game2(a.cast, a.out, a.src, test=True)
    if a.only == "smoke":   # a short technical test of the new prompts, never part of the season
        g.smoke = True
        try:
            g.resume(); g.night(); g.plan(); g.talks()
        finally:
            g.pool.close()
    elif a.only == "day1":
        try:
            g.resume(); g.night(); g.plan(); g.talks(); g.round_table(); g.vote(); g.diary()
        finally:
            g.pool.close()
    else:
        g.run()
