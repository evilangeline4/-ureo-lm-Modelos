# Converte Tucano2-qwen (Qwen3 + tokenizer.json BPE estilo SentencePiece: Metaspace, prepend "never", byte fallback).
# llama.cpp (tipo "llama"/SPM) junta pares pela maior pontuação; aqui a pontuação de cada token = -(posição da
# primeira regra de junção que o cria), reproduzindo a ordem do BPE original. Sem espaço inicial automático.
import os, sys, json, re
sys.path.insert(0, os.environ.get("LLAMA_CPP", "llama.cpp"))
import convert_hf_to_gguf as c
import gguf
from conversion.qwen import Qwen3Model

def set_vocab(self):
    tj = json.load(open(self.dir_model / "tokenizer.json", encoding="utf-8"))
    vocab = tj["model"]["vocab"]
    rank = {}
    for i, m in enumerate(tj["model"]["merges"]):
        a, b = m if isinstance(m, list) else m.split(" ", 1)
        rank.setdefault(a + b, i)
    added = {t["id"]: t for t in tj["added_tokens"]}
    n = self.hparams["vocab_size"]
    rev = {i: t for t, i in vocab.items()}
    for i, t in added.items(): rev[i] = t["content"]
    tokens, scores, types = [], [], []
    for i in range(n):
        t = rev.get(i)
        if t is None:
            tokens.append(f"[PAD{i}]".encode()); scores.append(-1e9); types.append(gguf.TokenType.UNUSED); continue
        tokens.append(t.encode("utf-8"))
        if i in added:
            scores.append(0.0)
            types.append(gguf.TokenType.CONTROL if added[i].get("special") else gguf.TokenType.USER_DEFINED)
        elif re.fullmatch(r"<0x[0-9A-Fa-f]{2}>", t):
            scores.append(0.0); types.append(gguf.TokenType.BYTE)
        else:
            scores.append(-float(rank[t]) if t in rank else 0.0); types.append(gguf.TokenType.NORMAL)
    w = self.gguf_writer
    w.add_tokenizer_model("llama"); w.add_tokenizer_pre("default")
    w.add_token_list(tokens); w.add_token_scores(scores); w.add_token_types(types)
    w.add_add_space_prefix(False)
    gguf.SpecialVocab(self.dir_model, n_vocab=len(tokens)).add_to_gguf(w)
Qwen3Model.set_vocab = set_vocab
c.main()
