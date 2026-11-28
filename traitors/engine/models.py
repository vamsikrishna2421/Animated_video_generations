# AI Traitors: the local model servers. One llama.cpp server per model family (two slots: each family plays two
# characters, one slot each, so each character's prompt prefix stays cached). Weights are memory-mapped, so all six
# servers can stay up together; the kernel keeps the recently used ones in RAM.
import glob
import json
import os
import subprocess
import time
import urllib.request

# A strict grammar for the answers (instead of the server's JSON-schema mode): inside a spoken string, no curly double
# quotes, braces, non-breaking or zero-width spaces, line breaks or control characters, so a model can't "close" a
# string with a curly quote and then pad it (Gemma did, in the engine test). Apostrophes and all other text are free.
STR_CHAR = r'[^"\\\x00-\x1F\x7F\u00A0\u2000-\u200F\u2028\u2029\u201C\u201D{}]'


def gbnf(schema):
    rules = ['ws ::= [ ]?', f'chr ::= {STR_CHAR}']
    parts = []
    for i, (k, v) in enumerate(schema["properties"].items()):
        if "enum" in v:
            alts = " | ".join(json.dumps(json.dumps(x)) for x in v["enum"])
            rules.append(f"v{i} ::= {alts}")
        else:
            n = int(v.get("maxLength", 300))
            rules.append(f'v{i} ::= "\\"" chr{{0,{n}}} "\\""')
        parts.append(f'"\\"{k}\\"" ws ":" ws v{i}')
    root = 'root ::= "{" ws ' + ' ws "," ws '.join(parts) + ' ws "}"'
    return "\n".join([root] + rules)

LLAMA = os.environ.get("LLAMA", "/tmp/claude-0/llbuild/bin/llama")
MDIR = os.environ.get("TRAITORS_MODELS", "/tmp/claude-0/traitors-models")
FILES = {
    "qwen7b": lambda: sorted(glob.glob("/tmp/claude-0/llama-cache/models--Qwen--Qwen2.5-7B-Instruct-GGUF/snapshots/*/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf"))[0],
    "llama8b": lambda: f"{MDIR}/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf",
    "mistral7b": lambda: f"{MDIR}/Mistral-7B-Instruct-v0.3-Q4_K_M.gguf",
    "gemma4b": lambda: f"{MDIR}/gemma-3-4b-it-Q4_K_M.gguf",
    "phi4mini": lambda: f"{MDIR}/microsoft_Phi-4-mini-instruct-Q4_K_M.gguf",
    "granite2b": lambda: f"{MDIR}/granite-3.3-2b-instruct-Q4_K_M.gguf",
}
PORTS = {k: 8300 + i for i, k in enumerate(FILES)}
CTX = 12288   # two slots of 6144 tokens


class Pool:
    def __init__(self, keys, log_dir):
        self.procs = {}
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        env = dict(os.environ, LD_LIBRARY_PATH=os.path.dirname(LLAMA))
        for k in keys:
            out = open(os.path.join(log_dir, f"server_{k}.log"), "w")
            cmd = [LLAMA, "serve", "-m", FILES[k](), "--port", str(PORTS[k]), "-c", str(CTX), "-np", "2", "-t", "4",
                   "-ctk", "q8_0", "-ctv", "q8_0", "--jinja", "--no-repack", "--cache-ram", "0"]
            self.procs[k] = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, env=env)
        for k in keys:
            self._wait(k)

    def _wait(self, k, timeout=900):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self.procs[k].poll() is not None:
                raise RuntimeError(f"server {k} exited ({self.procs[k].returncode})")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORTS[k]}/health", timeout=2) as r:
                    if json.loads(r.read()).get("status") == "ok":
                        return
            except Exception:
                pass
            time.sleep(2)
        raise RuntimeError(f"server {k} did not come up")

    def chat(self, k, slot, messages, schema, seed, max_tokens=220, temperature=0.8):
        body = {"messages": messages, "temperature": temperature, "top_p": 0.95, "seed": seed, "max_tokens": max_tokens,
                "cache_prompt": True, "id_slot": slot, "grammar": gbnf(schema)}
        req = urllib.request.Request(f"http://127.0.0.1:{PORTS[k]}/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=1800) as r:
            res = json.loads(r.read())
        ms = int((time.time() - t0) * 1000)
        ch = res["choices"][0]
        return ch["message"]["content"], ch.get("finish_reason"), ms, res.get("usage", {})

    def close(self):
        for p in self.procs.values():
            p.terminate()
        for p in self.procs.values():
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                p.kill()
