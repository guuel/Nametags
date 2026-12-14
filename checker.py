"""Procura gamertags curtas sem perfil encontrado no Xbox (via OpenXBL)."""
import itertools, json, os, random, string, sys, time
import urllib.error, urllib.parse, urllib.request

API = "https://api.xbl.io/v2/search/"
CHAVE = os.environ.get("OPENXBL_API_KEY", "")
LIMITE = int(os.environ.get("LIMITE", "140"))   # plano grátis: 150/hora
PAUSA = float(os.environ.get("PAUSA", "11"))    # evita o limite da Microsoft
TAMANHOS = (2, 3, 4)
ESTADO, SAIDA = "estado.json", "candidatas.txt"


def nomes(tamanho):
    """Todas as combinações iniciadas por letra, em ordem aleatória fixa."""
    letras = string.ascii_lowercase
    resto = itertools.product(letras + string.digits, repeat=tamanho - 1)
    lista = [a + "".join(r) for a, r in itertools.product(letras, resto)]
    random.Random(tamanho).shuffle(lista)
    return lista


def valores(obj, chaves):
    """Percorre o JSON e devolve os valores das chaves de gamertag."""
    if isinstance(obj, dict):
        if str(obj.get("id", "")).lower() in chaves:
            yield str(obj.get("value", ""))
        for k, v in obj.items():
            if k.lower() in chaves and isinstance(v, str):
                yield v
            yield from valores(v, chaves)
    elif isinstance(obj, list):
        for item in obj:
            yield from valores(item, chaves)


def lista_de_perfis(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("people", "profileUsers") and isinstance(v, list):
                return True
            if lista_de_perfis(v):
                return True
    return False


def existe(nome):
    req = urllib.request.Request(
        API + urllib.parse.quote(nome),
        headers={"X-Authorization": CHAVE, "Accept": "application/json",
                 "User-Agent": "xbox-tags/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            dados = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise
    # Resposta em formato desconhecido nunca conta como "livre"
    if not lista_de_perfis(dados):
        raise RuntimeError("Resposta inesperada: " + json.dumps(dados)[:500])
    alvo = nome.lower().replace(" ", "")
    return any(v.lower().replace(" ", "") == alvo
               for v in valores(dados, {"gamertag", "moderngamertag"}))


def main():
    if not CHAVE:
        sys.exit("Defina o secret OPENXBL_API_KEY.")
    if not existe("Major Nelson"):
        sys.exit("Teste falhou: um perfil conhecido não foi encontrado.")
    time.sleep(PAUSA)

    estado = {}
    if os.path.exists(ESTADO):
        with open(ESTADO) as f:
            estado = json.load(f)
    feitas, erro = 0, None
    try:
        for t in TAMANHOS:
            lista = nomes(t)
            i = estado.get(str(t), 0)
            while i < len(lista) and feitas < LIMITE:
                nome = lista[i]
                ocupada = existe(nome)
                print(nome, "ocupada" if ocupada else "CANDIDATA", flush=True)
                if not ocupada:
                    with open(SAIDA, "a") as f:
                        f.write(nome + "\n")
                i += 1
                feitas += 1
                estado[str(t)] = i
                time.sleep(PAUSA)
    except Exception as e:  # salva o progresso antes de sair
        erro = e
    with open(ESTADO, "w") as f:
        json.dump(estado, f)
    print(f"{feitas} nomes verificados.")
    if erro and getattr(erro, "code", None) != 429:
        sys.exit(f"Erro: {erro}")


if __name__ == "__main__":
    main()
