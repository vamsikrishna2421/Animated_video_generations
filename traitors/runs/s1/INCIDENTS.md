# Season 1 run: technical incidents (disclosed, as DESIGN.md section 5 requires)

1. **Model servers restarted mid-run (day 1, round table, after log seq 81; Nov 28, about 21:58 UTC).** Each llama.cpp
   server keeps a prompt cache in RAM (default up to 8 GB each). With six servers it grew to about 11 GB and pushed the
   model weights out of memory: turns slowed from about 60 s to about 200 s. The game process was paused, the six
   servers were restarted with the same models, ports and settings plus `--cache-ram 0` (no RAM prompt cache), and the
   game resumed. Nothing in the game state changed: roles, memories, notes and the log live in the game process. The one
   request that was in flight when its server stopped is retried by the engine with a fresh seed (logged as `retry`).
   The run was not discarded or re-run.

2. **Prompts outgrew the context; the prompt window was shortened live (night 2, then patched at log seq 133; Nov 28,
   about 23:05 UTC).** Each prompt carried everything a player had heard on the current and the previous day. By
   night 2 Zoya's prompt was about 6,100 tokens, the full 6,144-token context of her model's slot, so her answers were
   cut off. Her second tower line (seq 124) and her murder vote (seq 129) were recorded as passes after a retry each.
   **Night 2's murder (Farah Siddiqui) was therefore decided by Raghav's vote alone**; with Zoya's vote it might have
   differed. That is what happened, and it stands. The fix was applied to the running game process with a debugger
   (no restart, so roles, notes, memories and the random sequence are unchanged): from seq 133 on, a prompt keeps the
   previous day's round table, votes, banishment and host lines plus the current day in full, capped at the most
   recent 5,000 characters, and the last 8 private notes (was 10). The same change is in `traitors/engine/game.py`. It
   applies to every player alike and targets no outcome. The run was not discarded or re-run.
