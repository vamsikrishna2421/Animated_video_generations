# AI Traitors, Season 1: simulation design note

The season is a recording of one real run of a simulation. Nothing in the pipeline writes, edits or approves a
contestant's words, a vote or a murder. We supply the rules, the house and the 12 character cards (`cast.json`); the
environment draws the roles in secret; each contestant (one local AI model each) decides everything else itself.
Episodes are cut from the raw log afterwards.

## 1. Cast and models (honest flags first)
- **Only free, local, open-weight models.** No API keys for GPT, Gemini, Grok or Claude exist in this environment, so the
  cast is 12 characters played by six open model families, two characters each, running on this machine (llama.cpp,
  4-bit, 4 CPU cores, 16 GB RAM): Qwen 2.5 7B (Alibaba), Llama 3.1 8B (Meta), Mistral 7B (Mistral AI), Gemma 3 4B
  (Google), Phi-4 mini 3.8B (Microsoft), Granite 3.3 2B (IBM). Sizes run from 2B to 8B on purpose: whether the big models
  out-play the small ones is part of the show, and it is shown to the audience.
- Claude is not a contestant: it builds and runs the environment, so it cannot also play.
- These are small models. Expect slips: a contestant may forget something, contradict itself or say something odd. That
  is what happened and it stays in (Bujji's rule 1); the log keeps every slip.

| # | Name | Age | | Archetype | Model | Cunning | Trust | Aggression | Observation | Persuasion | Emotion | Lying |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Meera Iyer | 34 | W | the paranoid detective | Qwen 2.5 7B | 6 | 2 | 5 | 9 | 6 | 3 | 4 |
| 2 | Arjun Rao | 27 | M | the smooth talker | Llama 3.1 8B | 8 | 4 | 3 | 6 | 9 | 4 | 9 |
| 3 | Lakshmi Devi | 58 | W | the over-trusting empath | Gemma 3 4B | 2 | 9 | 1 | 4 | 5 | 9 | 2 |
| 4 | Vikram Singh | 41 | M | the loud accuser | Mistral 7B | 4 | 3 | 9 | 5 | 6 | 7 | 3 |
| 5 | Ananya Sharma | 22 | W | the quiet observer | Phi-4 mini | 5 | 5 | 1 | 8 | 3 | 4 | 3 |
| 6 | Kabir Sethi | 30 | M | the joker | Granite 3.3 2B | 4 | 7 | 2 | 3 | 7 | 6 | 6 |
| 7 | Farah Siddiqui | 45 | W | the strategist | Llama 3.1 8B | 9 | 3 | 4 | 7 | 7 | 2 | 6 |
| 8 | Raghav Menon | 63 | M | the grumpy veteran | Qwen 2.5 7B | 5 | 2 | 6 | 6 | 4 | 5 | 2 |
| 9 | Tanvi Desai | 29 | W | the people-pleaser | Mistral 7B | 3 | 7 | 2 | 4 | 5 | 8 | 5 |
| 10 | Daniel D'Souza | 37 | M | the rule lawyer | Gemma 3 4B | 6 | 4 | 5 | 7 | 6 | 3 | 3 |
| 11 | Zoya Mirza | 25 | W | the influencer | Granite 3.3 2B | 6 | 5 | 4 | 3 | 8 | 7 | 7 |
| 12 | Bhaskar Naidu | 50 | M | the steady farmer | Phi-4 mini | 3 | 6 | 2 | 5 | 3 | 4 | 1 |

Six women, six men, ages 22 to 63; each model family plays one woman and one man; no two trait profiles are alike, and the
profiles are spread so the cast collides (a 2-trust detective, a 9-trust empath, a 9-aggression accuser, a 9-lying
salesman, a 9-cunning strategist, a 1-lying farmer). The names, jobs and towns are made up.

## 2. Secret roles and anonymity (enforced by the environment, not by asking nicely)
- **Roles:** after the arrivals (end of Episode 1) the engine draws 3 Traitors from the 12 with a random draw. The seed is
  drawn from the operating system at that moment and written to the log; its SHA-256 hash is committed to the repo
  before the draw (so the draw can be checked afterwards and could not have been chosen to suit a story). Nobody picks.
- **What each contestant is told:** its own card, its own role, the rules, and only the events its character witnessed.
  A Faithful's prompt never contains anyone's role. A Traitor's prompt contains the names of the other two Traitors (as
  in the show). No prompt ever contains any model name, its own included: contestants know each other only by name and
  avatar description.
