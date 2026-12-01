# Áureo-LM: modelos

Arquivos GGUF do modelo base usado pelo Áureo-LM, para baixar no celular.

- Modelo original: [Polygl0t/Tucano2-qwen-0.5B-Instruct](https://huggingface.co/Polygl0t/Tucano2-qwen-0.5B-Instruct), revisão `59ea15044b1f6f94f2fce5776ecd63b155f2c4c2`, licença Apache 2.0 (cópia em `LICENSE`). Créditos ao grupo Polygl0t.
- Conversão: llama.cpp no commit `115deee8ecfbbacb1ab8a6137b62aac1f2f0724d`, com `scripts/converter-tucano.py`. O conversor oficial não reconhece este tokenizador (BPE estilo SentencePiece, Metaspace sem prefixo, byte fallback); o script grava o vocabulário no tipo "llama" com pontuação pela ordem das regras de junção e sem espaço inicial.
- Conferência: `scripts/conferir-tokenizador.py` compara a tokenização do GGUF com o `tokenizer.json` original, token a token.
- A Action `publicar.yml` refaz tudo do zero, confere os hashes e publica os arquivos no Release `tucano2-qwen-0.5b-instruct-v1`.

| Arquivo | SHA-256 |
|---|---|
| tucano2-qwen-0.5b-instruct-Q8_0.gguf | 840746f28afa91e6e046b57c5725f9a3816639ee1ae1417d86f5424911a27db8 |
| tucano2-qwen-0.5b-instruct-Q4_0.gguf | ver `SHA256SUMS` no Release (o Q4_0 muda conforme a compilação do llama.cpp; F16 e Q8_0 são reprodutíveis) |

Conversão com `--model-name Tucano2-qwen-0.5B-Instruct` (sem isso o nome gravado vem do nome da pasta e o hash muda).

A pasta `trabalhador/` tem o código que roda o modelo no celular (ver `trabalhador/LEIA.md`).

Este repositório não contém dados de nenhum acervo; só o modelo público convertido e código.
