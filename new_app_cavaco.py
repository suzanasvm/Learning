import json
import re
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
# FUNÇÃO PARA TRADUZIR TÍTULOS EM INGLÊS PARA PORTUGUÊS
# ============================================================

def traduzir_titulo(titulo):
    """
    Substitui frases e termos comuns em inglês nos títulos dos vídeos
    para o português.
    """
    dicionario_traducoes = {
        r"(?i)TOP EXERCISES for BEGINNER Cavaquinho Players": "Principais Exercícios para Iniciantes no Cavaquinho",
        r"(?i)Master the Squares and Play Thousands of Songs": "Domine as Quadradas e Toque Milhares de Músicas",
        r"(?i)SECRET REVEALED! - Pagode and Samba Beat on the Cavaquinho": "SEGREDO REVELADO! - Batida de Pagode e Samba no Cavaquinho",
        r"(?i)Unlock your motor coordination!": "Destrave sua coordenação motora!",
        r"(?i)Learn how to unlock your motor coordination on the cavaquinho!": "Aprenda a destravar sua coordenação motora no cavaquinho!",
        r"(?i)FAMOUS SOLO to play on the FIRST DAY of CAVACO": "SOLO FAMOSO para tocar no PRIMEIRA DIA de CAVACO",
        r"(?i)The easiest cavaquinho rhythm for beginners \+ 2 very easy songs": "O ritmo mais fácil de cavaquinho para iniciantes + 2 músicas muito fáceis",
        r"(?i)for complete beginners": "para iniciantes do zero",
        r"(?i)LEARN MAJOR CHORDS ON THE CAVAQUINHO WITHOUT": "APRENDA ACORDES MAIORES NO CAVAQUINHO SEM COMPLICAÇÃO",
        r"(?i)BEGINNER": "Iniciante",
        r"(?i)EXERCISES": "Exercícios",
        r"(?i)Cavaquinho Players": "Tocadores de Cavaquinho",
        r"(?i)Lesson with Professor": "Aula com o Professor",
        r"(?i)Step by Step": "Passo a Passo",
    }

    for padrao, traducao in dicionario_traducoes.items():
        titulo = re.sub(padrao, traducao, titulo)

    return titulo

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
# CARREGAR VÍDEOS E PROGRESSO (SUPORTE A S, R E ESTADO SALVO)
# ============================================================

