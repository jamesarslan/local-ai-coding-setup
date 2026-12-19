# Muse on Apple M3 Max with 48 GB
![M3 Max median decode](../../results/rtx5090-2026-study/metal.png)

Use [the standalone Q4_K_M](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-GGUF) with a Metal build of llama.cpp that supports Muse and `draft-dflash`, plus the Hugging Face CLI. Allow 24 GB of storage. The [launcher](mac.sh) fetches three pinned files, checks SHA-256 and binds only to this Mac. The adapter is already merged. From the repository root run one command at a time.

```sh
bash recipe/muse-glimmer-1.5/mac.sh 1
# Stop with Ctrl+C before changing to two slots
bash recipe/muse-glimmer-1.5/mac.sh 2
```

In a second terminal, check `curl http://127.0.0.1:8081/v1/models`. In OMP add the OpenAI-compatible provider at `http://127.0.0.1:8081/v1` with ID `muse-glimmer` and save the preset as `muse-local`. Then run `omp --preset muse-local`. For Pi, create a fresh profile instead of replacing existing settings.

```sh
export PI_CODING_AGENT_DIR="$(mktemp -d)"
cat > "$PI_CODING_AGENT_DIR/models.json" <<'JSON'
{"providers":{"llama-muse":{"api":"openai-completions","apiKey":"offline","baseUrl":"http://127.0.0.1:8081/v1","compat":{"supportsReasoningEffort":true},"models":[{"id":"muse-glimmer","name":"Muse Metal","reasoning":true,"input":["text","image"],"contextWindow":131072,"maxTokens":16384}]}}}
JSON
pi --provider llama-muse --model muse-glimmer --thinking high
```

Use 65536 for `contextWindow` with two slots. For a remote client, keep the Mac on loopback and open `ssh -N -L 18081:127.0.0.1:8081 user@your-mac` from the client with an existing SSH account. Point the client at `http://127.0.0.1:18081/v1`. Tool execution stays on the client.

The one-slot run started in 4.1 s at 23.13 GiB RSS. Median decode was 34.74, 27.17 and 20.42 tok/s at low, high and xhigh. The two-slot run delivered 15.16 and 18.37 aggregate tok/s at low and high. [Each of five runs repeated four checks](../../results/rtx5090-2026-study/audit/speed.json). The larger RTX accuracy study used a different quantization.
