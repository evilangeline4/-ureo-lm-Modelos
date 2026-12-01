#!/usr/bin/env python3
"""Trabalhador do modelo Áureo no J7 (fase 4).

Pede ao site um lote de itens já organizados pelas regras, roda o modelo treinado offline em cada um e
devolve a sugestão. O site guarda a sugestão à parte, só para comparar com o catálogo: nada é publicado.

Configuração (uma vez): arquivo ~/.aureo-trabalhador com duas linhas, SITE=<endereço do site> e
SEGREDO=<segredo do trabalhador>, permissão 600. O segredo é só do trabalhador (MODEL_WORKER_SECRET na Vercel);
nenhuma senha do banco, sessão do Telegram ou código do painel passa por aqui.

Uso normal pelo comando `aureo` (ver LEIA.md). Direto:
  python aureo_trabalhador.py               # um lote e para
  python aureo_trabalhador.py --sempre      # lote atrás de lote, com pausa quando não houver itens
Opções: --limite N, --modelo CAMINHO, --resumo. Tamanho do lote, espera, horário, bateria e calor vêm do painel
(seção Modelo Áureo), que também pode pausar o celular e mandar ele se atualizar.
"""
import argparse
import glob
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

VERSAO = "2"
HOME = os.path.expanduser("~")
BASE = os.environ.get("AUREO_BASE") or "https://raw.githubusercontent.com/evilangeline4/-ureo-lm-modelos/main/trabalhador"
LLAMA = os.environ.get("AUREO_LLAMA") or os.path.join(HOME, "llama.cpp", "build", "bin", "llama-completion")
CONFIG = os.environ.get("AUREO_CONFIG") or os.path.join(HOME, ".aureo-trabalhador")

# Mesmo prompt curto do treino (eval-modelo/promptV2.mjs no arquivo-aureo): mudar aqui exige treinar de novo.
SISTEMA_CURTO = "Organize o item do acervo de cursos. Responda só com JSON: kind, curso (número na lista ou 0), cursoNovo, titulo."
MAX_LEGENDA = 1200  # caracteres; legendas enormes estouram o contexto do J7


def turno(papel, texto):
    return f"<|im_start|>{papel}\n{texto}<|im_end|>\n"


def entrada(item):
    linhas = [f"Fonte: {item.get('fonte') or '(nenhuma)'}"]
    if item.get("topico"):
        linhas.append(f"Tópico: {item['topico']}")
    legenda = (item.get("legenda") or "")[:MAX_LEGENDA]
    linhas.append(f"Legenda: {legenda if legenda else '(vazia)'}")
    linhas.append(f"Arquivo: {item.get('arquivo') or '(nenhum)'}")
    if item.get("tipo"):
        linhas.append(f"Tipo do arquivo: {item['tipo']}")
    cursos = item.get("cursos") or []
    lista = "\n".join(f"{n + 1}. {t}" for n, t in enumerate(cursos)) if cursos else "(nenhum)"
    linhas.append(f"Cursos desta fonte:\n{lista}")
    return "\n".join(linhas)


def montar_prompt(item):
    return turno("system", SISTEMA_CURTO) + turno("user", entrada(item)) + "<|im_start|>assistant\n"


def esquema(n):
    # Mesma ordem de chaves do esquema da avaliação (JSON.stringify no promptV2.mjs).
    return json.dumps({
        "type": "object",
        "properties": {
            "kind": {"enum": ["lesson", "noise", "index", "ambiguous"]},
            "curso": {"enum": list(range(n + 1))},
            "cursoNovo": {"type": ["string", "null"]},
            "titulo": {"type": ["string", "null"]},
        },
        "required": ["kind", "curso", "cursoNovo", "titulo"],
        "additionalProperties": False,
    }, separators=(",", ":"), ensure_ascii=False)


def ler_config():
    if not os.path.exists(CONFIG):
        sys.exit(f"Falta {CONFIG} (SITE=... e SEGREDO=...). Veja as instruções do trabalhador.")
    if os.stat(CONFIG).st_mode & 0o077:
        os.chmod(CONFIG, 0o600)
    cfg = {}
    for linha in open(CONFIG, encoding="utf-8"):
        if "=" in linha:
            k, v = linha.strip().split("=", 1)
            cfg[k.strip()] = v.strip()
    site, segredo = cfg.get("SITE", "").rstrip("/"), cfg.get("SEGREDO", "")
    if not (site.startswith("https://") or site.startswith("http://127.0.0.1")) or not segredo:
        sys.exit(f"{CONFIG} precisa de SITE=https://... e SEGREDO=...")
    return site, segredo


class Falha(Exception):
    """Problema passageiro (rede, site fora do ar): o trabalhador espera e tenta de novo."""


