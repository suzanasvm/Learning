import json
import subprocess
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# ============================================================
# CONFIGURAÇÃO
# ============================================================

st.set_page_config(
    page_title="Cavaquinho do Zero",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE = Path(__file__).parent
ARQUIVO_VIDEOS = BASE / "videos.json"
ARQUIVO_PROGRESSO = BASE / "progresso.json"
CANAL = "https://www.youtube.com/@victorcavaco"

# ============================================================
# ESTILO
# ============================================================

st.markdown(
    """
    <style>
    .titulo-principal {
        font-size: 42px;
        font-weight: 700;
    }
    .subtitulo {
        font-size: 20px;
        color: #666666;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# CARREGAR VÍDEOS E PROGRESSO
# ============================================================

def carregar_videos():
    if not ARQUIVO_VIDEOS.exists():
        return []
    try:
        with open(ARQUIVO_VIDEOS, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        if isinstance(dados, list):
            return dados
        return []
    except Exception as erro:
        st.error(f"Erro ao carregar videos.json: {erro}")
        return []

def remover_duplicados(lista):
    resultado = {}
    for video in lista:
        video_id = video.get("id")
        if not video_id:
            continue
        if video_id not in resultado:
            resultado[video_id] = video
    return list(resultado.values())

videos = remover_duplicados(carregar_videos())

def carregar_progresso():
    if not ARQUIVO_PROGRESSO.exists():
        return set()
    try:
        with open(ARQUIVO_PROGRESSO, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        if isinstance(dados, list):
            return set(dados)
        return set()
    except Exception:
        return set()

def salvar_progresso():
    with open(ARQUIVO_PROGRESSO, "w", encoding="utf-8") as arquivo:
        json.dump(
            list(st.session_state.concluidos),
            arquivo,
            ensure_ascii=False,
            indent=2,
        )

if "concluidos" not in st.session_state:
    st.session_state.concluidos = carregar_progresso()

# ============================================================
# NOMENCLATURA DIDÁTICA E AGRUPAMENTOS (MÁX 5 POR GRUPO)
# ============================================================

def gerar_agrupamentos_evolucoes(lista_videos, tamanho_max=5):
    """
    Classifica os vídeos em categorias com nomes voltados a iniciantes
    e divide em módulos de no máximo 5 vídeos.
    """
    # Mapeamento com títulos sugestivos e intuitivos
    categorias_regras = [
        ("🌱 1. Primeiros Passos", ["afinação", "afinar", "conhecendo", "postura", "zero", "iniciante"]),
        ("✋ 2. Mão Esquerda: Acordes & Trocas", ["acorde", "quadrada", "sequência", "mão esquerda", "posição"]),
        ("🥁 3. Mão Direita: Ritmo & Batidas", ["palhetada", "batida", "ritmo", "samba", "pagode", "partido alto"]),
        ("🎵 4. Suas Primeiras Músicas", ["música", "tocar", "fácil", "simplificada", "repertório"]),
        ("🧩 5. Harmonia & Campo Harmônico", ["campo harmônico", "harmonia", "escala", "tom", "relativa"]),
    ]

    agrupamentos = {}

    for video in lista_videos:
        titulo = video.get("titulo", "").lower()
        alocado = False

        for nome_grupo, palavras_chave in categorias_regras:
            if palavras_chave and any(kw in titulo for kw in palavras_chave):
                agrupamentos.setdefault(nome_grupo, []).append(video)
                alocado = True
                break

        if not alocado:
            agrupamentos.setdefault("🌱 1. Primeiros Passos", []).append(video)

    # Divide grupos com mais de 5 vídeos em sub-módulos/partes
    agrupamentos_finais = {}
    for nome_grupo, vids in agrupamentos.items():
        if len(vids) <= tamanho_max:
            agrupamentos_finais[nome_grupo] = vids
        else:
            for i in range(0, len(vids), tamanho_max):
                parte = (i // tamanho_max) + 1
                agrupamentos_finais[f"{nome_grupo} (Parte {parte})"] = vids[i : i + tamanho_max]

    return agrupamentos_finais

agrupamentos_evolucoes = gerar_agrupamentos_evolucoes(videos, tamanho_max=5)

# ============================================================
# ALTERAR CONCLUSÃO
# ============================================================

def alternar_conclusao(video_id):
    if video_id in st.session_state.concluidos:
        st.session_state.concluidos.remove(video_id)
    else:
        st.session_state.concluidos.add(video_id)
    salvar_progresso()

# ============================================================
# MOSTRAR VÍDEO VIA IFRAME (SEM AUTOPLAY)
# ============================================================

def mostrar_video(video, contexto="curso", indice=0):
    video_id = video.get("id")
    titulo = video.get("titulo", "Vídeo sem título")
    categoria = video.get("categoria", "Aulas")

    concluido = video_id in st.session_state.concluidos

    if concluido:
        st.markdown(f"### ✅ {titulo}")
    else:
        st.markdown(f"### 🎵 {titulo}")

    st.caption(f"Tópico: {categoria}")

    # Exibe o vídeo usando iframe com autoplay desativado
    if video_id:
        iframe_code = f"""
        <iframe 
            width="100%" 
            height="385" 
            src="https://www.youtube.com/embed/{video_id}?autoplay=0" 
            frameborder="0" 
            allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture" 
            allowfullscreen>
        </iframe>
        """
        components.html(iframe_code, height=400)
    else:
        st.warning("ID do vídeo não foi encontrado.")

    chave_botao = f"concluir_{contexto}_{video_id}_{indice}"
    texto_botao = "↩️ Marcar como pendente" if concluido else "✅ Marcar como concluída"

    if st.button(texto_botao, key=chave_botao, use_container_width=True):
        alternar_conclusao(video_id)
        st.rerun()

# ============================================================
# SIDEBAR / MENU SUSPENSO
# ============================================================

with st.sidebar:
    st.title("🎵 Cavaquinho do Zero")
    st.caption("Aprenda no seu ritmo")
    st.divider()

    # Estruturação das opções em seções bem delimitadas
    modulos = list(agrupamentos_evolucoes.keys())
    ferramentas = [
        "🔎 Buscar aulas",
        "📊 Meu progresso",
        "🔄 Atualizar catálogo",
        "ℹ️ Sobre"
    ]
    
    opcoes_totais = modulos + ["--- Ferramentas ---"] + ferramentas

    st.subheader("📚 Escolha o Módulo")
    # Menu suspenso (Selectbox) para navegação limpa
    pagina = st.selectbox(
        "Navegue pelos módulos e ferramentas:",
        options=opcoes_totais,
        index=0
    )

    st.divider()
    st.link_button("▶️ Abrir canal do Victor", CANAL, use_container_width=True)

# ============================================================
# CONTEÚDO PRINCIPAL
# ============================================================

if pagina in agrupamentos_evolucoes:
    st.title(f"📌 {pagina}")
    st.write("Siga os vídeos abaixo em ordem. Tente dominar uma aula antes de avançar para a próxima!")
    st.divider()

    lista_do_grupo = agrupamentos_evolucoes[pagina]
    
    for indice, video in enumerate(lista_do_grupo):
        mostrar_video(
            video,
            contexto=pagina.replace(" ", "_").lower(),
            indice=indice,
        )
        st.divider()

elif pagina == "🔎 Buscar aulas":
    st.title("🔎 Buscar aulas")
    st.write("Digite o assunto que você deseja praticar hoje.")

    busca = st.text_input(
        "O que você quer aprender?",
        placeholder="Ex: batida de partido alto, dó maior, afinação...",
    )

    if busca:
        termo = busca.lower()
        resultados = [v for v in videos if termo in v.get("titulo", "").lower()]

        st.write(f"🔎 {len(resultados)} resultado(s) encontrado(s)")
        st.divider()

        for indice, video in enumerate(resultados):
            mostrar_video(video, contexto="busca", indice=indice)
            st.divider()
    else:
        st.info("Digite um termo acima para pesquisar aulas.")

elif pagina == "📊 Meu progresso":
    st.title("📊 Meu progresso")
    total = len(videos)
    concluidos = len(st.session_state.concluidos)
    percentual = concluidos / total if total > 0 else 0

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Aulas concluídas", concluidos)
    with col2:
        st.metric("Aproveitamento Geral", f"{percentual:.0%}")

    st.progress(percentual)
    st.divider()

    if st.button("🗑️ Resetar meu progresso", type="secondary"):
        st.session_state.concluidos = set()
        salvar_progresso()
        st.success("Progresso reiniciado.")
        st.rerun()

elif pagina == "🔄 Atualizar catálogo":
    st.title("🔄 Atualizar aulas")
    st.write("Busca novos vídeos disponíveis no canal e atualiza seu app.")

    if st.button("🔄 Atualizar catálogo agora", type="primary"):
        with st.spinner("Procurando novas aulas no canal..."):
            resultado = subprocess.run(
                [sys.executable, "catalogo.py"],
                cwd=BASE,
                capture_output=True,
                text=True,
            )

        if resultado.returncode == 0:
            st.success("Catálogo atualizado com sucesso!")
            st.rerun()
        else:
            st.error("Ocorreu um erro durante a atualização.")

elif pagina == "ℹ️ Sobre":
    st.title("ℹ️ Sobre o Curso")
    st.markdown(
        """
        ## 🎵 Cavaquinho do Zero
        Este aplicativo organiza o aprendizado de cavaquinho em etapas lógicas e fáceis de acompanhar, divididas por blocos de até 5 aulas cada.
        """
    )
elif pagina == "--- Ferramentas ---":
    st.info("Por favor, selecione um Módulo de estudo ou uma Ferramenta válida no menu suspenso ao lado.")