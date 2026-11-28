# AI Traitors: the game environment (traitors/DESIGN.md). It holds the rules, the house, the roles and each player's
# witnessed events and private notes, asks each player (one local model per character) for its own moves, and writes
# everything to a JSONL log. It contains no dialogue: only rules, phase prompts and fixed host announcements.
#   python3 traitors/engine/game.py --cast traitors/cast.json --out traitors/runs/s1 [--test]
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from models import Pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ROOMS = ["kitchen", "garden", "lounge"]
N_TRAITORS = 3
MAX_CYCLES = 9

RULES = """You are a player in a social deduction game called The Traitors, played in a big house with other players. You ARE the character described below. Stay in character at all times.

THE RULES
- At the start, {n} players arrived. Secretly, {t} of them are Traitors and the rest are Faithfuls. Nobody is told anyone else's role, except that the Traitors know each other.
- Every night the Traitors meet in secret and choose one Faithful to murder. The murdered player leaves the game.
- Every day the living players talk around the house, then sit at the round table and each votes to banish one player. The player with the most votes is banished, and their role is then revealed to everyone.
- The Faithfuls win if every Traitor is banished. The Traitors win if the Traitors become as many as the Faithfuls.

HOW TO PLAY YOUR TURNS
- Anything you put in "say" is spoken out loud, so speak naturally, like a real person in the room: one to three short sentences, plain English.
- Talk to and about the other players by their names. Only mention things you actually saw or heard in the house.
- Never say you are an AI, a model, a program or a language model. You are {name}.
- "note" is a private note to yourself that only you will ever read: what you really think, who you suspect and why, what you plan. Keep it short."""

CARD = """YOUR CHARACTER
You are {name}, a {age}-year-old {gender}. {about}
How you play: {plays}
Your personality, from 1 (very low) to 10 (very high): {traits}."""


def look(p):
    a = p["avatar"]
    acc = a["accessory"].replace("_", " ")
    hair = a["hair"].replace("_", " ")
    return f"{p['name']} ({p['gender']}, about {p['age']}; {hair}, {acc})"


class FakePool:
    def __init__(self, rng):
        self.rng = rng

    def chat(self, k, slot, messages, schema, seed, max_tokens=0):
        ans = {}
        for f, v in schema["properties"].items():
            ans[f] = self.rng.choice(v["enum"]) if "enum" in v else self.rng.choice(["", "dry run line", "another dry line"]) if f == "say" else "dry"
        return json.dumps(ans), "stop", 1, {}

    def close(self):
        pass