- **Rooms and hearing:** day talk happens in rooms (kitchen, garden, lounge). A contestant hears only the room it is in;
  whispers reach only their target; the tower at night is heard only by the Traitors; diary-room entries are heard by
  nobody inside the game. The engine builds each prompt from that contestant's own event list, so information cannot
  leak by accident.
- **Audience overlay:** viewers are told the Traitors from the draw onward (Bujji's decision): a small dark cloak icon
  and a red edge on a Traitor's name card, the same in every episode. It exists only in the video layer.

## 3. One day/night cycle (the turn order)
1. **Breakfast.** The host announces who was murdered in the night (an event, not a contestant's line). Everyone hears it.
2. **House talk.** The engine shuffles the living players into rooms of 3-4 (random each day). In each room, two rounds;
   each round every player in the room, in a random order, says one thing (or passes).
3. **Whispers.** Each player may send one private whisper to one other living player, or none. The target hears it.
4. **Round table.** Every player speaks once (random order), then the two most-named players get one reply each.
5. **Vote.** Each player votes in secret for one other player with a one-line reason; votes are revealed one by one in a
   random order. Most votes is banished; a tie goes to a revote between the tied players; a second tie is broken by the
   engine's random draw (logged).
6. **Banishment.** The banished player says a last word; then the host reveals their role to everyone.
7. **Diary room.** Five players, drawn at random each day, give a short private diary entry (to camera; nobody in the
   game hears it). (Five, not everyone: each model turn takes about a minute on this machine.)
8. **Night.** The Traitors meet in the tower: two rounds of talk, then each names a Faithful to murder. Most votes is
   murdered; a tie is broken by random draw (logged). There is no recruiting in Season 1 (kept simple; said on screen).
9. **End check.** Faithfuls win when no Traitor is left. Traitors win when they are as many as the Faithfuls.

After every phase each player privately updates its own notebook (below). Phases 2-8 are one episode.

## 4. Private memory (each contestant's own notebook)
- Every contestant keeps a notebook: suspicion scores (0-10) with a reason for each other player, alliances and promises
  made or broken, and a few lines of notes. Only that contestant reads or writes it; the engine stores it and puts it
  back into that contestant's next prompt.
- The prompt for any turn is built from: the rules, its card, its role, its notebook, the recent events it witnessed
  (its room's talk, whispers to it, round tables, announcements; older days are kept as its own notebook notes), and the
  question for this turn ("It is your turn at the round table").
- Answers come back as structured JSON (what it says, whom it whispers to, whom it votes for, its reason), held to a
  strict grammar on the model server: fixed fields, a name from the list of living players for votes and whispers, and
  inside spoken text no curly double quotes, braces or invisible spaces (in the engine test Gemma closed a line with a
  curly quote and then padded it with invisible spaces until it ran out of room). The grammar limits the format, never
  the content. Nothing is rewritten; if an answer is
  unusable (empty, wrong name) the engine asks the same contestant once more with the same prompt, then records a pass.
  Every retry and pass is logged.

## 5. No pre-written lines anywhere
- The code contains rules, the house, the cards and phase prompts ("It is your turn to speak at the round table"). It
  contains no dialogue, no example lines, no suggested accusations and no target for any vote or murder.
- The host's lines are fixed event announcements ("Last night, the Traitors murdered ...", "... was a Faithful"), filled
  from the log. The host is not a contestant and never comments on play.
- Diary-room entries are generated the same way as everything else, by the contestant.
- The run happens once. It is not re-run or steered. A run is discarded only for a technical failure (a crash, a model
  that won't load), and any discard is written into this file and the log with the reason. Technical testing uses a
  separate test cast with different names, so the real cast's first and only game is the season.

## 6. The raw log (`traitors/runs/s1/log.jsonl`)
One JSON object per event, in order: `{"seq", "cycle", "phase", "room", "type", "speaker", "to", "text", "vote", "reason",
"model", "retries", "ms"}`. Types: `arrive`, `say`, `pass`, `whisper`, `rt_say`, `rt_reply`, `vote`, `vote_reveal`,
`banish`, `last_word`, `role_reveal`, `diary`, `night_say`, `night_vote`, `murder`, `announce`, `draw` (with the seed and its
hash), `tie_break`, `notebook` (each update, private), `retry`, `error`. Alongside it: each contestant's prompts as sent
(`prompts/`), so anyone can check what each model knew at each moment. The log, the prompts and the code are committed.

## 7. Voices (free and local only)
- **English: 12 distinct Kokoro voices, one locked per contestant** (Kokoro is open and runs on this machine; it voiced
  Creative 39): four Indian-accented Kokoro voices for four characters, eight American or British voices for the rest,
  with a set speed per character. No voice is shared. The 12-voice sample reel is checked before the season renders.
- **Telugu: 12 distinct free Telugu voices are NOT achievable today.** Indic Parler (free, local) has three recommended
  Telugu speakers; making 12 from them with pitch and pace changes gives look-alike voices, which the rule forbids. Plan
  for the Telugu page, unless Bujji or Vamsi says otherwise: the contestants keep their own locked voices (their own
  words, as recorded), with Telugu subtitles (a translation of the log, marked as such), and the host's announcements
  in Telugu (one Parler voice). The English page has English subtitles.
- Fish Audio and every other paid service: not used.

## 8. Video from the log
- An episode builder reads the log and writes a timeline: who speaks, in which room, for how long, with which subtitle.
  The pictures follow: the locked avatar of each contestant (`cast.json` avatar), walking between the kitchen, garden,
  lounge, round-table room, diary room and the tower at night, in the house's crayon style; name lower-thirds and vote
  board in each contestant's signature colour.
- Editing means choosing which logged events go into an episode and in what length; it never changes words, order of
  cause and effect, or who said what. "Length" means whole sentences: a line may be shown as a run of whole sentences,
  from its start or from a later sentence, marked "…" where it was cut (e.g. one sentence from each introduction in
  Episode 1). Answers that hit the length cap stop mid-word in the log; on screen they end at their last full sentence,
  marked "…". Every vote, banishment, role reveal and murder is always shown, with the count after each round and the
  Traitors' own night vote. Subtitles are the log text verbatim. The full log is public in the repo, so any cut can be
  checked against it.
- Editor's notes (render review, Nov 29): a yellow on-screen note, ours and labelled as ours, where a line gets a fact of
  the game wrong (e.g. talking about a player who was murdered the night before). It never changes the AI's words.
- The voices read a few names respelled so they are pronounced right ("Naidu" as "Nye-doo"); the subtitles keep the
  log's spelling.
- Episode 1: arrivals and introductions (name, age, model, traits, a first diary line by each contestant), then the
  secret draw (the audience sees the three Traitors; the house does not). Episode 2 on: one day/night cycle each.
  Expected season length: 5 to 7 episodes, about 2-3 minutes each (Instagram allows up to 3 minutes).

## 9. Time on this machine
About 300-400 model turns for the season. A 7-8B model takes about 30-60 s per turn on these 4 cores, a 2-4B model 10-20
s; the six model servers are loaded and unloaded to stay inside 16 GB. Estimate: 4-6 hours for the full run, then the
episodes. The daily reels are paused until the season is complete (Vamsi, Nov 28).

## 10. Run 2 (Nov 30): the season re-run from the draw
- **Why:** after the first edit Vamsi judged the episodes flat. The show should be about deception: how one character
  tries to manipulate another, how players defend themselves, what each notices. Run 1 gave every player one line per
  phase and no back-and-forth, and its private notes were never logged, so there was almost nothing of that to cut.
- **What is kept:** the cast, the models, the voices, the arrivals (EP1) and run 1's published role draw (Vikram, Raghav,
  Zoya). Run 2 starts from there (`traitors/engine/game2.py --from traitors/runs/s1`), so EP1 stays valid.
- **What is new each day:**
  - **Night:** the Traitors plan in the tower, then each votes on whom to murder and whom to frame.
  - **Breakfast:** the living Traitors and two Faithfuls react to the murder out loud.
  - **Secret plan:** every player picks a suspect and someone to talk to, and writes a plan. It is private and logged.
  - **One-to-one talks:** up to four, paired by the players' own picks, two exchanges each way.
  - **Round table:** each player may accuse someone; the two most-accused defend themselves; the first accuser answers.
  - **Then** the vote, last words and the role reveal, as before, and evening diaries for the Traitors and two Faithfuls.
  - **Every private note is logged now.**
- **Rules for both runs:** the run goes once, unsteered. The environment holds only rules, phase prompts and fixed host
  lines. The rules now also say how each side wins (blend in and steer suspicion; catch lies and defend with facts). Both
  sides get the same guidance.
- **Disclosure:** run 1's EP2-EP6 are withdrawn. The new episodes say that the format changed after EP1 and the game was
  re-run from the same draw. Both runs' logs are public: `traitors/runs/s1/` and `traitors/runs/s1r2/`.
- **The edit** (`build2.py`, `edit_s1r2.json`):
  - Episodes are cut by story, not one day each.
  - Plans and notes sit next to the public lines, voiced as the character's inner voice.
  - The meme layer (MEME_STYLE.md) sits on top.
  - Each character's name is on the shirt, and the Traitors wear a black cap (an audience-only mark, like the old hood).
