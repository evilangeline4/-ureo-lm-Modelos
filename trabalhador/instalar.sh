#!/data/data/com.termux/files/usr/bin/bash
# Instala o trabalhador Áureo no Termux (uma vez). Depois: "aureo atualizar" para versões novas.
set -e
BASE="https://raw.githubusercontent.com/evilangeline4/-ureo-lm-modelos/main/trabalhador"
command -v python > /dev/null || pkg install -y python
mkdir -p "$HOME/aureo" "$HOME/.termux/boot"
curl -fsSL "$BASE/aureo_trabalhador.py" -o "$HOME/aureo/aureo_trabalhador.py"
curl -fsSL "$BASE/aureo" -o "$HOME/aureo/aureo.novo"
python -m py_compile "$HOME/aureo/aureo_trabalhador.py"
bash -n "$HOME/aureo/aureo.novo"
install -m 755 "$HOME/aureo/aureo.novo" "$PREFIX/bin/aureo" && rm -f "$HOME/aureo/aureo.novo"
# Partida automática: roda quando o celular liga (precisa do app Termux:Boot, aberto uma vez).
cat > "$HOME/.termux/boot/aureo-trabalhador" <<'BOOT'
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
[ -f "$HOME/.aureo-trabalhador" ] && aureo iniciar
BOOT
chmod 700 "$HOME/.termux/boot/aureo-trabalhador"
[ -x "$HOME/llama.cpp/build/bin/llama-completion" ] || echo "Aviso: falta o llama-completion (cd ~/llama.cpp && cmake --build build -j2 --target llama-completion)."
ls "$HOME"/models/tucano2-aureo-v*-Q8_0.gguf > /dev/null 2>&1 || echo "Aviso: nenhum modelo tucano2-aureo em ~/models (aureo modelo v2)."
echo "Instalado. Próximo passo: aureo configurar"