def chamar(site, segredo, caminho, corpo=None, tolerante=False):
    dados = None if corpo is None else json.dumps(corpo, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(site + caminho, data=dados, method="GET" if corpo is None else "POST")
    req.add_header("Authorization", f"Bearer {segredo}")
    if dados is not None:
        req.add_header("Content-Type", "application/json")
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if tolerante:
                return None
            if e.code in (401, 404):
                sys.exit("O site recusou o trabalhador (senha errada ou MODEL_WORKER_SECRET não configurada na Vercel).")
            if e.code < 500 or tentativa == 2:
                raise Falha(f"o site respondeu {e.code} em {caminho.split('?')[0]}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if tolerante and tentativa == 2:
                return None
            if tentativa == 2:
                raise Falha(f"sem conexão com o site ({type(e).__name__})")
        time.sleep(10 * (tentativa + 1))


def ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def saude():
    """Bateria, tomada, temperatura e memória livre, quando o Android deixa ler (sem root)."""
    pasta = "/sys/class/power_supply/battery"
    cap, st, temp = ler(f"{pasta}/capacity"), ler(f"{pasta}/status"), ler(f"{pasta}/temp")
    mem = None
    for linha in (ler("/proc/meminfo") or "").splitlines():
        if linha.startswith("MemAvailable:"):
            mem = int(linha.split()[1]) // 1024
    return {
        "bateria": int(cap) if cap and cap.isdigit() else None,
        "carregando": None if not st else st in ("Charging", "Full"),
        "temperatura": round(int(temp) / 10, 1) if temp and temp.lstrip("-").isdigit() else None,
        "memLivreMb": mem,
    }


def estado(site, segredo, fase, erro=None):
    """Conta ao painel o que está fazendo e como está o celular. Falhar aqui nunca para o trabalho."""
    corpo = {"versao": VERSAO, "fase": fase[:120], "erro": (erro or None) and erro[:240], **saude()}
    chamar(site, segredo, "/api/trabalhador/estado", corpo, tolerante=True)


def baixar(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def atualizar_programa(site, segredo):
    """Ordem do painel: baixa a versão nova, confere e reinicia com ela (sem perder o que já foi enviado)."""
    diz("O painel pediu atualização. Baixando a versão nova...")
    try:
        novo_py, novo_sh = baixar(BASE + "/aureo_trabalhador.py"), baixar(BASE + "/aureo")
        compile(novo_py, "aureo_trabalhador.py", "exec")
        if subprocess.run(["bash", "-n"], input=novo_sh, capture_output=True).returncode != 0:
            raise ValueError("comando aureo com erro")
    except Exception as e:
        diz(f"Atualização falhou ({type(e).__name__}); sigo com a versão atual.")
        estado(site, segredo, "atualização falhou", f"{type(e).__name__}: {e}")
        return
    destino = os.path.abspath(__file__)
    with open(destino + ".novo", "wb") as f:
        f.write(novo_py)
    os.replace(destino + ".novo", destino)
    prefixo = os.environ.get("PREFIX")
    if prefixo and os.path.isdir(os.path.join(prefixo, "bin")):
        cmd = os.path.join(prefixo, "bin", "aureo")
        with open(cmd + ".novo", "wb") as f:
            f.write(novo_sh)
        os.chmod(cmd + ".novo", 0o755)
        os.replace(cmd + ".novo", cmd)
    diz("Atualizado. Reiniciando com a versão nova.")
    os.execv(sys.executable, [sys.executable, "-u", destino] + sys.argv[1:])


def rodar_modelo(modelo, item, pasta):
    cursos = item.get("cursos") or []
    arq = os.path.join(pasta, "prompt.txt")
    with open(arq, "w", encoding="utf-8") as f:
        f.write(montar_prompt(item))
    t0 = time.time()
    try:
        r = subprocess.run(
            [LLAMA, "-m", modelo, "-f", arq, "-no-cnv", "-n", "96", "-c", "1024", "-t", "4", "--temp", "0",
             "-s", "1", "-j", esquema(len(cursos)), "--no-display-prompt"],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        texto = re.sub(r"\[end of text\]\s*$", "", r.stdout or "").strip()
        bruto = json.loads(texto)
    except Exception:
        bruto = None
    seg = round(time.time() - t0, 1)
    if not isinstance(bruto, dict) or bruto.get("kind") not in ("lesson", "noise", "index", "ambiguous"):
        # Saída inválida: registra como "ambiguous" sem curso nem título, para o item não voltar sempre.
        return {"id": item["id"], "kind": "ambiguous", "curso": None, "cursoNovo": False, "titulo": None, "segundos": seg}, False
    curso_n = bruto.get("curso") if isinstance(bruto.get("curso"), int) else 0
    if 0 < curso_n <= len(cursos):
        curso, novo = cursos[curso_n - 1], False
    else:
        curso, novo = (bruto.get("cursoNovo") or None), True
    titulo = bruto.get("titulo") or None
    corta = lambda v, n: v.strip()[:n] if isinstance(v, str) and v.strip() else None
    return {"id": item["id"], "kind": bruto["kind"], "curso": corta(curso, 240), "cursoNovo": bool(novo and curso),
            "titulo": corta(titulo, 420), "segundos": seg}, True


def diz(texto):
    print(time.strftime("%d/%m %H:%M") + "  " + texto, flush=True)


MOTIVOS = {"painel": "pausado pelo painel", "horario": "fora do horário de trabalho", "bateria": "bateria baixa fora da tomada", "calor": "celular quente demais"}


def um_lote(site, segredo, modelo, nome, limite):
    """Pede um lote e faz. Devolve (itens feitos, ordem do painel)."""
    estado(site, segredo, "pedindo lote")
    lote = chamar(site, segredo, f"/api/trabalhador/lote?modelo={nome}" + (f"&limite={limite}" if limite else ""))
    ordem = lote.get("ordem") or {}
    if ordem.get("atualizar"):
        atualizar_programa(site, segredo)
    itens = lote.get("itens") or []
    if not itens:
        motivo = MOTIVOS.get(ordem.get("motivo") or "", "nenhum item novo")
        diz(f"Esperando: {motivo}.")
        estado(site, segredo, f"esperando: {motivo}")
        return 0, ordem
    diz(f"Lote com {len(itens)} itens. Rodando o modelo {nome}...")
    sugestoes, invalidos = [], 0
    with tempfile.TemporaryDirectory(prefix="aureo-") as pasta:
        try:
            for n, item in enumerate(itens, 1):
                estado(site, segredo, f"item {n}/{len(itens)}")
                s, ok = rodar_modelo(modelo, item, pasta)
                invalidos += 0 if ok else 1
                sugestoes.append(s)
                print(f"  {n}/{len(itens)}  {s['segundos']} s  {'ok' if ok else 'saída inválida'}", flush=True)
        finally:
            if sugestoes:
                r = chamar(site, segredo, "/api/trabalhador/sugestoes", {"modelo": nome, "sugestoes": sugestoes})
                diz(f"Enviadas: {r.get('guardadas', 0)} guardadas, {r.get('ignoradas', 0)} ignoradas, {invalidos} inválidas.")
    return len(itens), ordem


def main():
    p = argparse.ArgumentParser(description="Trabalhador do modelo Áureo no J7")
    p.add_argument("--modelo", help="arquivo .gguf (padrão: o tucano2-aureo de versão mais alta em ~/models)")
    p.add_argument("--limite", type=int, default=0, help="itens por lote (padrão: o que o painel mandar)")
    p.add_argument("--sempre", action="store_true")
    p.add_argument("--pausa", type=float, default=5, help="minutos de espera sem itens, se o painel não disser")
    p.add_argument("--resumo", action="store_true", help="só mostra as contagens guardadas no site")
    a = p.parse_args()

    modelo = a.modelo
    if not modelo:
        achados = glob.glob(os.path.join(HOME, "models", "tucano2-aureo-v*-Q8_0.gguf"))
        versao = lambda c: int(re.search(r"-v(\d+)-", os.path.basename(c)).group(1))
        modelo = max(achados, key=versao) if achados else None
    if not modelo or not os.path.exists(modelo):
        sys.exit("Modelo não encontrado em ~/models.")
    nome = re.sub(r"-Q\d.*$", "", os.path.basename(modelo).replace(".gguf", ""))
    if not os.path.exists(LLAMA):
        sys.exit("Falta o llama-completion (cmake --build build --target llama-completion).")
    site, segredo = ler_config()

    if a.resumo:
        print(json.dumps(chamar(site, segredo, f"/api/trabalhador/resumo?modelo={nome}"), ensure_ascii=False, indent=1))
        return
    limite = max(1, min(50, a.limite)) if a.limite else 0
    while True:
        try:
            feitos, ordem = um_lote(site, segredo, modelo, nome, limite)
        except Falha as e:
            diz(f"Problema passageiro: {e}. Tento de novo em alguns minutos.")
            if not a.sempre:
                sys.exit(1)
            estado(site, segredo, "esperando a conexão voltar", str(e))
            feitos, ordem = 0, {}
        if not a.sempre:
            break
        if feitos == 0:
            esperar = ordem.get("esperarMin") or a.pausa
            time.sleep(max(1, min(60, float(esperar))) * 60)


if __name__ == "__main__":
    # "aureo parar" manda SIGTERM: termina como Ctrl+C (manda o que já foi feito e encerra o modelo).
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        main()
    except KeyboardInterrupt:
        diz("Parado.")
