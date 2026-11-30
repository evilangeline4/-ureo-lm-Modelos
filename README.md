# Áureo-LM: modelos

Arquivos GGUF do modelo base usado pelo Áureo-LM, para baixar no celular.

- Modelo original: [Polygl0t/Tucano2-qwen-0.5B-Instruct](https://huggingface.co/Polygl0t/Tucano2-qwen-0.5B-Instruct), revisão `59ea15044b1f6f94f2fce5776ecd63b155f2c4c2`, licença Apache 2.0 (cópia em `LICENSE`). Créditos ao grupo Polygl0t.
- Conversão: llama.cpp no commit `115deee8ecfbbacb1ab8a6137b62aac1f2f0724d`, com `scripts/converter-tucano.py`. O conversor oficial não reconhece este tokenizador (BPE estilo SentencePiece, Metaspace sem prefixo, byte fallback); o script grava o vocabulário no tipo "llama" com pontuação pela ordem das regras de junção e sem espaço inicial.
- Conferência: `scripts/conferir-tokenizador.py` compara a tokenização do GGUF com o `tokenizer.json` original, token a token.
- A Action `publicar.yml` refaz tudo do zero, confere os hashes e publica os arquivos no Release `tucano2-qwen-0.5b-instruct-v1`.

| Arquivo | SHA-256 |
|---|---|
| tucano2-qwen-0.5b-instruct-Q8_0.gguf | 8df117de6966eb21a35268c32a3b2fed3a1ba4cf46baf671596758db1f3ec90c |
| tucano2-qwen-0.5b-instruct-Q4_0.gguf | 526761619f378371a38cf21820809514e74a0258386c2c2b562434a013bf8996 |

Este repositório não contém dados de nenhum acervo; só o modelo público convertido.
