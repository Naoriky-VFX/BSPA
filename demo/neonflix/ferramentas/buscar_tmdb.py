"""Atualiza o catálogo estático do Neonflix com dados do TMDB."""
import json
import re
import unicodedata
from html import unescape
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parents[1]
IMAGEM = "https://image.tmdb.org/t/p/"
CORES = [["#00E5FF", "#842BFF"], ["#FF2079", "#FFAE00"],
         ["#00FF99", "#007AFF"], ["#B536FF", "#FF3459"]]


def ler_chave(variavel):
    for linha in (RAIZ / ".env").read_text(encoding="utf-8-sig").splitlines():
        nome, _, valor = linha.partition("=")
        if nome.strip() == variavel:
            chave = valor.partition("#")[0].strip().strip("\"'")
            if chave:
                return chave
    raise SystemExit(f"Falta {variavel} no .env da raiz.")


def buscar(chave, caminho, language="pt-BR", **params):
    query = urlencode(dict(api_key=chave, language=language, **params))
    for tentativa in range(4):
        try:
            with urlopen(f"https://api.themoviedb.org/3/{caminho}?{query}", timeout=25) as r:
                return json.load(r)
        except HTTPError as erro:
            if erro.code != 429 and erro.code < 500:
                raise SystemExit(f"TMDB: HTTP {erro.code} em {caminho}") from None
            motivo = f"HTTP {erro.code}"
        except (OSError, ValueError) as erro:
            motivo = type(erro).__name__
        if tentativa < 3:
            time.sleep(2 ** tentativa)
    raise SystemExit(f"Falha em {caminho}: {motivo}")


def classificacao(dados, extra):
    for pais in dados[extra]["results"]:
        if pais["iso_3166_1"] != "BR":
            continue
        for registro in pais.get("release_dates", [pais]):
            valor = registro.get("certification") or registro.get("rating")
            if valor in ("L", "10", "12", "14", "16", "18"):
                return valor
    return ""


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", unescape(texto).casefold())
    return re.findall(r"\w+", "".join(c for c in texto if not unicodedata.combining(c)))


def trailer(chave, youtube, caminho, titulo, original):
    for idioma in ("pt-BR", "en-US"):
        videos = buscar(chave, caminho + "/videos", language=idioma)
        for v in videos["results"]:
            if (v["site"] == "YouTube" and v["type"] == "Trailer" and v.get("official")
                    and re.fullmatch(r"[\w-]{11}", v["key"], re.ASCII)):
                return v["key"], "tmdb"
    for nome, sufixo in [(titulo, " trailer oficial"), (original, " trailer")]:
        palavras = normalizar(nome)
        if not palavras:
            continue
        query = urlencode(dict(key=youtube, part="snippet", type="video",
                               videoEmbeddable="true", q=nome + sufixo, maxResults=10))
        try:
            with urlopen("https://www.googleapis.com/youtube/v3/search?" + query, timeout=25) as r:
                itens = json.load(r)["items"]
        except (OSError, ValueError, KeyError) as erro:
            print(f"YouTube indisponível para {caminho}: {getattr(erro, 'code', type(erro).__name__)}")
            break
        for video in itens:
            tokens = normalizar(video["snippet"]["title"])
            codigo = video["id"]["videoId"]
            if ("trailer" in tokens and re.fullmatch(r"[\w-]{11}", codigo, re.ASCII)
                    and any(tokens[i:i+len(palavras)] == palavras for i in range(len(tokens)))):
                return codigo, "youtube"
    return "", ""


def detalhes(chave, youtube, rota, item):
    filme = rota == "movie"
    tipo = "filme" if filme else "serie"
    extra = "release_dates" if filme else "content_ratings"
    caminho = f"{rota}/{item['id']}"
    d = buscar(chave, caminho, append_to_response=extra)
    data = d.get("release_date" if filme else "first_air_date")
    sinopse = (d.get("overview") or "").strip()
    if not sinopse or not d.get("poster_path") or not data:
        return None
    duracao = ""
    if filme and d.get("runtime"):
        horas, minutos = divmod(d["runtime"], 60)
        duracao = f"{horas}h {minutos:02d}min"
    elif not filme and d.get("number_of_seasons"):
        n = d["number_of_seasons"]
        duracao = f"{n} temporada" + ("s" if n != 1 else "")
    fundo = d.get("backdrop_path")
    campo = "title" if filme else "name"
    codigo, fonte = trailer(chave, youtube, caminho, d[campo], d["original_" + campo])
    return {
        "trailer": codigo,
        "trailer_fonte": fonte,
        "id": f"{tipo}-{d['id']}",
        "titulo": d["title" if filme else "name"],
        "tipo": tipo,
        "generos": [g["name"] for g in d["genres"]],
        "ano": int(data[:4]),
        "nota": round(float(d["vote_average"]), 1),
        "duracao": duracao,
        "classificacao": classificacao(d, extra),
        "sinopse": sinopse,
        "tagline": d.get("tagline") or "",
        "cores": CORES[d["id"] % len(CORES)],
        "destaque": False,
        "capa": IMAGEM + "w342" + d["poster_path"],
        "fundo": IMAGEM + "w1280" + fundo if fundo else "",
        "tmdb": "https://www.themoviedb.org/" + caminho,
    }


def populares(chave, youtube, rota):
    obras = []
    vistos = set()
    with ThreadPoolExecutor(max_workers=5) as pool:
        for pagina in range(1, 501):
            lista = buscar(chave, rota + "/popular", page=pagina)
            candidatos = []
            for item in lista["results"]:
                if item["id"] not in vistos and item.get("poster_path") and (item.get("overview") or "").strip():
                    vistos.add(item["id"])
                    candidatos.append(item)
            while candidatos:
                lote = candidatos[:20 - len(obras)]
                del candidatos[:len(lote)]
                resultados = pool.map(lambda i: detalhes(chave, youtube, rota, i), lote)
                for item, obra in zip(lote, resultados):
                    if obra:
                        obras.append((item["popularity"], obra))
                if len(obras) == 20:
                    return obras
            if pagina >= lista["total_pages"]:
                break
    raise SystemExit(f"Faltam obras elegíveis em {rota}.")


def main():
    chave = ler_chave("TMDB_API_KEY")
    youtube = ler_chave("YOUTUBE_API_KEY")
    ranking = populares(chave, youtube, "movie") + populares(chave, youtube, "tv")
    ranking.sort(key=lambda par: par[0], reverse=True)
    obras = [obra for _, obra in ranking]
    for posicao, obra in enumerate(obras[:10], 1):
        obra["top10"] = posicao
        obra["destaque"] = posicao <= 3
    texto = "window.NEONFLIX_OBRAS = " + json.dumps(obras, ensure_ascii=False, indent=2) + ";\n"
    if chave in texto or youtube in texto:
        raise SystemExit("Gravação bloqueada por conter a chave.")
    (RAIZ / "js" / "dados.js").write_text(texto, encoding="utf-8")
    print("Catálogo atualizado com 20 filmes e 20 séries.")
    fontes = [obra["trailer_fonte"] for obra in obras]
    print(f"TMDB: {fontes.count('tmdb')} | YouTube: {fontes.count('youtube')} | Sem trailer: {fontes.count('')}")


if __name__ == "__main__":
    main()
