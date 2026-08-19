import json
import time
from pathlib import Path

import yt_dlp


CANAL_NOME = "Cavaquinho do Zero - Victor Cazzoli"

ARQUIVO = Path(__file__).parent / "videos.json"


# Pesquisas utilizadas para descobrir os vídeos
PESQUISAS = [
    "Victor Cazzoli cavaquinho",
    "Victor Cazzoli cavaquinho iniciante",
    "Victor Cazzoli cavaquinho acordes",
    "Victor Cazzoli cavaquinho batidas",
    "Victor Cazzoli cavaquinho ritmo",
    "Victor Cazzoli cavaquinho técnica",
    "Victor Cazzoli cavaquinho exercício",
    "Victor Cazzoli cavaquinho samba",
    "Victor Cazzoli cavaquinho pagode",
    "Victor Cazzoli cavaquinho como tocar",
    "Victor Cazzoli cavaquinho música",
    "Victor Cazzoli cavaquinho repertório",
]


def buscar_pesquisa(pesquisa, quantidade=50):

    consulta = f"ytsearch{quantidade}:{pesquisa}"

    opcoes = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": True,
        "ignoreerrors": True,
    }

    resultados = []

    with yt_dlp.YoutubeDL(opcoes) as ydl:

        try:

            info = ydl.extract_info(
                consulta,
                download=False,
            )

        except Exception as erro:

            print(
                f"Erro na pesquisa: {pesquisa}"
            )

            print(erro)

            return []

    if not info:
        return []

    for video in info.get("entries", []):

        if not video:
            continue

        video_id = video.get("id")

        titulo = video.get("title")

        canal = video.get("channel")

        canal_uploader = video.get("uploader")

        if not video_id or not titulo:
            continue

        # Verifica se pertence ao canal desejado
        canal_resultado = (
            canal
            or canal_uploader
            or ""
        )

        if canal_resultado.lower() != CANAL_NOME.lower():

            continue

        resultados.append(
            {
                "id": video_id,
                "titulo": titulo,
                "canal": canal_resultado,
                "url": f"https://www.youtube.com/watch?v={video_id}",
            }
        )

    return resultados


def classificar_video(titulo):

    texto = titulo.lower()

    # FUNDAMENTOS
    if any(
        palavra in texto
        for palavra in [
            "do zero",
            "iniciante",
            "iniciantes",
            "primeira aula",
            "primeiros passos",
            "como segurar",
            "como afinar",
            "afinação",
            "afinacao",
            "15 minutos",
        ]
    ):
        return "Fundamentos"

    # ACORDES
    if any(
        palavra in texto
        for palavra in [
            "acorde",
            "acordes",
            "acorde maior",
            "acorde menor",
            "acordes maiores",
            "acordes menores",
            "sétima",
            "setima",
            "harmonia",
        ]
    ):
        return "Acordes"

    # RITMO
    if any(
        palavra in texto
        for palavra in [
            "batida",
            "batidas",
            "levada",
            "levadas",
            "ritmo",
            "palhetada",
            "palhetadas",
        ]
    ):
        return "Ritmo"

    # TÉCNICA
    if any(
        palavra in texto
        for palavra in [
            "exercício",
            "exercicio",
            "técnica",
            "tecnica",
            "coordenação",
            "coordenacao",
            "dedilhado",
            "mão direita",
            "mao direita",
            "mão esquerda",
            "mao esquerda",
        ]
    ):
        return "Técnica"

    # REPERTÓRIO
    if any(
        palavra in texto
        for palavra in [
            "como tocar",
            "aprenda a tocar",
            "música",
            "musica",
            "pagode",
            "samba",
            "cover",
            "versão",
            "versao",
        ]
    ):
        return "Repertório"

    return "Outros"


def descobrir_videos():

    todos = {}

    print()
    print("=" * 70)
    print("🎵 DESCOBRINDO VÍDEOS DO CANAL")
    print("=" * 70)

    for numero, pesquisa in enumerate(
        PESQUISAS,
        start=1,
    ):

        print()
        print(
            f"[{numero}/{len(PESQUISAS)}] "
            f"Pesquisando: {pesquisa}"
        )

        resultados = buscar_pesquisa(
            pesquisa,
            quantidade=50,
        )

        print(
            f"   Encontrados no canal: "
            f"{len(resultados)}"
        )

        for video in resultados:

            video_id = video["id"]

            if video_id not in todos:

                video["categoria"] = classificar_video(
                    video["titulo"]
                )

                todos[video_id] = video

        # Pequena pausa para não fazer
        # dezenas de requisições seguidas
        time.sleep(1)

    return list(todos.values())


def salvar(videos):

    with open(
        ARQUIVO,
        "w",
        encoding="utf-8",
    ) as arquivo:

        json.dump(
            videos,
            arquivo,
            ensure_ascii=False,
            indent=2,
        )


def mostrar_resumo(videos):

    categorias = {}

    for video in videos:

        categoria = video["categoria"]

        categorias[categoria] = (
            categorias.get(categoria, 0) + 1
        )

    print()
    print("=" * 70)
    print("📊 RESUMO")
    print("=" * 70)

    print(
        f"Total de vídeos: {len(videos)}"
    )

    print()

    for categoria, quantidade in sorted(
        categorias.items()
    ):

        print(
            f"{categoria:15} "
            f"{quantidade}"
        )


if __name__ == "__main__":

    videos = descobrir_videos()

    if videos:

        salvar(videos)

        mostrar_resumo(videos)

        print()
        print(
            f"✅ Catálogo salvo em:"
        )

        print(
            ARQUIVO
        )

    else:

        print()
        print(
            "❌ Nenhum vídeo encontrado."
        )