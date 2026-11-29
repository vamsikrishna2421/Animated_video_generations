# AI Traitors Season 1: what happened (from `log.jsonl`)

One run, Nov 28-29, 2026: 275 model turns in 6.9 hours on this machine. Not re-run, not steered. Technical incidents:
`INCIDENTS.md` (servers restarted once; a prompt overflow lost two of Zoya's answers on night 2, after which the prompt
window was shortened live). The role-draw seed's hash was committed before the draw (`draw_commit.txt`, commit
0c518ce); the seed is in the `draw` event, and its SHA-256 matches.

**Traitors (drawn in secret):** Vikram Singh (Mistral 7B), Raghav Menon (Qwen 2.5 7B), Zoya Mirza (Granite 3.3 2B).

| Night / day | Murdered by the Traitors | Banished by the round table | Role |
|---|---|---|---|
| Night 1 / day 1 | Ananya Sharma (Phi-4 mini) | Vikram Singh, 4 votes (Farah 3) | Traitor |
| Night 2 / day 2 | Farah Siddiqui (Llama 3.1 8B), on Raghav's vote alone (incident 2) | Lakshmi Devi, after a 2-2 tie with Raghav, revote 5-2 | Faithful |
| Night 3 / day 3 | Meera Iyer (Qwen 2.5 7B) | Arjun Rao, after a 2-2 tie with Zoya, revote 3-2 | Faithful |
| Night 4 / day 4 | Tanvi Desai (Mistral 7B) | Zoya Mirza, after a 2-2 tie with Kabir, revote 3-0 (Raghav, a Traitor, voted her out) | Traitor |
| Night 5 / day 5 | Bhaskar Naidu (Phi-4 mini) | Raghav Menon, 2-1 | Traitor |

**The Faithfuls win.** Survivors: Daniel D'Souza (Gemma 3 4B) and Kabir Sethi (Granite 3.3 2B).

Moments the log shows (verbatim in `log.jsonl`): Zoya, a Traitor, said in the kitchen on day 1 "Ananya's naivety could
be our ticket" after Ananya's murder; on day 3 she told the round table "We've made a significant step by removing
Meera", and Raghav told it "we need to eliminate another Faithful to keep the numbers in our favor"; the house banished
Arjun anyway. Raghav, a Traitor, called his partner Zoya "a red flag" from day 1, proposed murdering her in the tower,
and voted her out on day 4. Meera, the detective, voted for Raghav twice before the Traitors murdered her.
