# Muse on one Radeon RX 9070 XT with 16 GB

One 16 GB card holds the GSQ-RCO IQ3_XXS file, the F16 v4 adapter, DFlash-2 with 4 draft tokens and a window of 196,608 tokens in about 13.6 GiB. Two agents share that window, or one uses all of it. Text only, no vision projector. I measured it on Linux with the ready-made Vulkan build of [llama.cpp b13654](https://github.com/ggml-org/llama.cpp/releases/tag/b13654). Allow 15 GB of disk. With `hf` installed, run in an empty folder

```sh
hf download ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF Muse-Glimmer-1.5-30B-GSQ-RCO-IQ3_XXS.gguf dflash-Muse-Glimmer-1.5-30B-Q4_K.gguf --revision 910b6e20c9764098ef08b708df2e2be98a3c8394 --local-dir models
hf download jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-LoRA Muse-Glimmer-1.5-30B-Pi-Agent-v4-LoRA-F16.gguf --revision 9cf3863469e232377fd18d293cf1e4f2b4362446 --local-dir models
sha256sum -c - <<'EOF'
744d7b43e7b256047920671588dc3e6ad6fb23b99f5cc68e512cfc856c620762  models/Muse-Glimmer-1.5-30B-GSQ-RCO-IQ3_XXS.gguf
0293c28e24edb27727b0609e0bcf26a19dc1b9b3d19bdf5f34274e08a0be1745  models/dflash-Muse-Glimmer-1.5-30B-Q4_K.gguf
1109b508980368a7e99dc151e8eac598859fce09084820568f0ecde184e249ca  models/Muse-Glimmer-1.5-30B-Pi-Agent-v4-LoRA-F16.gguf
EOF
llama-server -m models/Muse-Glimmer-1.5-30B-GSQ-RCO-IQ3_XXS.gguf --lora models/Muse-Glimmer-1.5-30B-Pi-Agent-v4-LoRA-F16.gguf \
  --spec-type draft-dflash2 -md models/dflash-Muse-Glimmer-1.5-30B-Q4_K.gguf --spec-draft-n-max 4 -ngld 999 \
  --alias muse-glimmer-1.5-30b --jinja --reasoning-effort high -ngl 999 -fit off -fa on -ctk q8_0 -ctv q8_0 \
  -c 196608 -np 2 --kv-unified --no-cache-idle-slots -b 2048 -ub 512 --cache-ram 2048 --ctx-checkpoints 8 \
  --temp 1.0 --top-p 0.95 --top-k 64 --host 127.0.0.1 --port 8081
```

Check `curl http://127.0.0.1:8081/v1/models`, then point Pi or OMP at `http://127.0.0.1:8081/v1` with model ID `muse-glimmer-1.5-30b`. From another computer open `ssh -N -L 18081:127.0.0.1:8081 user@your-linux-box` and use port 18081.

Measured on 23 December 2026, one run each

| | One agent | Two agents, each |
|---|---|---|
| Context in use | 9K / 28K / 48K | 10K / 30K / 58K |
| Writes | 67 / 65 / 60 tok/s | 36 / 30 / 28 tok/s |
| Reads | 1,010 to 1,070 tok/s | 650 to 690 tok/s |

[Every setting I tried](../../results/muse-agents-2026-12-23/README.md#radeon-rx-9070-xt) is in the results. On 17 of my own agentic tasks at high effort, two agents at once solved 12 with no wrong result and ran out of time on 5. Those 5 passed when one agent ran them again alone, so give long jobs the card to themselves. That run used an earlier window layout. The 488-item study was not repeated on this file.

- **Keep the card awake.** Linux put this Radeon to sleep after five idle seconds and moved the whole model into normal memory. [card-awake.sh](card-awake.sh) needs no root. Start it beside the server. It reads the power sensor every two seconds, and the card stayed awake for a whole afternoon at about 10 W idle. A udev rule that sets `power/control` to `on` should do the same. I have not tested that one.
- **Keep the draft at 4.** 15 tokens wrote about 25% slower on this card. 3 and 5 are close.
- **Leave room on the card.** When another program filled it, 1.2 GB of the model moved out and writing dropped by a third.
- **Keep both sessions together below 196,608 tokens.** Above that, each change between them reads the whole session again, which took 98 to 124 seconds.