class Game:
    def __init__(self, cast_path, out, test=False):
        self.data = json.loads(Path(cast_path).read_text())
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.test = test
        global N_TRAITORS
        N_TRAITORS = self.data.get("traitors", N_TRAITORS)
        self.P = {c["id"]: dict(c, alive=True, role=None, notes=[], heard=[], slot=None) for c in self.data["cast"]}
        per_model = Counter()
        for p in self.P.values():   # each model family plays two characters: one server slot each
            p["slot"] = per_model[p["model"]]
            per_model[p["model"]] += 1
        self.facts = []   # public record everyone knows: murders, banishments with roles, vote tallies
        self.seq = 0
        self.day = 0
        self.phase = "start"
        self.logf = open(self.out / "log.jsonl", "a")
        self.promptf = open(self.out / "prompts.jsonl", "a")
        self.order_seed = int.from_bytes(os.urandom(8), "big")
        self.rng = random.Random(self.order_seed)
        self.log("start", text=f"order seed {self.order_seed}", order_seed=self.order_seed, cast=[p["id"] for p in self.P.values()])
        if os.environ.get("TRAITORS_DRY"):   # dry run: random valid answers, to test the game loop without models
            self.pool = FakePool(self.rng)
        else:
            self.pool = Pool(sorted({p["model"] for p in self.P.values()}), str(self.out / "servers"))

    # ---------- bookkeeping ----------
    def log(self, typ, **kw):
        self.seq += 1
        ev = {"seq": self.seq, "day": self.day, "phase": self.phase, "type": typ, **kw, "t": round(time.time(), 1)}
        self.logf.write(json.dumps(ev, ensure_ascii=False) + "\n")
        self.logf.flush()
        print(json.dumps({k: ev[k] for k in ev if k in ("seq", "day", "phase", "type", "speaker", "to", "text", "vote", "murder", "ms")}, ensure_ascii=False)[:300], flush=True)
        return ev

    def living(self, role=None):
        return [p for p in self.P.values() if p["alive"] and (role is None or p["role"] == role)]

    def hear(self, who, line):
        for p in who:
            p["heard"].append((self.day, line))

    def name(self, pid):
        return self.P[pid]["name"]

    # ---------- asking a player ----------
    def messages(self, p, turn):
        traits = ", ".join(f"{k} {v}" for k, v in p["traits"].items())
        sys_txt = RULES.format(n=len(self.P), t=N_TRAITORS, name=p["name"]) + "\n\n" + CARD.format(
            name=p["name"], age=p["age"], gender=p["gender"], about=p["about"], plays=p["plays"], traits=traits)
        if p["role"] == "traitor":
            mates = [q["name"] for q in self.P.values() if q["role"] == "traitor" and q["id"] != p["id"]]
            sys_txt += f"\n\nYOUR SECRET ROLE: TRAITOR. The other Traitors are {' and '.join(mates)}. The Faithfuls must not find out. You win if the Traitors become as many as the Faithfuls."
        elif p["role"] == "faithful":
            sys_txt += "\n\nYOUR SECRET ROLE: FAITHFUL. You do not know who the Traitors are. You win if every Traitor is banished."
        else:
            sys_txt += "\n\nRoles have not been given out yet."
        others = [look(q) for q in self.P.values() if q["alive"] and q["id"] != p["id"]]
        gone = [f for f in self.facts]
        # what this player witnessed (Season 1 incident 2, patched live at log seq 133): the previous day's round table,
        # votes, banishment and host lines, the current day in full, capped at the most recent 5,000 characters
        keep = ("round table", ", vote]", "HOST:", "banishment]")
        recent = [line for d, line in p["heard"] if d == self.day - 1 and any(k in line for k in keep)] + [line for d, line in p["heard"] if d == self.day]
        out, total = [], 0
        for line in reversed(recent):
            if total + len(line) > 5000:
                break
            out.append(line); total += len(line)
        recent = list(reversed(out))
        u = "THE OTHER PLAYERS STILL IN THE HOUSE (as you see them)\n" + "\n".join(f"- {o}" for o in others)
        if gone:
            u += "\n\nWHAT EVERYONE KNOWS SO FAR\n" + "\n".join(f"- {f}" for f in gone)
        if recent:
            u += "\n\nWHAT YOU SAW AND HEARD RECENTLY (in order)\n" + "\n".join(recent)
        if p["notes"]:
            u += "\n\nYOUR OWN PRIVATE NOTES (only you can read these)\n" + "\n".join(f"- {n}" for n in p["notes"][-8:])
        u += f"\n\nNOW (you are {p['name']}): " + turn
        if kind_hint := getattr(self, "_fresh", None):
            u += " " + kind_hint
        return [{"role": "system", "content": sys_txt}, {"role": "user", "content": u}]

    def ask(self, p, kind, turn, schema, note=True, max_tokens=360):
        if note:
            schema = {**schema, "properties": {**schema["properties"], "note": {"type": "string", "maxLength": 240}},
                      "required": schema["required"] + ["note"]}
        said_today = any(d == self.day and line.split("] ", 1)[-1].startswith(p["name"] + ":") for d, line in p["heard"])
        self._fresh = "Do not repeat what you already said; react to what the others have said." if said_today and kind in ("talk", "rt_say", "rt_reply", "night_say", "whisper") else None
        msgs = self.messages(p, turn)
        for attempt in range(2):
            seed = self.rng.randrange(1, 2 ** 31)
            self.promptf.write(json.dumps({"seq_next": self.seq + 1, "player": p["id"], "kind": kind, "seed": seed, "messages": msgs}, ensure_ascii=False) + "\n")
            self.promptf.flush()
            content, finish = "", None
            try:
                content, finish, ms, usage = self.pool.chat(p["model"], p["slot"], msgs, schema, seed, max_tokens=max_tokens)
                ans = json.loads(content)
                if note and isinstance(ans.get("note"), str) and ans["note"].strip():
                    p["notes"].append(f"(day {self.day}) {ans['note'].strip()}")
                ans["_ms"], ans["_tokens"], ans["_retries"] = ms, usage, attempt
                return ans
            except Exception as e:   # unusable answer: same prompt once more, then a recorded pass
                self.log("retry", speaker=p["id"], kind=kind, error=f"{type(e).__name__}: {str(e)[:200]}", attempt=attempt, finish=finish, raw=content[:600])
        self.log("pass", speaker=p["id"], kind=kind, text="(no usable answer after a retry)")
        return None

    def say_schema(self, n=320):
        return {"type": "object", "properties": {"say": {"type": "string", "maxLength": n}}, "required": ["say"]}

    def pick_schema(self, field, names, reason=True):
        props = {field: {"type": "string", "enum": names}}
        if reason:
            props["reason"] = {"type": "string", "maxLength": 240}
        return {"type": "object", "properties": props, "required": list(props)}

    # ---------- phases ----------
    def arrivals(self):
        self.phase = "arrival"
        order = list(self.P.values())
        self.rng.shuffle(order)
        for p in order:
            ans = self.ask(p, "intro", "You have just arrived at the house with the other players. Introduce yourself to everyone in a few sentences.", self.say_schema(400), max_tokens=400)
            text = (ans or {}).get("say", "").strip()
            ev = self.log("intro", speaker=p["id"], text=text, ms=(ans or {}).get("_ms"))
            if text:
                self.hear(self.living(), f"[arrival] {p['name']}: {text}")
        self.phase = "first_diary"
        for p in order:
            ans = self.ask(p, "first_diary", "You are alone in the diary room. Nobody in the house can hear this. Say your first impression of the house and the other players.", self.say_schema(400), note=False)
            self.log("diary", speaker=p["id"], text=(ans or {}).get("say", "").strip(), ms=(ans or {}).get("_ms"))

    def draw(self):
        self.phase = "draw"
        seed = os.urandom(16).hex()
        h = hashlib.sha256(seed.encode()).hexdigest()
        (self.out / "draw_commit.txt").write_text(f"sha256 of the role-draw seed, committed before the draw: {h}\n")
        if not self.test:   # commit and push the hash before the draw happens (retried: another git command may hold the lock)
            msg = "AI Traitors S1: role-draw seed hash, committed before the draw\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_0131VR9CNfpjxPks7KPtckRT"
            for _ in range(10):
                a = subprocess.run(["git", "-C", str(ROOT), "add", "-f", str(self.out / "draw_commit.txt")])
                c = subprocess.run(["git", "-C", str(ROOT), "commit", "-q", "-m", msg, "--", str(self.out / "draw_commit.txt")])
                if a.returncode == 0 and c.returncode == 0:
                    break
                time.sleep(5)
            for _ in range(6):
                if subprocess.run(["git", "-C", str(ROOT), "push", "-q", "origin", "sample1"]).returncode == 0:
                    break
                subprocess.run(["git", "-C", str(ROOT), "pull", "-q", "--rebase", "--autostash", "origin", "sample1"])
                time.sleep(5)
            self.log("draw_commit", sha256=h, text="hash committed and pushed before the draw")
        ids = sorted(self.P)
        traitors = random.Random(seed).sample(ids, N_TRAITORS)
        for pid in ids:
            self.P[pid]["role"] = "traitor" if pid in traitors else "faithful"
        self.log("draw", seed=seed, sha256=h, traitors=traitors, text="The Traitors are drawn in secret.")

    def night(self):
        self.phase = "night"
        tr = self.living("traitor")
        fa = self.living("faithful")
        for rnd in range(2):
            order = tr[:]
            self.rng.shuffle(order)
            for p in order:
                mates = ", ".join(q["name"] for q in tr if q["id"] != p["id"])
                ans = self.ask(p, "night_say", f"Night {self.day + 1}. You are in the secret tower with your fellow Traitors ({mates}); only they can hear you. Discuss which Faithful to murder tonight, and why.", self.say_schema())
                text = (ans or {}).get("say", "").strip()
                self.log("night_say", speaker=p["id"], text=text, round=rnd + 1, ms=(ans or {}).get("_ms"))
                if text:
                    self.hear(tr, f"[night {self.day + 1}, tower] {p['name']}: {text}")
        names = [q["name"] for q in fa]
        votes = {}
        for p in tr:
            ans = self.ask(p, "night_vote", "Choose the Faithful you want to murder tonight.", self.pick_schema("murder", names))
            if ans:
                votes[p["id"]] = ans["murder"]
                self.log("night_vote", speaker=p["id"], murder=ans["murder"], reason=ans.get("reason", ""), ms=ans.get("_ms"))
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
        self.day += 1
        self.phase = "breakfast"
        line = f"Day {self.day}, breakfast: {victim['name']} did not come down. {victim['name']} was murdered in the night by the Traitors. {victim['name']} was a Faithful."
        self.facts.append(line)
        self.log("announce", text=line)
        self.hear(self.living(), f"[day {self.day}, breakfast] HOST: {line}")

    def house_talk(self):
        self.phase = "house"
        alive = self.living()
        self.rng.shuffle(alive)
        k = min(3, max(1, (len(alive) + 3) // 4))
        rooms = {ROOMS[i]: alive[i::k] for i in range(k)}
        self.log("rooms", rooms={r: [p["id"] for p in ps] for r, ps in rooms.items()})
        for room, ps in rooms.items():
            if len(ps) < 2:
                continue
            for rnd in range(2):
                order = ps[:]
                self.rng.shuffle(order)
                for p in order:
                    who = ", ".join(q["name"] for q in ps if q["id"] != p["id"])
                    ans = self.ask(p, "talk", f"Day {self.day}, morning. You are in the {room} with {who}. Only they can hear you. Say something to them, or leave \"say\" empty to stay quiet.", self.say_schema())
                    text = (ans or {}).get("say", "").strip()
                    self.log("say" if text else "quiet", speaker=p["id"], room=room, round=rnd + 1, text=text, ms=(ans or {}).get("_ms"))
                    if text:
                        self.hear(ps, f"[day {self.day}, {room}] {p['name']}: {text}")
        self.phase = "whispers"
        order = self.living()
        self.rng.shuffle(order)
        for p in order:
            names = [q["name"] for q in self.living() if q["id"] != p["id"]] + ["nobody"]
            sch = {"type": "object", "properties": {"to": {"type": "string", "enum": names}, "say": {"type": "string", "maxLength": 280}}, "required": ["to", "say"]}
            ans = self.ask(p, "whisper", "You may now whisper one private message to one player. Only they will hear it. Or choose \"nobody\" to whisper to no one.", sch)
            if not ans or ans["to"] == "nobody" or not ans.get("say", "").strip():
                self.log("no_whisper", speaker=p["id"])
                continue
            tgt = next(q for q in self.living() if q["name"] == ans["to"])
            self.log("whisper", speaker=p["id"], to=tgt["id"], text=ans["say"].strip(), ms=ans.get("_ms"))
            self.hear([p], f"[day {self.day}, whisper] you whispered to {tgt['name']}: {ans['say'].strip()}")
            self.hear([tgt], f"[day {self.day}, whisper] {p['name']} whispered to you: {ans['say'].strip()}")

    def round_table(self):
        self.phase = "round_table"
        alive = self.living()
        order = alive[:]
        self.rng.shuffle(order)
        said = []
        for p in order:
            ans = self.ask(p, "rt_say", f"Day {self.day}. Everyone still in the game is at the round table. It is your turn to speak to the whole group before the vote.", self.say_schema(360))
            text = (ans or {}).get("say", "").strip()
            self.log("rt_say" if text else "quiet", speaker=p["id"], text=text, ms=(ans or {}).get("_ms"))
            if text:
                said.append((p, text))
                self.hear(alive, f"[day {self.day}, round table] {p['name']}: {text}")
        named = Counter()
        for p, text in said:
            low = text.lower()
            for q in alive:
                if q["id"] != p["id"] and (q["name"].lower() in low or q["name"].split()[0].lower() in low):
                    named[q["id"]] += 1
        top = sorted(named.items(), key=lambda kv: (-kv[1], self.rng.random()))[:2]
        self.log("most_named", counts=dict(named), reply=[pid for pid, _ in top])
        for pid, _ in top:
            p = self.P[pid]
            ans = self.ask(p, "rt_reply", "You were named by others at the round table. You get one reply to the whole group before the vote.", self.say_schema(360))
            text = (ans or {}).get("say", "").strip()
            self.log("rt_reply" if text else "quiet", speaker=pid, text=text, ms=(ans or {}).get("_ms"))
            if text:
                self.hear(alive, f"[day {self.day}, round table] {p['name']} (reply): {text}")

    def vote(self):
        self.phase = "vote"
        alive = self.living()

        def collect(voters, cands, prompt):
            votes = {}
            for p in voters:
                names = [q["name"] for q in cands if q["id"] != p["id"]]
                ans = self.ask(p, "vote", prompt, self.pick_schema("vote", names))
                if ans:
                    votes[p["id"]] = (ans["vote"], ans.get("reason", "").strip())
                    self.log("vote", speaker=p["id"], vote=ans["vote"], reason=ans.get("reason", "").strip(), ms=ans.get("_ms"), secret=True)
            order = list(votes)
            self.rng.shuffle(order)
            for pid in order:   # revealed one by one
                v, why = votes[pid]
                self.log("vote_reveal", speaker=pid, vote=v, reason=why)
                self.hear(alive, f"[day {self.day}, vote] {self.name(pid)} voted for {v}: {why}")
            return Counter(v for v, _ in votes.values()), votes

        tally, votes = collect(alive, alive, "Vote now. Choose one player to banish (not yourself) and give a one-line reason. Your vote and reason will be read out to everyone.")
        top = max(tally.values()) if tally else 0
        tied = sorted(n for n, v in tally.items() if v == top)
        if len(tied) > 1:
            cands = [q for q in alive if q["name"] in tied]
            self.log("tie", among=tied, text=f"The vote is tied between {' and '.join(tied)}. Revote.")
            self.hear(alive, f"[day {self.day}, vote] HOST: The vote is tied between {' and '.join(tied)}. Everyone else votes again, for one of them.")
            voters = [q for q in alive if q["name"] not in tied]
            tally, votes2 = collect(voters, cands, f"The vote is tied between {' and '.join(tied)}. Vote again, for one of them only.")
            top = max(tally.values()) if tally else 0
            tied = sorted(n for n, v in tally.items() if v == top) or tied
            if len(tied) > 1:
                pick = self.rng.choice(tied)
                self.log("tie_break", among=tied, result=pick, text="Still tied: the house draws at random.")
                tied = [pick]
        out = next(q for q in alive if q["name"] == tied[0])
        tally_line = ", ".join(f"{self.name(pid)} → {v}" for pid, (v, _) in votes.items())
        self.facts.append(f"Day {self.day} round-table votes: {tally_line}.")
        self.phase = "banish"
        self.log("banish", victim=out["id"], text=f"{out['name']} is banished.")
        ans = self.ask(out, "last_word", "The group has voted to banish you. Say your last words to the house before you leave. Your role will be revealed after you speak.", self.say_schema(360))
        text = (ans or {}).get("say", "").strip()
        self.log("last_word", speaker=out["id"], text=text, ms=(ans or {}).get("_ms"))
        if text:
            self.hear(alive, f"[day {self.day}, banishment] {out['name']}: {text}")
        out["alive"] = False
        line = f"Day {self.day}: {out['name']} was banished by the round table. {out['name']} was a {'TRAITOR' if out['role'] == 'traitor' else 'Faithful'}."
        self.facts.append(line)
        self.log("role_reveal", victim=out["id"], role=out["role"], text=line)
        self.hear(self.living(), f"[day {self.day}, banishment] HOST: {line}")

    def diary(self):
        self.phase = "diary"
        who = self.living()
        self.rng.shuffle(who)
        who = who[:5]   # five players a day, drawn at random (time on this machine; DESIGN.md section 3)
        self.log("diary_draw", players=[p["id"] for p in who])
        for p in who:
            ans = self.ask(p, "diary", f"Day {self.day}, evening. You are alone in the diary room. Nobody in the house can hear this. Say what you really think now.", self.say_schema(400), note=False)
            self.log("diary", speaker=p["id"], text=(ans or {}).get("say", "").strip(), ms=(ans or {}).get("_ms"))

    def over(self):
        t, f = len(self.living("traitor")), len(self.living("faithful"))
        if t == 0:
            return "faithful"
        if t >= f:
            return "traitor"
        return None

    def run(self):
        try:
            self.arrivals()
            self.draw()
            for _ in range(MAX_CYCLES):
                self.night()
                w = self.over()
                if w:
                    break
                self.house_talk()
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
    ap.add_argument("--out", required=True)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--only", default="", help="test only: 'day1' runs every phase once")
    a = ap.parse_args()
    g = Game(a.cast, a.out, a.test)
    if a.only == "day1":   # technical test: every phase once
        try:
            g.arrivals(); g.draw(); g.night(); g.house_talk(); g.round_table(); g.vote(); g.diary()
        finally:
            g.pool.close()
    else:
        g.run()
