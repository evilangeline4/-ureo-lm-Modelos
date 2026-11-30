# Confere se o GGUF tokeniza igual ao tokenizer.json original.
# Uso: python3 conferir-tokenizador.py tokenizer.json modelo.gguf caminho/llama-tokenize arquivo1 [arquivo2 ...]
# Junta as linhas não vazias dos arquivos em blocos de 5 e compara os ids token a token.
import sys, json, subprocess
from tokenizers import Tokenizer
tk = Tokenizer.from_file(sys.argv[1]); gguf, tb = sys.argv[2], sys.argv[3]
linhas = [l.rstrip("\n") for f in sys.argv[4:] for l in open(f, encoding="utf-8") if l.strip()]
blocos = ["\n".join(linhas[i:i + 5]) for i in range(0, len(linhas), 5)]
blocos += ["Aula 03 - Introdução à Programação.mp4", "  dois  espaços\n\nnova linha\tTab", "ção ÇÃO ñ 😀 中文 ü",
           "<|im_start|>user\nOlá<|im_end|>\n<|im_start|>assistant\n", "Módulo 1 | Aula 12 – Funções (parte 2) [HD].mkv"]
dif = 0
for t in blocos:
    hf = tk.encode(t, add_special_tokens=False).ids
    out = subprocess.run([tb, "-m", gguf, "-p", t, "--ids", "--no-bos", "--log-disable", "--no-escape"], capture_output=True, text=True).stdout
    if hf != json.loads(out.strip().splitlines()[-1]): dif += 1; print("DIFERENTE:", repr(t[:60]))
print(f"blocos {len(blocos)}, diferentes {dif}")
sys.exit(1 if dif else 0)
