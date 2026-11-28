# Season 1 run: technical incidents (disclosed, as DESIGN.md section 5 requires)

1. **Model servers restarted mid-run (day 1, round table, after log seq 81; Nov 28, about 21:58 UTC).** Each llama.cpp
   server keeps a prompt cache in RAM (default up to 8 GB each). With six servers it grew to about 11 GB and pushed the
   model weights out of memory: turns slowed from about 60 s to about 200 s. The game process was paused, the six
   servers were restarted with the same models, ports and settings plus `--cache-ram 0` (no RAM prompt cache), and the
   game resumed. Nothing in the game state changed: roles, memories, notes and the log live in the game process. The one
   request that was in flight when its server stopped is retried by the engine with a fresh seed (logged as `retry`).
   The run was not discarded or re-run.