def carregar_videos():
    if not ARQUIVO_VIDEOS.exists():
        return []
    try:
        with open(ARQUIVO_VIDEOS, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        if isinstance(dados, list):
            for v in dados:
                if "titulo" in v:
                    v["titulo"] = traduzir_titulo(v["titulo"])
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

def carregar_dados_salvos():
    """Carrega o progresso de S e R, além do último perfil e página acessados."""
    padrao = {
        "progressos": {"S": set(), "R": set()},
        "ultimo_usuario": "S",
        "ultima_pagina": None
    }
    if not ARQUIVO_PROGRESSO.exists():
        return padrao
    try:
        with open(ARQUIVO_PROGRESSO, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        
        if isinstance(dados, dict):
            return {
                "progressos": {
                    "S": set(dados.get("S", [])),
                    "R": set(dados.get("R", []))
                },
                "ultimo_usuario": dados.get("ultimo_usuario", "S"),
                "ultima_pagina": dados.get("ultima_pagina", None)
            }
        elif isinstance(dados, list):
            # Compatibilidade com versão antiga
            return {
                "progressos": {"S": set(dados), "R": set()},
                "ultimo_usuario": "S",
                "ultima_pagina": None
            }
        return padrao
    except Exception:
        return padrao

def salvar_dados(progressos, usuario_atual, pagina_atual):
    """Grava o progresso e as preferências atuais no arquivo JSON."""
    dados_para_salvar = {
        "S": list(progressos.get("S", set())),
        "R": list(progressos.get("R", set())),
        "ultimo_usuario": usuario_atual,
        "ultima_pagina": pagina_atual
    }
    with open(ARQUIVO_PROGRESSO, "w", encoding="utf-8") as arquivo:
        json.dump(dados_para_salvar, arquivo, ensure_ascii=False, indent=2)

# Inicializa as variáveis de sessão
dados_salvos = carregar_dados_salvos()

if "progressos_usuarios" not in st.session_state:
    st.session_state.progressos_usuarios = dados_salvos["progressos"]

if "usuario_ativo" not in st.session_state:
    st.session_state.usuario_ativo = dados_salvos["ultimo_usuario"]

if "pagina_ativa" not in st.session_state:
    st.session_state.pagina_ativa = dados_salvos["ultima_pagina"]

# ============================================================
# NOMENCLATURA DIDÁTICA E AGRUPAMENTOS (MÁX 5 POR GRUPO)
# ============================================================

def gerar_agrupamentos_evolucoes(lista_videos, tamanho_max=5):
    categorias_regras = [
        ("🌱 1. Primeiros Passos", ["afinação", "afinar", "conhecendo", "postura", "zero", "iniciante", "exercício", "exercicios", "exercise"]),
        ("✋ 2. Mão Esquerda: Acordes & Trocas", ["acorde", "quadrada", "sequência", "mão esquerda", "posição", "coordenação"]),
        ("🥁 3. Mão Direita: Ritmo & Batidas", ["palhetada", "batida", "ritmo", "samba", "pagode", "partido alto"]),
        ("🎵 4. Suas Primeiras Músicas", ["música", "tocar", "fácil", "simplificada", "repertório", "solo"]),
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

def alternar_conclusao(video_id, usuario):
    conjunto_user = st.session_state.progressos_usuarios[usuario]
    if video_id in conjunto_user:
        conjunto_user.remove(video_id)
    else:
        conjunto_user.add(video_id)
    salvar_dados(
        st.session_state.progressos_usuarios,
        st.session_state.usuario_ativo,
        st.session_state.pagina_ativa
    )

# ============================================================
# MOSTRAR VÍDEO VIA IFRAME (SEM AUTOPLAY)
# ============================================================

def mostrar_video(video, contexto="curso", indice=0):
    video_id = video.get("id")
    titulo = video.get("titulo", "Vídeo sem título")
    categoria = video.get("categoria", "Aulas")

    concluidos_atual = st.session_state.progressos_usuarios[st.session_state.usuario_ativo]
    concluido = video_id in concluidos_atual

    if concluido:
        st.markdown(f"### ✅ {titulo}")
    else:
        st.markdown(f"### 🎵 {titulo}")

    st.caption(f"Tópico: {categoria}")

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

    chave_botao = f"concluir_{st.session_state.usuario_ativo}_{contexto}_{video_id}_{indice}"
    texto_botao = "↩️ Marcar como pendente" if concluido else "✅ Marcar como concluída"

    if st.button(texto_botao, key=chave_botao, use_container_width=True):
        alternar_conclusao(video_id, st.session_state.usuario_ativo)
        st.rerun()

# ============================================================
# SIDEBAR / CONTROLES DE USUÁRIO E MENU
# ============================================================

modulos = list(agrupamentos_evolucoes.keys())
ferramentas = [
    "🔎 Buscar aulas",
    "📊 Meu progresso",
    "🔄 Atualizar catálogo",
    "ℹ️ Sobre"
]

opcoes_totais = modulos + ["--- Ferramentas ---"] + ferramentas

# Valida se a última página salva ainda existe na lista de opções
idx_pagina = 0
if st.session_state.pagina_ativa in opcoes_totais:
    idx_pagina = opcoes_totais.index(st.session_state.pagina_ativa)

with st.sidebar:
    st.title("🎵 Cavaquinho do Zero")
    
    st.subheader("👤 Selecione o Perfil")
    
    # Callback para salvar troca de perfil
    def ao_mudar_usuario():
        novo_user = st.session_state.select_usuario
        st.session_state.usuario_ativo = novo_user
        salvar_dados(
            st.session_state.progressos_usuarios,
            novo_user,
            st.session_state.pagina_ativa
        )

    usuario_selecionado = st.selectbox(
        "Quem está estudando?",
        options=["S", "R"],
        index=0 if st.session_state.usuario_ativo == "S" else 1,
        format_func=lambda x: f"Perfil {x}",
        key="select_usuario",
        on_change=ao_mudar_usuario
    )
    
    st.caption(f"Progresso ativo: **Perfil {st.session_state.usuario_ativo}**")
    st.divider()

    st.subheader("📚 Escolha o Módulo")

    # Callback para salvar troca de página
    def ao_mudar_pagina():
        nova_pag = st.session_state.select_pagina
        st.session_state.pagina_ativa = nova_pag
        salvar_dados(
            st.session_state.progressos_usuarios,
            st.session_state.usuario_ativo,
            nova_pag
        )

    pagina = st.selectbox(
        "Navegue pelos módulos e ferramentas:",
        options=opcoes_totais,
        index=idx_pagina,
        key="select_pagina",
        on_change=ao_mudar_pagina
    )

    st.divider()
    st.link_button("▶️ Abrir canal do Victor", CANAL, use_container_width=True)

# Garante sincronização da página atual
st.session_state.pagina_ativa = pagina
usuario_atual = st.session_state.usuario_ativo
concluidos_atual = st.session_state.progressos_usuarios[usuario_atual]

# ============================================================
# CONTEÚDO PRINCIPAL
# ============================================================

if pagina in agrupamentos_evolucoes:
    st.title(f"📌 {pagina}")
    st.write(f"Estudando como **Perfil {usuario_atual}**. Siga os vídeos abaixo em ordem:")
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
    st.title(f"📊 Progresso do Perfil {usuario_atual}")
    total = len(videos)
    concluidos = len(concluidos_atual)
    percentual = concluidos / total if total > 0 else 0

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Aulas concluídas", concluidos)
    with col2:
        st.metric("Aproveitamento Geral", f"{percentual:.0%}")

    st.progress(percentual)
    st.divider()

    if st.button(f"🗑️ Resetar progresso do Perfil {usuario_atual}", type="secondary"):
        st.session_state.progressos_usuarios[usuario_atual] = set()
        salvar_dados(
            st.session_state.progressos_usuarios,
            usuario_atual,
            pagina
        )
        st.success(f"Progresso do Perfil {usuario_atual} reiniciado.")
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
        Este aplicativo organiza o aprendizado de cavaquinho em etapas lógicas com suporte a múltiplos usuários (**S** e **R**), memorizando automaticamente seu perfil e último menu acessado.
        """
    )
elif pagina == "--- Ferramentas ---":
    st.info("Por favor, selecione um Módulo de estudo ou uma Ferramenta válida no menu suspenso ao lado.")
