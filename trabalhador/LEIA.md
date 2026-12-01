# Trabalhador Áureo (Termux)

Roda o modelo de classificação **offline** no celular e devolve só a sugestão para o site, que a guarda à parte
para comparar com o catálogo. Este diretório tem apenas código: nenhum dado de acervo, nenhuma senha e nenhum
modelo treinado (o modelo treinado é privado e baixado com `aureo modelo vN`, que pede uma chave de leitura).

- `instalar.sh`: instala o Python (se faltar), o script e o comando `aureo`, e a partida automática do Termux:Boot.
- `aureo`: o comando do dia a dia (`aureo ajuda`).
- `aureo_trabalhador.py`: pede um lote, roda o `llama-completion` item por item (prompt e esquema JSON iguais aos do
  treino, contexto 1024, temperatura 0) e devolve as sugestões. Saída inválida vira `ambiguous`.

A senha do trabalhador é gerada no próprio celular (`aureo configurar`), fica em `~/.aureo-trabalhador` com
permissão 600 e vai para a Vercel como `MODEL_WORKER_SECRET`. Ela não dá acesso ao banco, ao Telegram nem ao painel.
