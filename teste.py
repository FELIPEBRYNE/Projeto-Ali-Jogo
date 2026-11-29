# -*- coding: utf-8 -*-
"""
=============================================================================
 O TESOURO PERDIDO - Escape Room de Análise Combinatória (Python + Pygame)
=============================================================================
 HISTÓRIA: em um pequeno cais com uma única casa, John (mergulhador
 profissional) desce cada vez mais fundo atrás de um tesouro perdido. Cada
 profundidade é bloqueada por uma trava que só abre com a resposta certa.
 Em casa, Margaret (esposa de John) espera por ele.

 REGRAS:
   - Cada pergunta tem um TEMPO LIMITE (maior nos níveis mais difíceis).
   - Se o tempo acabar: FIM DE JOGO, com um final alternativo para cada nível.
   - Se o jogador ERRAR: John volta um nível e recebe uma pergunta DIFERENTE
     (cada nível tem um banco com várias perguntas).
   - Acertou: John desce para o próximo nível.

 ÁUDIO: trilha sonora e efeitos são SINTETIZADOS pelo próprio código
 (nenhum arquivo .mp3/.wav). Botão de som no canto superior direito
 (ou tecla M no PC). Se o aparelho não tiver áudio, o jogo roda mudo.

 - Sem arquivos externos: tudo é desenhado com pygame.draw + SysFont.
 - Responsivo: posições e tamanhos são frações da tela (PC e celular).
 - Só toque/clique: teclado virtual e botões de múltipla escolha.

 COMO PERSONALIZAR: edite apenas a seção 1 (textos, perguntas e respostas).
=============================================================================
"""

import array
import math
import os
import random
import sys
import threading
import unicodedata

import pygame

# =============================================================================
# 1) CONTEÚDO DO JOGO  <-- EDITE AQUI
# =============================================================================
TITULO_JOGO = "O TESOURO PERDIDO"
SUBTITULO_JOGO = "Cada metro mais fundo exige uma resposta."

JOHN = "John"
MARGARET = "Margaret"
NARRADOR = "Narrador"

MSG_ERRO = "Código Incorreto!"
MSG_ERRO_ESCOLHA = "Resposta incorreta!"
MSG_ACERTO = "A trava cedeu!"

# Cada fala é uma tupla: (quem_fala, texto)  ou  (quem_fala, texto, local)
# "local" decide a ilustração:
#     "cais"       -> John e Margaret no cais, ao entardecer
#     "noite"      -> John e Margaret no cais, à noite
#     "fundo"      -> John no fundo do mar, ao lado do baú aberto
#     "final"      -> John e Margaret no cais ao amanhecer, com o tesouro
#     ("fim", k)   -> John em apuros na profundidade do nível k (0 a 6)
#     (sem local)  -> John na profundidade do nível atual

# Cena de abertura (mostrada ao apertar JOGAR)
INTRO = [
    (NARRADOR, "No fim de um pequeno cais existe uma única casa. Nela vive Margaret, "
               "que todas as tardes espera o marido voltar do mar.", "cais"),
    (NARRADOR, "John é mergulhador profissional. Há anos ele persegue a lenda de um "
               "tesouro perdido no fundo daquelas águas.", "cais"),
    (MARGARET, "Tem certeza, John? O mar está escuro hoje. Vou deixar a luz da janela "
               "acesa até você voltar.", "cais"),
    (JOHN, "Eu volto, Margaret. Falo com você pelo rádio a cada descida. "
           "Hoje eu encontro o tesouro.", "cais"),
    (NARRADOR, "John salta do cais. Cada nível mais fundo é fechado por uma trava antiga, "
               "e o ar é limitado: abra-a antes que o tempo acabe. Um erro faz John "
               "recuar um nível!", "cais"),
]

# Frases aleatórias quando o jogador erra e John volta um nível
RECUO_FALAS = [
    (JOHN, "Errei... Calma, vou tentar de novo com mais atenção."),
    (MARGARET, "Respire fundo, John. Você consegue, mas cuide do tempo."),
    (JOHN, "Uma nova trava, uma nova chance. Vamos lá!"),
    (MARGARET, "Não desista, John. Estou aqui esperando por você."),
]

# Os 7 níveis. Campos:
#   "titulo"       : nome do local (topo do painel da pergunta)
#   "profundidade" : metros (aparece no jogo e na ilustração)
#   "tempo"        : segundos para responder (padrão do nível; mais difícil = mais tempo)
#   "cena"         : diálogo mostrado ao CHEGAR no nível (antes da pergunta)
#   "perguntas"    : BANCO de perguntas do nível (pelo menos 2). Ao errar e voltar,
#                    o jogador recebe uma pergunta que ainda não viu naquele nível.
#        cada pergunta:  "pergunta", "modo" ("num" | "texto" | "escolha"),
#                        "resposta" (num/texto: string ou lista de aceitas),
#                        "opcoes" + "correta" (escolha: índice 0 = A, 1 = B...),
#                        "tempo" (opcional: sobrescreve o tempo do nível)
#   "fim"          : final alternativo se o TEMPO ACABAR neste nível:
#                    {"titulo": ..., "linhas": [falas...]}
NIVEIS = [
    # ================================================================ NÍVEL 1
    {
        "titulo": "NÍVEL 1 - A Trava de Bronze",
        "profundidade": 8,
        "tempo": 40,
        "cena": [
            (NARRADOR, "A luz do sol ainda alcança o fundo. Uma trava de bronze, coberta "
                       "de cracas, bloqueia a entrada do naufrágio."),
            (JOHN, "Margaret, achei a primeira trava. Vou tentar abri-la."),
        ],
        "perguntas": [
            {   # princípio multiplicativo: 3 x 4 = 12
                "pergunta": "Para mergulhar, John pode escolher entre 3 máscaras e 4 pares "
                            "de nadadeiras. Quantas combinações diferentes de 1 máscara e "
                            "1 par de nadadeiras ele pode montar?",
                "modo": "num", "resposta": "12",
            },
            {   # 2 x 5 = 10
                "pergunta": "Do cais, John pode sair por 2 pontos de descida e seguir por "
                            "5 rotas até o naufrágio. Quantos trajetos diferentes ele pode "
                            "fazer?",
                "modo": "num", "resposta": "10",
            },
            {   # 3 x 2 x 4 = 24
                "pergunta": "Margaret prepara o jantar com 3 tipos de peixe, 2 acompanhamentos "
                            "e 4 sobremesas. Quantos cardápios diferentes ela pode montar, "
                            "com 1 item de cada tipo?",
                "modo": "num", "resposta": "24",
            },
        ],
        "fim": {
            "titulo": "FINAL 1 - A Maré Subiu",
            "linhas": [
                (NARRADOR, "John hesita diante da trava de bronze. Enquanto pensa, o tempo "
                           "passa e a maré sobe, fechando a entrada do naufrágio.", ("fim", 0)),
                (MARGARET, "John, a maré virou! Suba agora, é perigoso demais!", ("fim", 0)),
                (NARRADOR, "Ele obedece e volta ao cais de mãos vazias. Naquela noite, "
                           "Margaret prepara um chá quente.", "noite"),
                (JOHN, "Perdi a minha chance... mas amanhã a maré estará baixa de novo.", "noite"),
            ],
        },
    },
    # ================================================================ NÍVEL 2
    {
        "titulo": "NÍVEL 2 - As Válvulas Antigas",
        "profundidade": 15,
        "tempo": 55,
        "cena": [
            (MARGARET, "John, está me ouvindo? A maré está mudando aqui no cais."),
            (JOHN, "Estou bem. A água está mais fria, e a próxima trava tem várias "
                   "peças que precisam ser encaixadas na ordem certa."),
        ],
        "perguntas": [
            {   # 4! = 24
                "pergunta": "A trava tem 4 válvulas diferentes, que devem ser giradas uma de "
                            "cada vez. De quantas ordens distintas é possível girar todas "
                            "as válvulas?",
                "modo": "num", "resposta": "24",
            },
            {   # 5! = 120
                "pergunta": "Para ligar o equipamento, John precisa conectar 5 mangueiras "
                            "diferentes, uma por vez. De quantas ordens distintas ele pode "
                            "fazer as conexões?",
                "modo": "num", "resposta": "120",
            },
            {   # 6! = 720
                "pergunta": "6 mergulhadores entram na água um de cada vez, formando uma "
                            "fila. De quantas maneiras diferentes essa fila pode ser "
                            "organizada?",
                "modo": "num", "resposta": "720",
            },
        ],
        "fim": {
            "titulo": "FINAL 2 - A Tempestade",
            "linhas": [
                (NARRADOR, "As peças continuam emperradas. Lá em cima, nuvens negras cobrem "
                           "o céu e o vento começa a uivar.", ("fim", 1)),
                (MARGARET, "John, uma tempestade está chegando! Estou puxando a sua "
                           "mangueira, venha para a superfície!", ("fim", 1)),
                (NARRADOR, "John sobe às pressas. O cais balança, mas a pequena casa "
                           "resiste à noite inteira.", "noite"),
                (MARGARET, "Você me assustou. Nunca mais mergulhe quando o tempo estiver "
                           "virando.", "noite"),
            ],
        },
    },
    # ================================================================ NÍVEL 3
    {
        "titulo": "NÍVEL 3 - A Sala dos Cilindros",
        "profundidade": 25,
        "tempo": 70,
        "cena": [
            (NARRADOR, "A luz some. A lanterna de John desenha um túnel pálido e revela "
                       "uma sala cheia de objetos abandonados."),
            (JOHN, "Passei dos vinte metros. A trava só cede se eu souber quantas "
                   "escolhas existem entre estas coisas."),
        ],
        "perguntas": [
            {   # C(8,3) = 56
                "pergunta": "Há 8 cilindros de ar na sala e John só pode levar 3 deles. De "
                            "quantas maneiras ele pode escolher esses 3 cilindros?",
                "modo": "num", "resposta": "56",
            },
            {   # C(10,2) = 45
                "pergunta": "A equipe tem 10 mergulhadores e vai escolher 2 deles para ficar "
                            "de vigia no cais. Quantas duplas diferentes podem ser formadas?",
                "modo": "num", "resposta": "45",
            },
            {   # C(7,4) = 35
                "pergunta": "Entre 7 lanternas diferentes, John deve levar exatamente 4. De "
                            "quantas maneiras ele pode fazer essa escolha?",
                "modo": "num", "resposta": "35",
            },
        ],
        "fim": {
            "titulo": "FINAL 3 - Pouco Ar",
            "linhas": [
                (NARRADOR, "Sem conseguir decidir, John gasta o ar que tinha. O alarme do "
                           "manômetro começa a soar.", ("fim", 2)),
                (JOHN, "Margaret... meu ar está acabando. Preciso subir devagar para não "
                       "passar mal.", ("fim", 2)),
                (NARRADOR, "A subida lenta o salva, mas leva horas. Ele chega ao cais "
                           "exausto, e o tesouro continua lá embaixo.", "noite"),
                (MARGARET, "Descanse, meu amor. O mar não vai fugir.", "noite"),
            ],
        },
    },
    # ================================================================ NÍVEL 4
    {
        "titulo": "NÍVEL 4 - O Painel de Dígitos",
        "profundidade": 35,
        "tempo": 90,
        "cena": [
            (MARGARET, "Você está aí embaixo há muito tempo... Controle o seu ar, por favor."),
            (JOHN, "Fique tranquila. Achei um painel com números e letras gravados. "
                   "Estou chegando perto."),
        ],
        "perguntas": [
            {   # 9 x 9 x 8 x 7 = 4536
                "pergunta": "O painel tem os dígitos de 0 a 9. A senha possui 4 dígitos "
                            "distintos e não pode começar com 0. Quantas senhas são possíveis?",
                "modo": "num", "resposta": "4536",
            },
            {   # números pares de 3 algarismos distintos = 328
                "pergunta": "Quantos números pares de 3 algarismos distintos existem?",
                "modo": "num", "resposta": "328",
            },
            {   # 5 x 4 x 10 x 9 = 1800
                "pergunta": "A placa do barco de John tem 2 letras distintas escolhidas entre "
                            "A, B, C, D e E, seguidas de 2 dígitos distintos (0 a 9). "
                            "Quantas placas são possíveis?",
                "modo": "num", "resposta": "1800",
            },
        ],
        "fim": {
            "titulo": "FINAL 4 - A Lanterna Apagou",
            "linhas": [
                (NARRADOR, "O painel continua sem resposta. De repente, a lanterna de John "
                           "pisca e se apaga.", ("fim", 3)),
                (JOHN, "Está tudo escuro... Margaret, não consigo ver nada!", ("fim", 3)),
                (MARGARET, "Fique parado, John! Vou chamar a equipe de resgate pelo rádio "
                           "agora mesmo!", ("fim", 3)),
                (NARRADOR, "A equipe o guia pela mangueira até a superfície. John está a "
                           "salvo, mas a noite já caiu.", "noite"),
            ],
        },
    },
    # ================================================================ NÍVEL 5
    {
        "titulo": "NÍVEL 5 - A Parede de Letras",
        "profundidade": 45,
        "tempo": 100,
        "cena": [
            (NARRADOR, "O casco do navio se estende como uma cidade submersa. Numa parede, "
                       "letras de bronze formam palavras que podem ser reorganizadas."),
            (JOHN, "Margaret, isto é muito maior do que a lenda contava. "
                   "Será que a trava aceita as letras em outra ordem?"),
        ],
        "perguntas": [
            {   # 9!/2! = 181440   (correta = B)
                "pergunta": "Quantos anagramas distintos tem a palavra MERGULHAR?",
                "modo": "escolha",
                "opcoes": ["362.880", "181.440", "90.720", "40.320"], "correta": 1,
            },
            {   # 7!/2! = 2520   (correta = C)
                "pergunta": "Quantos anagramas distintos tem a palavra TESOURO?",
                "modo": "escolha",
                "opcoes": ["5.040", "1.260", "2.520", "840"], "correta": 2,
            },
            {   # 8!/2! = 20160   (correta = D)
                "pergunta": "Quantos anagramas distintos tem a palavra AVENTURA?",
                "modo": "escolha",
                "opcoes": ["40.320", "10.080", "5.040", "20.160"], "correta": 3,
            },
        ],
        "fim": {
            "titulo": "FINAL 5 - O Casco Cede",
            "linhas": [
                (NARRADOR, "Enquanto John tenta decifrar as letras, a velha estrutura do "
                           "casco range e começa a ruir ao redor dele.", ("fim", 4)),
                (JOHN, "O casco está cedendo! Preciso sair daqui agora!", ("fim", 4)),
                (NARRADOR, "Ele escapa por pouco, mas perde a lanterna e o mapa. Do tesouro, "
                           "só restam as lendas.", "noite"),
                (MARGARET, "Você está vivo. Isso é tudo o que importa.", "noite"),
            ],
        },
    },
    # ================================================================ NÍVEL 6
    {
        "titulo": "NÍVEL 6 - A Equipe de Resgate",
        "profundidade": 60,
        "tempo": 140,
        "cena": [
            (MARGARET, "Já escureceu aqui no cais, mas a luz da janela continua acesa. "
                       "A equipe de resgate está de prontidão no rádio."),
            (JOHN, "Só mais um pouco. Se algo der errado, preciso saber quantas equipes "
                   "diferentes podem descer me buscar."),
        ],
        "perguntas": [
            {   # C(9,4) - C(5,4) - 4*C(5,3) = 81
                "pergunta": "O grupo de resgate tem 5 homens e 4 mulheres. Quantas equipes de "
                            "4 pessoas podem ser formadas com pelo menos 2 mulheres?",
                "modo": "num", "resposta": "81",
            },
            {   # C(9,4) - C(6,4) = 111
                "pergunta": "A equipe de resgate tem 6 homens e 3 mulheres. Quantas equipes de "
                            "4 pessoas podem ser formadas com pelo menos 1 mulher?",
                "modo": "num", "resposta": "111",
            },
            {   # C(8,4) - C(6,2) = 55
                "pergunta": "Em um grupo de 8 pessoas, incluindo John e Margaret, quantas "
                            "equipes de 4 pessoas podem ser formadas sem que John e Margaret "
                            "participem juntos da mesma equipe?",
                "modo": "num", "resposta": "55",
            },
        ],
        "fim": {
            "titulo": "FINAL 6 - Resgate no Limite",
            "linhas": [
                (NARRADOR, "O tempo se esgota. O ar de John chega ao fim, e ele começa a "
                           "sentir tontura.", ("fim", 5)),
                (MARGARET, "Equipe, desçam agora! John precisa de ajuda!", ("fim", 5)),
                (NARRADOR, "Os mergulhadores de resgate o alcançam bem a tempo. John passa "
                           "alguns dias se recuperando.", "noite"),
                (JOHN, "Margaret... acho que cheguei longe demais.", "noite"),
                (MARGARET, "Você voltou. Isso basta por hoje.", "noite"),
            ],
        },
    },
    # ================================================================ NÍVEL 7
    {
        "titulo": "NÍVEL 7 - O Salão do Tesouro",
        "profundidade": 75,
        "tempo": 180,
        "cena": [
            (NARRADOR, "No fundo do naufrágio, uma última trava protege uma grande câmara. "
                       "Ao redor dela há sete cadeiras em volta de uma mesa redonda."),
            (JOHN, "É agora. Quando eu voltar, vamos jantar com todos os amigos... "
                   "Última trava, e depois eu subo."),
        ],
        "perguntas": [
            {   # (6-1)! x 2 = 240
                "pergunta": "7 pessoas, incluindo John e Margaret, sentam-se em uma mesa "
                            "redonda, com John e Margaret sempre lado a lado. De quantos "
                            "modos isso pode ocorrer? (Rotações contam como uma só.)",
                "modo": "num", "resposta": "240",
            },
            {   # 3 x 8!/2! = 60480
                "pergunta": "Quantos anagramas da palavra MERGULHAR começam com uma vogal?",
                "modo": "num", "resposta": "60480",
            },
            {   # C(11,3) = 165
                "pergunta": "De quantas maneiras 12 moedas de ouro idênticas podem ser "
                            "distribuídas entre 4 mergulhadores, de modo que cada um receba "
                            "pelo menos 1 moeda?",
                "modo": "num", "resposta": "165",
            },
        ],
        "fim": {
            "titulo": "FINAL 7 - Tão Perto",
            "linhas": [
                (NARRADOR, "A última trava está diante de John, a um passo da câmara do "
                           "tesouro. Mas o ar acabou, e ele precisa subir.", ("fim", 6)),
                (JOHN, "Estava tão perto... Posso ver o brilho do ouro daqui!", ("fim", 6)),
                (NARRADOR, "John sobe de mãos vazias, mas vivo. No cais, Margaret o espera "
                           "com um abraço.", "noite"),
                (MARGARET, "Da próxima vez, nós descemos juntos. Prometo vigiar o relógio.",
                 "noite"),
            ],
        },
    },
]

# Cena final (mostrada depois de acertar o nível 7)
EPILOGO = [
    (NARRADOR, "A última trava cede com um estalo. A câmara se ilumina com o brilho de "
               "ouro e joias de séculos atrás.", "fundo"),
    (JOHN, "Margaret... eu consegui. O tesouro é real. Estou subindo agora.", "fundo"),
    (MARGARET, "Eu sabia! Venha logo para casa, John. Estou esperando no cais.", "fundo"),
    (NARRADOR, "John emerge ao amanhecer, abraçado ao baú. Margaret corre pelo cais "
               "para encontrá-lo.", "final"),
    (MARGARET, "Nunca mais me faça esperar tanto tempo assim.", "final"),
    (JOHN, "Prometo. O maior tesouro sempre esteve me esperando em casa.", "final"),
]

# =============================================================================
# 2) CONFIGURAÇÕES GERAIS
# =============================================================================
FPS = 60
MAX_CARACTERES = 20
DURACAO_ERRO_MS = 900
DURACAO_ACERTO_MS = 1100
VELOCIDADE_TEXTO = 55        # caracteres por segundo (efeito de digitação)
SEGUNDOS_ALERTA = 10         # nos últimos X segundos: bipes e batimentos

EM_ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ

OURO = (232, 190, 80)
OURO_ESCURO = (150, 112, 40)
AZUL_BORDA = (60, 140, 175)
PAINEL = (10, 20, 40)
TEXTO = (228, 240, 245)
CINZA = (110, 130, 150)
VERDE = (70, 200, 110)
VERMELHO = (220, 60, 60)

COR_PERSONAGEM = {JOHN: (80, 180, 230), MARGARET: (236, 120, 140), NARRADOR: OURO}

ESTILOS = {   # (fundo, borda, texto)
    "tecla":     ((24, 44, 70),  (70, 130, 170),  (228, 240, 245)),
    "apagar":    ((96, 40, 52),  (180, 80, 96),   (255, 225, 225)),
    "confirmar": ((20, 104, 92), (70, 210, 170),  (230, 255, 248)),
    "opcao":     ((22, 40, 66),  (90, 190, 220),  (235, 245, 250)),
    "jogar":     ((16, 98, 150), (120, 225, 245), (240, 252, 255)),
}


# =============================================================================
# 3) FUNÇÕES AUXILIARES
# =============================================================================
def R(x, y, w, h):
    """pygame.Rect aceitando floats."""
    return pygame.Rect(int(x), int(y), int(w), int(h))


def circ(surf, cor, x, y, r, largura=0):
    """Círculo aceitando floats (algumas versões do pygame exigem int)."""
    r = max(1, int(r))
    if largura and largura > r:
        largura = 0
    pygame.draw.circle(surf, cor, (int(x), int(y)), r, int(largura))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_cor(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (int(lerp(c1[0], c2[0], t)), int(lerp(c1[1], c2[1], t)),
            int(lerp(c1[2], c2[2], t)))


def rrect(surf, cor, rect, raio, largura=0):
    """Retângulo arredondado (com fallback para pygame antigo)."""
    try:
        pygame.draw.rect(surf, cor, rect, largura, border_radius=int(raio))
    except TypeError:
        pygame.draw.rect(surf, cor, rect, largura)


_cache_fontes = {}
_cache_tamanhos = {}


def fonte(tam, negrito=True):
    tam = max(8, int(tam))
    chave = (tam, negrito)
    if chave not in _cache_fontes:
        _cache_fontes[chave] = pygame.font.SysFont(
            "arial,dejavusans,helvetica,freesans", tam, bold=negrito)
    return _cache_fontes[chave]


def quebrar_texto(texto, f, largura_max):
    """Quebra o texto em linhas que cabem em largura_max."""
    linhas = []
    for paragrafo in texto.split("\n"):
        atual = ""
        for palavra in paragrafo.split(" "):
            while f.size(palavra)[0] > largura_max and len(palavra) > 1:
                n = len(palavra)
                while n > 1 and f.size(palavra[:n])[0] > largura_max:
                    n -= 1
                if atual:
                    linhas.append(atual)
                    atual = ""
                linhas.append(palavra[:n])
                palavra = palavra[n:]
            teste = palavra if not atual else atual + " " + palavra
            if f.size(teste)[0] <= largura_max:
                atual = teste
            else:
                linhas.append(atual)
                atual = palavra
        linhas.append(atual)
    return linhas


def texto_ajustado(surf, texto, rect, cor, tam_max, tam_min=10, alinhar="centro",
                   negrito=True, espaco=1.15, sombra=None, revelar=None):
    """
    Desenha texto DENTRO de rect com quebra automática, reduzindo a fonte até
    caber. 'revelar' = nº de caracteres a mostrar (efeito de digitação; o
    tamanho da fonte é calculado com o texto completo).
    """
    rect = R(rect.x, rect.y, rect.w, rect.h)
    if rect.w < 4 or rect.h < 4:
        return
    if sombra:
        off = max(1, int(tam_max * 0.05))
        texto_ajustado(surf, texto, rect.move(off, off), sombra, tam_max, tam_min,
                       alinhar, negrito, espaco, None, revelar)

    chave = (texto, rect.w, rect.h, int(tam_max), negrito, espaco)
    if chave in _cache_tamanhos:
        tam = _cache_tamanhos[chave]
    else:
        tam = int(tam_max)
        while True:
            f = fonte(tam, negrito)
            linhas = quebrar_texto(texto, f, rect.w)
            total = len(linhas) * int(f.get_height() * espaco)
            if (total <= rect.h and
                    all(f.size(l)[0] <= rect.w for l in linhas)) or tam <= tam_min:
                break
            tam -= max(1, int(tam * 0.06))
        if len(_cache_tamanhos) > 800:
            _cache_tamanhos.clear()
        _cache_tamanhos[chave] = tam

    f = fonte(tam, negrito)
    linhas = quebrar_texto(texto, f, rect.w)
    passo = int(f.get_height() * espaco)
    y = rect.y + (rect.h - passo * len(linhas)) // 2
    restante = revelar
    for linha in linhas:
        parte = linha
        if restante is not None:
            parte = linha[:max(0, restante)]
            restante -= len(linha) + 1
        if parte:
            img = f.render(parte, True, cor)
            x = rect.centerx - img.get_width() // 2 if alinhar == "centro" else rect.x
            surf.blit(img, (x, y))
        y += passo


def brilho(surf, centro, raio, cor, alfa):
    """Brilho circular suave (círculos concêntricos semitransparentes)."""
    raio = int(raio)
    if raio <= 2:
        return
    s = pygame.Surface((raio * 2, raio * 2), pygame.SRCALPHA)
    passos = 6
    for i in range(passos):
        r = max(1, int(raio * (1 - i / passos)))
        pygame.draw.circle(s, (cor[0], cor[1], cor[2], int(alfa * (i + 1) / passos)),
                           (raio, raio), r)
    surf.blit(s, (int(centro[0]) - raio, int(centro[1]) - raio))


def normaliza(s):
    """Maiúsculas, sem espaços e sem acentos (para comparar respostas)."""
    s = unicodedata.normalize("NFD", str(s).upper())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return "".join(s.split())


# =============================================================================
# 4) PERSONAGENS E OBJETOS (desenhados com formas)
# =============================================================================
def desenhar_mergulhador(s, x, y, esc, t, nadando=True):
    """John. (x, y) = centro do corpo; altura total ~0,92*esc."""
    traje, faixa, cobre = (28, 40, 64), (60, 150, 180), (184, 115, 58)
    bal = math.sin(t * 3) * 0.05 * esc if nadando else 0
    larg_membro = max(2, int(0.08 * esc))

    rrect(s, (232, 190, 52), R(x - 0.27 * esc, y - 0.20 * esc, 0.12 * esc, 0.36 * esc), 0.05 * esc)
    for lado in (-1, 1):
        fx, fy = x + lado * 0.08 * esc + bal * lado, y + 0.45 * esc
        pygame.draw.line(s, traje, (x + lado * 0.06 * esc, y + 0.15 * esc), (fx, fy), larg_membro)
        pygame.draw.polygon(s, (240, 130, 40),
                            [(fx - 0.04 * esc, fy), (fx + 0.04 * esc, fy),
                             (fx + 0.10 * esc, fy + 0.07 * esc), (fx - 0.10 * esc, fy + 0.07 * esc)])
    rrect(s, traje, R(x - 0.13 * esc, y - 0.17 * esc, 0.26 * esc, 0.34 * esc), 0.08 * esc)
    pygame.draw.rect(s, faixa, R(x - 0.13 * esc, y + 0.03 * esc, 0.26 * esc, 0.04 * esc))
    for lado in (-1, 1):
        pygame.draw.line(s, traje, (x + lado * 0.12 * esc, y - 0.13 * esc),
                         (x + lado * 0.20 * esc, y + 0.08 * esc + bal * lado), larg_membro)
    circ(s, cobre, x, y - 0.27 * esc, 0.12 * esc)
    circ(s, (150, 225, 240), x + 0.02 * esc, y - 0.27 * esc, 0.07 * esc)
    circ(s, (255, 255, 255), x, y - 0.29 * esc, max(1, 0.02 * esc))
    circ(s, (90, 60, 30), x - 0.10 * esc, y - 0.30 * esc, max(2, 0.025 * esc))
    return (x - 0.10 * esc, y - 0.30 * esc)


def desenhar_margaret(s, x, base, esc, t, acenando=False):
    """Margaret em pé. (x, base) = pés; altura total ~esc."""
    vestido, cabelo, pele = (200, 84, 108), (112, 62, 40), (242, 204, 172)
    lg = max(2, int(0.045 * esc))
    for lado in (-1, 1):
        pygame.draw.line(s, pele, (x + lado * 0.05 * esc, base - 0.14 * esc),
                         (x + lado * 0.05 * esc, base), lg)
    pygame.draw.polygon(s, vestido,
                        [(x - 0.09 * esc, base - 0.72 * esc), (x + 0.09 * esc, base - 0.72 * esc),
                         (x + 0.16 * esc, base - 0.12 * esc), (x - 0.16 * esc, base - 0.12 * esc)])
    ombro_y = base - 0.68 * esc
    pygame.draw.line(s, pele, (x - 0.09 * esc, ombro_y), (x - 0.14 * esc, base - 0.40 * esc), lg)
    if acenando:
        mao = (x + 0.18 * esc, base - 0.88 * esc + math.sin(t * 6) * 0.04 * esc)
    else:
        mao = (x + 0.14 * esc, base - 0.40 * esc)
    pygame.draw.line(s, pele, (x + 0.09 * esc, ombro_y), mao, lg)
    circ(s, cabelo, x, base - 0.84 * esc, 0.105 * esc)
    circ(s, cabelo, x, base - 0.95 * esc, 0.05 * esc)
    circ(s, pele, x, base - 0.82 * esc, 0.085 * esc)
    pygame.draw.arc(s, cabelo, R(x - 0.09 * esc, base - 0.93 * esc, 0.18 * esc, 0.14 * esc),
                    0, math.pi, max(2, int(0.04 * esc)))


def desenhar_bau(s, cx, base, larg, aberto, t):
    """Baú do tesouro (fechado ou aberto, cheio de moedas)."""
    madeira, ouro = (122, 74, 36), (238, 192, 66)
    h_corpo = larg * 0.5
    corpo = R(cx - larg / 2, base - h_corpo, larg, h_corpo)
    if aberto:
        brilho(s, (cx, base - h_corpo), larg * (1.2 + 0.1 * math.sin(t * 4)), (255, 220, 100), 110)
        pygame.draw.polygon(s, madeira,
                            [(cx - larg / 2, base - h_corpo), (cx + larg / 2, base - h_corpo),
                             (cx + larg * 0.42, base - h_corpo - larg * 0.38),
                             (cx - larg * 0.42, base - h_corpo - larg * 0.38)])
        for i in range(7):
            px = cx - larg * 0.40 + larg * 0.80 * i / 6
            py = base - h_corpo - larg * 0.04 * (1 + math.sin(i * 1.7))
            circ(s, ouro, px, py, max(2, larg * 0.08))
        rrect(s, madeira, corpo, larg * 0.06)
    else:
        rrect(s, madeira, corpo, larg * 0.06)
        rrect(s, (140, 88, 44), R(cx - larg / 2, base - h_corpo - larg * 0.20, larg, larg * 0.26), larg * 0.12)
    for fx in (-0.30, 0.30):
        pygame.draw.rect(s, ouro, R(cx + fx * larg - larg * 0.04, base - h_corpo, larg * 0.08, h_corpo))
    pygame.draw.rect(s, ouro, R(cx - larg * 0.06, base - h_corpo - larg * 0.04, larg * 0.12, larg * 0.14))
    rrect(s, (90, 56, 28), corpo, larg * 0.06, max(1, int(larg * 0.03)))


def desenhar_avatar(s, cx, cy, r, quem):
    """Rosto redondo de cada personagem (caixa de diálogo)."""
    cor = COR_PERSONAGEM.get(quem, OURO)
    circ(s, (14, 24, 46), cx, cy, r)
    if quem == JOHN:
        circ(s, (184, 115, 58), cx, cy, r * 0.78)
        circ(s, (150, 225, 240), cx + r * 0.10, cy, r * 0.45)
        circ(s, (255, 255, 255), cx - r * 0.05, cy - r * 0.12, max(1, r * 0.10))
    elif quem == MARGARET:
        circ(s, (112, 62, 40), cx, cy - r * 0.05, r * 0.78)
        circ(s, (112, 62, 40), cx, cy - r * 0.72, r * 0.25)
        circ(s, (242, 204, 172), cx, cy + r * 0.05, r * 0.55)
        circ(s, (50, 30, 20), cx - r * 0.2, cy, max(1, r * 0.06))
        circ(s, (50, 30, 20), cx + r * 0.2, cy, max(1, r * 0.06))
    else:
        for i in (-1, 0, 1):
            yy = cy + i * r * 0.32
            pygame.draw.arc(s, cor, R(cx - r * 0.62, yy - r * 0.14, r * 0.62, r * 0.28), 0, math.pi, 2)
            pygame.draw.arc(s, cor, R(cx, yy - r * 0.14, r * 0.62, r * 0.28), math.pi, 2 * math.pi, 2)
    circ(s, cor, cx, cy, r, max(2, int(r * 0.10)))


# =============================================================================
# 5) CENA ILUSTRADA: cais, casa, mar, naufrágio (corte lateral)
#    A parte estática é desenhada uma vez (cache); só o que se move é
#    redesenhado a cada frame.
# =============================================================================
_cache_cena = {}


def ajustar_aspecto(rect, amin=0.8, amax=1.15):
    """Mantém a ilustração com proporção razoável, centralizada em rect."""
    w, h = rect.w, rect.h
    if w > h * amax:
        nw = int(h * amax)
        return R(rect.centerx - nw / 2, rect.y, nw, h)
    if w < h * amin:
        nh = int(w / amin)
        return R(rect.x, rect.centery - nh / 2, w, nh)
    return rect.copy()


def geometria(W, H):
    """Posições-chave da cena."""
    g = {}
    g["yh"] = int(0.30 * H)                       # linha d'água
    g["deck_h"] = max(3, int(0.02 * H))
    g["ytop"] = g["yh"] - g["deck_h"]             # topo do deque
    g["pier_end"] = int(0.70 * W)
    g["hh"] = int(0.14 * H)
    g["hw"] = int(min(0.26 * W, 0.22 * H))
    g["hx"] = int(0.05 * W)
    g["hy"] = g["ytop"] - g["hh"]
    g["porta"] = R(g["hx"] + 0.12 * g["hw"], g["hy"] + 0.25 * g["hh"], 0.20 * g["hw"], 0.75 * g["hh"])
    g["janela"] = R(g["hx"] + 0.52 * g["hw"], g["hy"] + 0.22 * g["hh"], 0.32 * g["hw"], 0.42 * g["hh"])
    g["chamine"] = (g["hx"] + 0.72 * g["hw"], g["hy"] - 0.075 * H)
    g["leito"] = int(0.915 * H)                   # fundo do mar
    return g


def cena_estatica(W, H, tema):
    chave = (W, H, tema)
    if chave in _cache_cena:
        return _cache_cena[chave]
    if len(_cache_cena) > 8:
        _cache_cena.clear()

    g = geometria(W, H)
    yh = g["yh"]
    noite = tema == "noite"
    dusk = tema == "entardecer"
    s = pygame.Surface((W, H))

    # céu
    if noite:
        topo, hor = (6, 8, 28), (22, 38, 74)
    elif dusk:
        topo, hor = (38, 32, 84), (238, 134, 92)
    else:
        topo, hor = (96, 160, 226), (255, 214, 160)
    for y in range(yh):
        pygame.draw.line(s, lerp_cor(topo, hor, y / max(1, yh)), (0, y), (W, y))

    if noite:       # lua e estrelas
        mx, my, mr = int(0.80 * W), int(0.12 * H), max(4, int(0.045 * H))
        brilho(s, (mx, my), mr * 4, (190, 210, 255), 70)
        circ(s, (235, 240, 250), mx, my, mr)
        rng = random.Random(7)
        for _ in range(30):
            circ(s, (200, 210, 235), rng.random() * W, rng.random() * yh * 0.8, max(1, int(0.004 * H)))
    else:           # sol
        sx, sy, sr = int(0.80 * W), yh - int(0.02 * H), max(4, int(0.07 * H))
        brilho(s, (sx, sy), sr * 3, (255, 200, 120) if dusk else (255, 240, 200), 90)
        circ(s, (255, 226, 150) if dusk else (255, 248, 222), sx, sy, sr)
    cor_n = (24, 30, 56) if noite else ((122, 84, 126) if dusk else (255, 238, 228))
    for fx, fy, fw in ((0.22, 0.07, 0.20), (0.55, 0.13, 0.16), (0.86, 0.05, 0.14)):
        pygame.draw.ellipse(s, cor_n, R(fx * W - fw * W / 2, fy * H, fw * W, 0.035 * H))
        pygame.draw.ellipse(s, cor_n, R(fx * W - fw * W * 0.3, fy * H - 0.015 * H, fw * W * 0.6, 0.035 * H))

    # mar
    if noite:
        sup, fun = (8, 40, 70), (1, 3, 12)
    elif dusk:
        sup, fun = (26, 118, 160), (2, 8, 28)
    else:
        sup, fun = (60, 160, 200), (4, 18, 44)
    for y in range(yh, H):
        pygame.draw.line(s, lerp_cor(sup, fun, (y - yh) / max(1, H - yh)), (0, y), (W, y))
    if not noite:
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        for fx in (0.45, 0.62, 0.80, 0.95):
            x0 = fx * W
            pygame.draw.polygon(ov, (200, 240, 255, 14 if dusk else 22),
                                [(x0, yh), (x0 + 0.06 * W, yh), (x0 - 0.12 * W, 0.75 * H), (x0 - 0.22 * W, 0.75 * H)])
        s.blit(ov, (0, 0))

    # leito marinho
    pts = [(0, H)]
    for i in range(25):
        pts.append((W * i / 24.0, g["leito"] + 0.012 * H * math.sin(i * 1.3)))
    pts.append((W, H))
    pygame.draw.polygon(s, (52, 44, 46), pts)
    pygame.draw.rect(s, (34, 30, 34), R(0, 0.97 * H, W, H - 0.97 * H))
    for fx, fw in ((0.08, 0.10), (0.30, 0.07), (0.55, 0.09)):
        pygame.draw.ellipse(s, (38, 36, 42), R(fx * W, g["leito"] - 0.01 * H, fw * W, 0.05 * H))

    # naufrágio
    casco = [(0.80 * W, 0.93 * H), (0.83 * W, 0.82 * H), (0.90 * W, 0.78 * H),
             (W, 0.74 * H), (W, 0.93 * H)]
    pygame.draw.polygon(s, (12, 18, 30), casco)
    for fx in (0.86, 0.91, 0.96):
        pygame.draw.line(s, (22, 32, 46), (fx * W, 0.80 * H), (fx * W, 0.93 * H), max(1, int(0.006 * H)))
    pygame.draw.line(s, (12, 18, 30), (0.90 * W, 0.78 * H), (0.88 * W, 0.58 * H), max(2, int(0.012 * H)))
    pygame.draw.line(s, (12, 18, 30), (0.865 * W, 0.64 * H), (0.93 * W, 0.62 * H), max(2, int(0.008 * H)))

    # cais
    for fx in (0.06, 0.20, 0.34, 0.48, 0.62, 0.70):
        x = int(fx * W)
        pygame.draw.rect(s, (58, 40, 28), R(x - 0.007 * H, g["ytop"] + g["deck_h"], 0.014 * H, 0.16 * H))
    pygame.draw.rect(s, (136, 92, 56), R(0, g["ytop"], g["pier_end"], g["deck_h"]))
    pygame.draw.line(s, (176, 124, 78), (0, g["ytop"]), (g["pier_end"], g["ytop"]), 1)
    x = 0.0
    while x < g["pier_end"]:
        pygame.draw.line(s, (96, 64, 40), (int(x), g["ytop"]), (int(x), g["ytop"] + g["deck_h"]), 1)
        x += max(6, 0.04 * H)
    pygame.draw.rect(s, (86, 58, 36), R(g["pier_end"] - 0.012 * H, g["ytop"] - 0.04 * H, 0.016 * H, 0.04 * H))

    # a casa
    hx, hy, hw, hh = g["hx"], g["hy"], g["hw"], g["hh"]
    pygame.draw.rect(s, (88, 72, 70), R(g["chamine"][0] - 0.012 * H, g["chamine"][1], 0.024 * H, 0.06 * H))
    pygame.draw.polygon(s, (112, 44, 44),
                        [(hx - 0.04 * hw, hy), (hx + hw + 0.04 * hw, hy), (hx + hw / 2, hy - 0.075 * H)])
    pygame.draw.rect(s, (150, 100, 64), R(hx, hy, hw, hh))
    for i in range(1, 5):
        pygame.draw.line(s, (118, 76, 46), (hx, hy + hh * i / 5), (hx + hw, hy + hh * i / 5), 1)
    pygame.draw.rect(s, (84, 52, 32), g["porta"])
    circ(s, OURO, g["porta"].right - g["porta"].w * 0.2, g["porta"].centery, max(1, g["porta"].w * 0.07))

    _cache_cena[chave] = s
    return s


def desenhar_cena(s, rect, local, falando, t):
    """
    Ilustração animada dentro de rect.
      local: int (nível) | "cais" | "noite" | "fundo" | "final" | ("fim", k)
      falando: nome de quem fala (recebe um brilho) ou None.
    """
    r = ajustar_aspecto(rect)
    W, H = r.w, r.h
    if W < 60 or H < 60:
        return
    N = len(NIVEIS)
    g = geometria(W, H)
    ox, oy = r.x, r.y
    fim = isinstance(local, tuple)                    # ("fim", k): John em apuros
    tema = "amanhecer" if local == "final" else ("noite" if local == "noite" else "entardecer")
    na_agua = fim or local == "fundo" or isinstance(local, int)

    s.set_clip(r)
    s.blit(cena_estatica(W, H, tema), (ox, oy))

    # ondas
    pts = [(ox + W * i / 20.0, oy + g["yh"] + math.sin(t * 2 + i * 0.8) * 0.004 * H) for i in range(21)]
    pygame.draw.lines(s, (140, 215, 235), False, pts, max(1, int(H * 0.004)))

    # fumaça
    cx_, cy_ = g["chamine"]
    for i in range(4):
        fase = (t * 0.25 + i / 4.0) % 1.0
        brilho(s, (ox + cx_ + math.sin(t + i * 2) * 0.01 * H + fase * 0.03 * H, oy + cy_ - fase * 0.09 * H),
               0.02 * H * (1 + fase * 1.5), (210, 210, 220), int(80 * (1 - fase)))

    # janela acesa (Margaret espera aqui enquanto John mergulha)
    jr = g["janela"].move(ox, oy)
    forte = falando == MARGARET
    brilho(s, jr.center, jr.w * (1.6 + 0.1 * math.sin(t * 3)), (255, 200, 100), 150 if forte else 90)
    pygame.draw.rect(s, (255, 214, 120), jr)
    if na_agua:
        circ(s, (112, 62, 40), jr.centerx, jr.y + jr.h * 0.50, jr.h * 0.28)
        circ(s, (242, 204, 172), jr.centerx, jr.y + jr.h * 0.52, jr.h * 0.20)
        pygame.draw.rect(s, (200, 84, 108), R(jr.centerx - jr.h * 0.28, jr.y + jr.h * 0.72, jr.h * 0.56, jr.h * 0.28))
    pygame.draw.rect(s, (84, 52, 32), jr, max(1, int(H * 0.005)))

    # peixes
    cores = [(240, 160, 60), (120, 200, 230), (230, 100, 120), (200, 220, 120)]
    for i in range(6):
        sentido = 1 if i % 2 == 0 else -1
        fx = ((t * (0.03 + 0.01 * i) * sentido + i * 0.37) % 1.2) - 0.1
        fx_px = ox + W * fx
        fy_px = oy + H * (0.38 + 0.08 * i) + math.sin(t * 2 + i) * 0.01 * H
        c = cores[i % 4]
        pygame.draw.ellipse(s, c, R(fx_px - 0.03 * H, fy_px - 0.015 * H, 0.06 * H, 0.03 * H))
        pygame.draw.polygon(s, c, [(fx_px - sentido * 0.025 * H, fy_px),
                                   (fx_px - sentido * 0.05 * H, fy_px - 0.02 * H),
                                   (fx_px - sentido * 0.05 * H, fy_px + 0.02 * H)])

    # algas
    for fx in (0.10, 0.24, 0.40, 0.52, 0.60):
        bx, by = ox + W * fx, oy + g["leito"] + 0.005 * H
        alga = [(bx + math.sin(t * 1.5 + fx * 10 + j * 0.7) * 0.012 * H * j / 4.0, by - j * 0.03 * H)
                for j in range(5)]
        pygame.draw.lines(s, (30, 120, 80), False, alga, max(2, int(H * 0.008)))

    # baú no fundo do mar
    if na_agua:
        desenhar_bau(s, ox + 0.90 * W, oy + 0.925 * H, 0.09 * H, local == "fundo", t)

    # ------------------------------------------------ personagens
    e = 0.125 * H
    if na_agua:
        if local == "fundo":
            dx_, dy_ = ox + 0.78 * W, oy + 0.80 * H + math.sin(t * 1.3) * 0.008 * H
        else:
            k = local[1] if fim else local
            frac = k / float(max(1, N - 1))
            y0, y1 = g["yh"] + 0.09 * H, 0.80 * H
            dx_ = ox + 0.74 * W + math.sin(t * 0.8) * 0.01 * H
            dy_ = oy + y0 + (y1 - y0) * frac + math.sin(t * 1.3) * 0.01 * H
        if fim:      # apuros: água escurecida, sem lanterna, luz de alarme
            ov = pygame.Surface((W, H - g["yh"]), pygame.SRCALPHA)
            ov.fill((0, 0, 10, 140))
            s.blit(ov, (ox, oy + g["yh"]))
        # mangueira de ar
        px, py = ox + g["pier_end"], oy + g["ytop"]
        ax, ay = dx_ - 0.10 * e, dy_ - 0.30 * e
        mang = []
        for i in range(16):
            f = i / 15.0
            mang.append((px + (ax - px) * f + math.sin(t * 1.2 + f * 5) * 0.012 * H * math.sin(f * math.pi),
                         py + (ay - py) * f + math.sin(f * math.pi) * 0.05 * H))
        pygame.draw.lines(s, (26, 28, 34), False, mang, max(2, int(0.008 * H)))
        if fim:
            brilho(s, (dx_, dy_), 0.10 * H, (255, 60, 60), 60 + int(40 * math.sin(t * 8)))
        else:
            brilho(s, (dx_ + 0.04 * H, dy_), 0.17 * H, (255, 244, 190), 60)
            for i in range(5):
                fase = (t * 0.6 + i / 5.0) % 1.0
                bx = dx_ + 0.03 * H + math.sin(t * 2 + i) * 0.015 * H
                by = dy_ - 0.12 * H - fase * 0.25 * H
                if by > oy + g["yh"]:
                    circ(s, (180, 230, 245), bx, by, 0.007 * H * (0.6 + fase * 0.8), 1)
        if falando == JOHN:
            brilho(s, (dx_, dy_), 0.12 * H, (255, 240, 160), 80)
        desenhar_mergulhador(s, dx_, dy_, e, t, True)

    elif local in ("cais", "noite"):
        jx = ox + g["pier_end"] - 0.08 * H
        mx = ox + g["hx"] + g["hw"] + 0.07 * H
        if falando == JOHN:
            brilho(s, (jx, oy + g["ytop"] - 0.06 * H), 0.12 * H, (255, 240, 160), 80)
        if falando == MARGARET:
            brilho(s, (mx, oy + g["ytop"] - 0.06 * H), 0.12 * H, (255, 200, 200), 80)
        desenhar_mergulhador(s, jx, oy + g["ytop"] - 0.52 * e, e, t, False)
        desenhar_margaret(s, mx, oy + g["ytop"], 0.115 * H, t, falando == MARGARET)

    elif local == "final":
        mx = ox + g["hx"] + g["hw"] + 0.06 * H
        jx = mx + 0.10 * H
        bx = min(jx + 0.11 * H, ox + g["pier_end"] - 0.045 * H)
        if falando == JOHN:
            brilho(s, (jx, oy + g["ytop"] - 0.06 * H), 0.12 * H, (255, 240, 160), 80)
        if falando == MARGARET:
            brilho(s, (mx, oy + g["ytop"] - 0.06 * H), 0.12 * H, (255, 200, 200), 80)
        desenhar_bau(s, bx, oy + g["ytop"], 0.08 * H, True, t)
        desenhar_mergulhador(s, jx, oy + g["ytop"] - 0.52 * e, e, t, False)
        desenhar_margaret(s, mx, oy + g["ytop"], 0.115 * H, t, True)

    # etiqueta de profundidade (canto inferior esquerdo, só dentro d'água)
    if na_agua:
        k = local[1] if fim else (N - 1 if local == "fundo" else local)
        pill = R(ox + W * 0.02, oy + H * 0.915, W * 0.50, H * 0.07)
        rrect(s, (8, 14, 30), pill, pill.h * 0.3)
        rrect(s, (80, 180, 210), pill, pill.h * 0.3, 2)
        texto_ajustado(s, "PROFUNDIDADE: %s m" % NIVEIS[k]["profundidade"],
                       R(pill.x + pill.h * 0.3, pill.y + pill.h * 0.1, pill.w - pill.h * 0.6, pill.h * 0.8),
                       (170, 230, 245), pill.h * 0.6, 8)

    pygame.draw.rect(s, (70, 150, 180), r, max(2, int(H * 0.008)))
    s.set_clip(None)


# =============================================================================
# 6) TECLADOS VIRTUAIS
#    Cada tecla: (rótulo, ação, largura relativa, estilo)
# =============================================================================
def _tecla(c):
    return (c, ("char", c), 1, "tecla")


LINHAS_NUM = [
    [_tecla("1"), _tecla("2"), _tecla("3")],
    [_tecla("4"), _tecla("5"), _tecla("6")],
    [_tecla("7"), _tecla("8"), _tecla("9")],
    [("LIMPAR", ("limpar",), 1, "apagar"), _tecla("0"), ("DEL", ("del",), 1, "apagar")],
]

LINHAS_TEXTO = [
    [_tecla(c) for c in "1234567890"],
    [_tecla(c) for c in "QWERTYUIOP"],
    [_tecla(c) for c in "ASDFGHJKL"],
    [_tecla(c) for c in "ZXCVBNM"] + [("DEL", ("del",), 1.5, "apagar")],
    [("ESPAÇO", ("char", " "), 6, "tecla"), ("LIMPAR", ("limpar",), 3, "apagar")],
]


def construir_teclado(rect, linhas, gap):
    """Distribui as teclas dentro de rect, centralizando cada linha."""
    n_lin = len(linhas)
    max_unid = max(sum(t[2] for t in l) for l in linhas)
    kw = (rect.w - gap * (max_unid - 1)) / max_unid
    kh = (rect.h - gap * (n_lin - 1)) / n_lin
    kh = min(kh, kw * 1.7)
    y = rect.y + (rect.h - (kh * n_lin + gap * (n_lin - 1))) / 2
    botoes = []
    for linha in linhas:
        larguras = [kw * t[2] + gap * (t[2] - 1) for t in linha]
        total = sum(larguras) + gap * (len(linha) - 1)
        x = rect.centerx - total / 2
        for t, lg in zip(linha, larguras):
            botoes.append({"rect": R(x, y, lg, kh), "label": t[0], "acao": t[1], "estilo": t[3]})
            x += lg + gap
        y += kh + gap
    return botoes


# =============================================================================
# 7) ÁUDIO SINTETIZADO (sem arquivos): efeitos + trilha sonora ambiente
#    Tudo é calculado com math.sin e convertido para pygame.mixer.Sound.
#    A trilha (loop de 8 s) é gerada em uma thread, sem travar o início.
# =============================================================================
AUDIO_FS = 22050


def empacotar(amostras, fs_base, repetir=False):
    """Converte amostras (-1..1) em pygame.mixer.Sound, no formato real do mixer."""
    freq, _fmt, canais = pygame.mixer.get_init()
    n = len(amostras)
    razao = freq / float(fs_base)
    m = int(n * razao)
    dados = array.array("h")
    for j in range(m):
        pos = j / razao
        i = int(pos)
        fr = pos - i
        a = amostras[i]
        b = amostras[i + 1] if i + 1 < n else (amostras[0] if repetir else a)
        v = a + (b - a) * fr
        v = 1.0 if v > 1.0 else (-1.0 if v < -1.0 else v)
        iv = int(v * 32000)
        for _ in range(canais):
            dados.append(iv)
    return pygame.mixer.Sound(buffer=dados.tobytes())


def _tom(freq, dur, vol=0.5, decai=6.0, harm=(1.0,), ataque=0.004, fs=AUDIO_FS, freq_fim=None):
    n = int(fs * dur)
    out = [0.0] * n
    fase = 0.0
    for i in range(n):
        t = i / float(fs)
        f = freq if freq_fim is None else freq + (freq_fim - freq) * (t / dur)
        fase += 2 * math.pi * f / fs
        env = min(1.0, t / ataque) * math.exp(-decai * t)
        v = 0.0
        for h, a in enumerate(harm, 1):
            v += a * math.sin(fase * h)
        out[i] = v * env * vol
    return out


def _misturar(partes, dur, fs=AUDIO_FS):
    n = int(fs * dur)
    buf = [0.0] * n
    for off, sm in partes:
        ini = int(off * fs)
        for i, v in enumerate(sm):
            if ini + i >= n:
                break
            buf[ini + i] += v
    return buf


def _normalizar(buf, pico=0.8):
    m = max(max(buf), -min(buf)) or 1.0
    k = pico / m
    return [x * k for x in buf]


def _ruido(dur, vol, decai, suave=0.25, fs=AUDIO_FS):
    rng = random.Random(3)
    n = int(fs * dur)
    out, y = [], 0.0
    for i in range(n):
        y += suave * (rng.uniform(-1, 1) - y)
        out.append(y * vol * math.exp(-decai * i / float(fs)))
    return out


def _buzina(fs=AUDIO_FS):
    dur = 0.45
    n = int(fs * dur)
    out, fase = [], 0.0
    for i in range(n):
        t = i / float(fs)
        fase += (170 - 100 * (t / dur)) / fs
        ciclo = fase % 1.0
        v = 0.6 * (2 * ciclo - 1) + 0.4 * (1 if ciclo < 0.5 else -1)
        out.append(v * 0.35 * min(1.0, t / 0.01) * (1 - t / dur))
    return out


def gerar_sfx():
    """Efeitos sonoros curtos (rápidos de gerar)."""
    fs = AUDIO_FS
    sfx = {}

    def som(am):
        return empacotar(am, fs)

    sfx["clique"] = som(_tom(1100, 0.04, 0.45, 60))
    sfx["blip"] = som(_tom(660, 0.07, 0.30, 28, (1.0, 0.3)))
    sfx["tick"] = som(_tom(1500, 0.06, 0.45, 45))
    sfx["acerto"] = som(_normalizar(_misturar(
        [(i * 0.09, _tom(f, 0.45, 0.35, 7, (1.0, 0.3)))
         for i, f in enumerate((523.25, 659.25, 783.99, 1046.5))], 0.9), 0.7))
    sfx["erro"] = som(_buzina())
    sfx["splash"] = som(_ruido(0.7, 0.6, 5.0))
    partes = [(i * 0.4, _tom(f, 1.0, 0.3, 2.5, (1.0, 0.4, 0.2)))
              for i, f in enumerate((440.0, 349.23, 293.66, 220.0))]
    partes.append((1.6, _tom(110.0, 1.6, 0.4, 1.6, (1.0, 0.5))))
    sfx["gameover"] = som(_normalizar(_misturar(partes, 3.2), 0.7))
    partes = [(o, _tom(f, 0.4, 0.3, 6, (1.0, 0.3)))
              for o, f in ((0, 523.25), (0.15, 659.25), (0.30, 783.99),
                           (0.45, 1046.5), (0.75, 783.99), (0.90, 1046.5))]
    for f in (523.25, 659.25, 783.99, 1046.5):
        partes.append((1.2, _tom(f, 1.6, 0.2, 2.2, (1.0, 0.3))))
    sfx["vitoria"] = som(_normalizar(_misturar(partes, 2.9), 0.75))
    return sfx


def gerar_batimento():
    """Loop de 1 s com dois batimentos graves (tensão no fim do tempo)."""
    fs = AUDIO_FS
    n = fs
    out = [0.0] * n
    for off, ganho in ((0.0, 0.9), (0.26, 0.65)):
        ini = int(off * fs)
        for i in range(int(0.5 * fs)):
            if ini + i < n:
                out[ini + i] += math.sin(2 * math.pi * 60 * i / fs) * math.exp(-14 * i / float(fs)) * ganho
    return empacotar(out, fs, True)


def sintetizar_musica():
    """
    Trilha ambiente submarina: acordes suaves (Am - F - C - G) + sinos
    pentatônicos esparsos. Loop de 8 s sem emendas (frequências com número
    inteiro de ciclos e cauda dos sinos 'dando a volta').
    """
    fs, T = 11025, 8.0
    N = int(fs * T)
    buf = [0.0] * N
    dois_pi = 2 * math.pi

    def inteira(f):                       # nº inteiro de ciclos em T segundos
        return round(f * T) / T

    acordes = [
        ([220.00, 261.63, 329.63], 110.00),     # Am
        ([174.61, 220.00, 261.63], 87.31),      # F
        ([196.00, 261.63, 329.63], 130.81),     # C
        ([196.00, 246.94, 293.66], 98.00),      # G
    ]
    L = T / 4.0
    n_jan = int(2 * L * fs)
    for c, (notas, baixo) in enumerate(acordes):
        centro = (c + 0.5) * L
        vozes = []
        for f in notas:
            vozes.append((inteira(f), 0.10))
            vozes.append((inteira(f * 1.004), 0.05))     # leve "coro"
        vozes.append((inteira(baixo), 0.30))
        ini = int((centro - L) * fs)
        for k in range(n_jan):
            i = (ini + k) % N
            t = i / float(fs)
            d = k / float(fs) - L
            w = 0.5 * (1 + math.cos(math.pi * d / L))    # janela de Hann (soma 1 entre vizinhos)
            v = 0.0
            for f, a in vozes:
                v += a * math.sin(dois_pi * f * t)
            buf[i] += v * w

    sinos = [(0.5, 659.25), (1.5, 523.25), (2.5, 783.99), (3.0, 659.25),
             (4.5, 880.00), (5.5, 659.25), (6.5, 523.25), (7.0, 440.00)]
    for inicio, f in sinos:
        ini = int(inicio * fs)
        for n in range(int(1.5 * fs)):
            t = n / float(fs)
            env = math.exp(-2.8 * t) * min(1.0, t * 200)
            v = 0.12 * (math.sin(dois_pi * f * t) + 0.3 * math.sin(dois_pi * f * 2.01 * t))
            buf[(ini + n) % N] += v * env

    return empacotar(_normalizar(buf, 0.55), fs, True)


class Audio:
    """Gerencia som: efeitos, trilha e mudo. Se não houver áudio, tudo vira no-op."""

    def __init__(self):
        self.ok = False
        self.ligado = True
        self.sfx = {}
        self.musica = None
        self.tensao = None
        self.canal_musica = None
        self.canal_tensao = None
        self._quer_musica = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(AUDIO_FS, -16, 1, 512)
            info = pygame.mixer.get_init()
            if not info or info[1] != -16:
                return
            pygame.mixer.set_num_channels(12)
            pygame.mixer.set_reserved(2)           # canais 0 e 1 = trilha e tensão
            self.canal_musica = pygame.mixer.Channel(0)
            self.canal_tensao = pygame.mixer.Channel(1)
            self.sfx = gerar_sfx()
            self.tensao = gerar_batimento()
            self.ok = True
            threading.Thread(target=self._gerar_musica, daemon=True).start()
        except Exception:
            self.ok = False

    def _gerar_musica(self):
        try:
            self.musica = sintetizar_musica()
        except Exception:
            self.musica = None

    def tocar(self, nome):
        if self.ok and self.ligado and nome in self.sfx:
            self.sfx[nome].play()

    def alternar(self):
        self.ligado = not self.ligado

    def atualizar_musica(self, desejada):
        """Liga/desliga a trilha só quando o estado muda (com fade ao parar)."""
        if not self.ok or self.musica is None:
            return
        quer = bool(desejada and self.ligado)
        ocupado = self.canal_musica.get_busy()
        if quer and (self._quer_musica is not True or not ocupado):
            self.canal_musica.stop()
            self.musica.set_volume(0.45)
            self.canal_musica.play(self.musica, loops=-1)
        elif not quer and self._quer_musica is not False and ocupado:
            self.canal_musica.fadeout(700)
        self._quer_musica = quer

    def atualizar_tensao(self, desejada):
        if not self.ok or self.tensao is None:
            return
        quer = bool(desejada and self.ligado)
        ocupado = self.canal_tensao.get_busy()
        if quer and not ocupado:
            self.tensao.set_volume(0.7)
            self.canal_tensao.play(self.tensao, loops=-1)
        elif not quer and ocupado:
            self.canal_tensao.stop()


# =============================================================================
# 8) CLASSE PRINCIPAL DO JOGO
# =============================================================================
class Jogo:
    def __init__(self):
        try:
            pygame.mixer.pre_init(AUDIO_FS, -16, 1, 512)
        except Exception:
            pass
        pygame.init()
        pygame.display.set_caption(TITULO_JOGO)
        self.tela = self.criar_janela()
        self.relogio = pygame.time.Clock()
        self.audio = Audio()

        self.estado = "menu"        # "menu" | "historia" | "jogo" | "vitoria" | "fim"
        self.nivel = 0
        self.perg = None            # pergunta atual (dicionário do banco do nível)
        self.usadas = {}            # nível -> índices das perguntas já sorteadas
        self.tempo = 0.0            # segundos restantes
        self.tempo_total = 1.0
        self.ult_seg = None
        self.finais_vistos = set()  # finais alternativos descobertos (nesta sessão)
        self.entrada = ""
        self.fb = None              # feedback: {"tipo","t0","opcao"}
        self.dialogo = None
        self.botoes = []
        self.flash = None
        self.fundo = None
        self.fundo_tam = None

        self.bolhas = [{"x": random.random(), "y": random.random(),
                        "vy": random.uniform(0.03, 0.10), "fase": random.uniform(0, 6.28),
                        "r": random.uniform(0.003, 0.008)} for _ in range(35)]
        cores = [(250, 210, 80), (255, 240, 170), (240, 180, 50), (130, 220, 240), (255, 255, 255)]
        self.brilhos = [{"x": random.random(), "y": random.random(),
                         "vy": random.uniform(0.10, 0.30), "fase": random.uniform(0, 6.28),
                         "cor": random.choice(cores)} for _ in range(60)]

    @staticmethod
    def criar_janela():
        if EM_ANDROID:
            try:
                return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            except Exception:
                pass
        return pygame.display.set_mode((960, 640), pygame.RESIZABLE)

    def rodar(self):
        while True:
            dt = min(self.relogio.tick(FPS) / 1000.0, 0.1)   # limita saltos (app em segundo plano)
            self.tela = pygame.display.get_surface()
            for ev in pygame.event.get():
                self.tratar_evento(ev)
            self.atualizar(dt)
            self.desenhar()
            pygame.display.flip()

    # ------------------------------------------------------------------ eventos
    def tratar_evento(self, ev):
        if ev.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        elif ev.type == pygame.VIDEORESIZE and not hasattr(pygame, "WINDOWRESIZED"):
            self.tela = pygame.display.set_mode((ev.w, ev.h), pygame.RESIZABLE)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.clique(ev.pos)
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                if self.estado == "menu":
                    pygame.quit()
                    sys.exit()
                self.estado = "menu"
            elif ev.key == pygame.K_m and self.estado != "jogo":
                self.audio.alternar()
            elif self.estado == "historia":
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self.executar(("avancar",))
            elif self.estado == "jogo":
                modo = self.perg["modo"]
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.executar(("confirmar",))
                elif ev.key == pygame.K_BACKSPACE:
                    self.executar(("del",))
                elif modo != "escolha" and ev.unicode and ev.unicode.isprintable():
                    c = ev.unicode.upper()
                    if modo == "num" and not c.isdigit():
                        return
                    self.executar(("char", c))

    def clique(self, pos):
        for b in self.botoes:
            if b["rect"].collidepoint(pos):
                self.flash = (b["acao"], pygame.time.get_ticks())
                self.executar(b["acao"])
                break

    def executar(self, acao):
        nome = acao[0]
        if nome == "som":
            self.audio.alternar()
            return
        if nome == "jogar":
            self.novo_jogo(True)
            return
        if nome == "recomecar":
            self.novo_jogo(False)
            return
        if nome == "menu":
            self.estado = "menu"
            return
        if nome == "avancar":
            self.avancar_dialogo()
            return
        if self.estado != "jogo" or self.fb:
            return
        if nome in ("char", "del", "limpar"):
            self.audio.tocar("clique")
        if nome == "char":
            if len(self.entrada) < MAX_CARACTERES:
                self.entrada += acao[1]
        elif nome == "del":
            self.entrada = self.entrada[:-1]
        elif nome == "limpar":
            self.entrada = ""
        elif nome == "confirmar":
            if self.entrada.strip():
                self.verificar(None)
        elif nome == "opcao":
            self.verificar(acao[1])

    # ------------------------------------------------------------ fluxo do jogo
    def novo_jogo(self, com_intro=True):
        self.nivel, self.entrada, self.fb = 0, "", None
        self.usadas = {}
        self.definir_pergunta(0)
        self.audio.tocar("splash")
        self.iniciar_dialogo((INTRO if com_intro else []) + NIVEIS[0]["cena"], "jogo")

    def definir_pergunta(self, k):
        """Sorteia uma pergunta do banco do nível k, evitando repetir as já vistas."""
        pool = NIVEIS[k]["perguntas"]
        usadas = self.usadas.setdefault(k, [])
        livres = [i for i in range(len(pool)) if i not in usadas]
        if not livres:                              # todas já vistas: recomeça o ciclo
            ultima = usadas[-1] if usadas else -1
            livres = [i for i in range(len(pool)) if i != ultima] or [0]
            del usadas[:]
            if ultima >= 0:
                usadas.append(ultima)
        i = random.choice(livres)
        usadas.append(i)
        self.perg = pool[i]
        self.tempo_total = float(self.perg.get("tempo", NIVEIS[k]["tempo"]))
        self.tempo = self.tempo_total
        self.ult_seg = None

    def iniciar_dialogo(self, linhas, destino):
        if not linhas:
            self.estado = destino
            return
        self.dialogo = {"linhas": linhas, "idx": 0, "destino": destino,
                        "t0": pygame.time.get_ticks(), "local": self.nivel}
        self.estado = "historia"

    def avancar_dialogo(self):
        d = self.dialogo
        if self.estado != "historia" or not d:
            return
        agora = pygame.time.get_ticks()
        texto = d["linhas"][d["idx"]][1]
        if (agora - d["t0"]) * 0.001 * VELOCIDADE_TEXTO < len(texto):
            d["t0"] = agora - 10 ** 6          # 1º toque: mostra a fala inteira
            return
        self.audio.tocar("blip")
        d["idx"] += 1
        d["t0"] = agora
        if d["idx"] >= len(d["linhas"]):
            self.estado = d["destino"]
            self.entrada, self.fb = "", None
            if self.estado == "vitoria":
                self.audio.tocar("vitoria")

    def verificar(self, indice_opcao):
        p = self.perg
        if p["modo"] == "escolha":
            correto = (indice_opcao == p["correta"])
        else:
            aceitas = p["resposta"]
            if not isinstance(aceitas, (list, tuple)):
                aceitas = [aceitas]
            correto = normaliza(self.entrada) in [normaliza(a) for a in aceitas]
        self.fb = {"tipo": "ok" if correto else "erro",
                   "t0": pygame.time.get_ticks(), "opcao": indice_opcao}
        self.audio.tocar("acerto" if correto else "erro")

    def linhas_recuo(self, antigo, novo):
        """Diálogo curto quando o jogador erra e John volta um nível."""
        if novo < antigo:
            a = (NARRADOR, "A trava emperrou e uma corrente de água empurrou John para "
                           "cima, até %s m de profundidade." % NIVEIS[novo]["profundidade"])
        else:
            a = (NARRADOR, "A trava não cedeu. John respira fundo e examina o mecanismo "
                           "outra vez.")
        return [a, random.choice(RECUO_FALAS)]

    def acabou_tempo(self):
        """Tempo esgotado: mostra o final alternativo do nível atual."""
        self.finais_vistos.add(self.nivel)
        self.fb, self.entrada = None, ""
        self.audio.tocar("gameover")
        self.iniciar_dialogo(NIVEIS[self.nivel]["fim"]["linhas"], "fim")

    # --------------------------------------------------------------- atualização
    def atualizar(self, dt):
        # Resultado da resposta (depois da animação)
        if self.fb:
            dur = DURACAO_ACERTO_MS if self.fb["tipo"] == "ok" else DURACAO_ERRO_MS
            if pygame.time.get_ticks() - self.fb["t0"] >= dur:
                ok = self.fb["tipo"] == "ok"
                self.fb, self.entrada = None, ""
                if ok:
                    if self.nivel >= len(NIVEIS) - 1:
                        self.iniciar_dialogo(EPILOGO, "vitoria")
                    else:
                        self.nivel += 1
                        self.definir_pergunta(self.nivel)
                        self.iniciar_dialogo(NIVEIS[self.nivel]["cena"], "jogo")
                else:                                   # ERROU: volta um nível, pergunta nova
                    antigo = self.nivel
                    self.nivel = max(0, self.nivel - 1)
                    self.definir_pergunta(self.nivel)
                    self.iniciar_dialogo(self.linhas_recuo(antigo, self.nivel), "jogo")

        # Cronômetro (só corre enquanto o jogador está respondendo)
        if self.estado == "jogo" and not self.fb:
            self.tempo -= dt
            seg = int(math.ceil(max(0.0, self.tempo)))
            if 0 < seg <= SEGUNDOS_ALERTA and seg != self.ult_seg:
                self.audio.tocar("tick")
            self.ult_seg = seg
            if self.tempo <= 0:
                self.tempo = 0.0
                self.acabou_tempo()

        # Áudio: trilha e batimentos de tensão
        fim_dialogo = (self.estado == "historia" and self.dialogo is not None
                       and self.dialogo["destino"] == "fim")
        self.audio.atualizar_musica(self.estado in ("menu", "historia", "jogo") and not fim_dialogo)
        self.audio.atualizar_tensao(self.estado == "jogo" and not self.fb
                                    and 0 < self.tempo <= SEGUNDOS_ALERTA)

        for b in self.bolhas:
            b["y"] -= b["vy"] * dt
            if b["y"] < -0.05:
                b["y"], b["x"] = 1.05, random.random()
        for c in self.brilhos:
            c["y"] += c["vy"] * dt
            if c["y"] > 1.05:
                c["y"], c["x"] = -0.05, random.random()

    # ------------------------------------------------------------------ desenho
    def desenhar(self):
        s = self.tela
        w, h = s.get_size()
        self.desenhar_fundo(s, w, h)
        if self.estado == "menu":
            self.desenhar_menu(s, w, h)
        elif self.estado == "historia":
            self.desenhar_historia(s, w, h)
        elif self.estado == "jogo":
            self.desenhar_jogo(s, w, h)
        elif self.estado == "fim":
            self.desenhar_fim(s, w, h)
        else:
            self.desenhar_vitoria(s, w, h)
        # botão de som (canto superior direito, em todas as telas)
        if self.audio.ok:
            sz = max(26, int(0.06 * min(w, h)))
            ic = R(w - sz - 0.012 * min(w, h), 0.012 * min(w, h), sz, sz)
            self.botoes.insert(0, {"rect": ic, "label": "", "acao": ("som",), "estilo": None})
            self.desenhar_icone_som(s, ic)

    def desenhar_icone_som(self, s, ic):
        ligado = self.audio.ligado
        cx, cy, r = ic.centerx, ic.centery, ic.w // 2
        cor = (230, 240, 245)
        circ(s, (6, 16, 34), cx, cy, r)
        circ(s, (90, 170, 200) if ligado else (170, 80, 90), cx, cy, r, 2)
        u = ic.w / 10.0
        pygame.draw.rect(s, cor, R(cx - 3.2 * u, cy - 1.2 * u, 1.6 * u, 2.4 * u))
        pygame.draw.polygon(s, cor, [(cx - 1.6 * u, cy - 1.2 * u), (cx + 0.4 * u, cy - 3.0 * u),
                                     (cx + 0.4 * u, cy + 3.0 * u), (cx - 1.6 * u, cy + 1.2 * u)])
        lw = max(1, int(0.35 * u))
        if ligado:
            pygame.draw.arc(s, cor, R(cx - 1.0 * u, cy - 2.0 * u, 4.0 * u, 4.0 * u), -0.9, 0.9, lw)
            pygame.draw.arc(s, cor, R(cx - 1.8 * u, cy - 3.2 * u, 5.6 * u, 6.4 * u), -0.9, 0.9, lw)
        else:
            pygame.draw.line(s, (240, 90, 100), (cx + 1.2 * u, cy - 1.8 * u), (cx + 3.8 * u, cy + 1.8 * u), lw)
            pygame.draw.line(s, (240, 90, 100), (cx + 1.2 * u, cy + 1.8 * u), (cx + 3.8 * u, cy - 1.8 * u), lw)

    def desenhar_fundo(self, s, w, h):
        """Fundo azul-marinho profundo (cache): degradê + ondas sutis + vinheta."""
        if self.fundo_tam != (w, h):
            f = pygame.Surface((w, h))
            for y in range(h):
                pygame.draw.line(f, lerp_cor((6, 22, 48), (2, 6, 18), y / max(1, h)), (0, y), (w, y))
            passo_x = max(4, w // 40)
            for fila in range(1, 14):
                yy = h * fila / 14.0
                pts = [(x, yy + math.sin(x / (w / 8.0) + fila) * h * 0.006)
                       for x in range(0, w + 1, passo_x)]
                pygame.draw.lines(f, (10, 32, 60), False, pts, 1)
            v = pygame.Surface((w, h), pygame.SRCALPHA)
            passos = 24
            esp = max(2, int(min(w, h) * 0.35 / passos))
            for i in range(passos):
                a = int(210 * (1 - i / passos) ** 2)
                pygame.draw.rect(v, (0, 0, 0, a), (i * esp, i * esp, w - 2 * i * esp, h - 2 * i * esp), esp)
            f.blit(v, (0, 0))
            self.fundo, self.fundo_tam = f, (w, h)
        s.blit(self.fundo, (0, 0))

    def desenhar_bolhas(self, s, w, h, t):
        m = min(w, h)
        for b in self.bolhas:
            x = b["x"] * w + math.sin(t + b["fase"]) * 0.01 * m
            r = max(1, int(b["r"] * m))
            circ(s, (90, 170, 200), x, b["y"] * h, r, 1 if r > 2 else 0)

    def desenhar_botao(self, s, b, agora, cor_fb=None):
        if not b.get("estilo"):
            return
        fundo, borda, txt = ESTILOS[b["estilo"]]
        if cor_fb:
            fundo = cor_fb
        pressionado = self.flash and self.flash[0] == b["acao"] and agora - self.flash[1] < 140
        if pressionado:
            fundo = tuple(min(255, c + 45) for c in fundo)
        rect = b["rect"]
        raio = min(rect.w, rect.h) * 0.2
        sd = max(2, int(rect.h * 0.07))
        if pressionado:
            rect = rect.move(0, sd // 2)
        else:
            rrect(s, (0, 0, 0), rect.move(0, sd), raio)
        rrect(s, fundo, rect, raio)
        rrect(s, borda, rect, raio, max(2, int(rect.h * 0.04)))
        pad = rect.h * 0.12
        area = R(rect.x + pad, rect.y + pad * 0.6, rect.w - 2 * pad, rect.h - pad * 1.2)
        fator = 0.38 if b["estilo"] == "opcao" else 0.5
        texto_ajustado(s, b["label"], area, txt, rect.h * fator, 9)

    # -------------------------------------------------------------------- MENU
    def desenhar_menu(self, s, w, h):
        t = pygame.time.get_ticks() / 1000.0
        self.desenhar_bolhas(s, w, h, t)
        texto_ajustado(s, TITULO_JOGO, R(0.05 * w, 0.04 * h, 0.9 * w, 0.14 * h),
                       OURO, 0.13 * h, 14, sombra=(0, 0, 0))
        texto_ajustado(s, SUBTITULO_JOGO, R(0.05 * w, 0.18 * h, 0.9 * w, 0.055 * h),
                       (170, 205, 220), 0.04 * h, 10, negrito=False)
        desenhar_cena(s, R(0.04 * w, 0.25 * h, 0.92 * w, 0.46 * h), "cais", None, t)

        bw = min(0.7 * w, 0.6 * h)
        bh = min(0.12 * h, bw * 0.3)
        pulso = 1 + 0.03 * math.sin(t * 3)
        rect = R(w / 2 - bw * pulso / 2, 0.79 * h - bh * pulso / 2, bw * pulso, bh * pulso)
        self.botoes = [{"rect": rect, "label": "JOGAR", "acao": ("jogar",), "estilo": "jogar"}]
        self.desenhar_botao(s, self.botoes[0], pygame.time.get_ticks())
        texto_ajustado(s, "Cada pergunta tem tempo limite.\nErrou? John volta um nível.",
                       R(0.05 * w, 0.89 * h, 0.9 * w, 0.09 * h),
                       (120, 150, 170), 0.032 * h, 9, negrito=False)

    # ---------------------------------------------------------------- HISTÓRIA
    def layout_historia(self, w, h):
        if h >= w * 1.05:       # celular em pé: ilustração em cima, fala embaixo
            return (R(0.04 * w, 0.015 * h, 0.92 * w, 0.56 * h),
                    R(0.04 * w, 0.585 * h, 0.92 * w, 0.28 * h),
                    R(0.15 * w, 0.88 * h, 0.70 * w, 0.095 * h))
        return (R(0.03 * w, 0.04 * h, 0.55 * w, 0.92 * h),           # PC / deitado
                R(0.61 * w, 0.09 * h, 0.36 * w, 0.63 * h),
                R(0.61 * w, 0.78 * h, 0.36 * w, 0.16 * h))

    def desenhar_historia(self, s, w, h):
        agora = pygame.time.get_ticks()
        t = agora / 1000.0
        m = min(w, h)
        d = self.dialogo
        linha = d["linhas"][d["idx"]]
        quem, texto = linha[0], linha[1]
        local = linha[2] if len(linha) > 2 else d["local"]
        cena, caixa, botao = self.layout_historia(w, h)

        desenhar_cena(s, cena, local, quem, t)

        cor = COR_PERSONAGEM.get(quem, OURO)
        if d["destino"] == "fim":
            cor = (230, 110, 110)                       # tom de alerta nos finais alternativos
        rrect(s, (0, 0, 0), caixa.move(0, int(0.008 * h)), m * 0.04)
        rrect(s, PAINEL, caixa, m * 0.04)
        rrect(s, cor, caixa, m * 0.04, max(3, int(m * 0.007)))
        pad = caixa.w * 0.04
        r_av = min(caixa.h * 0.12, caixa.w * 0.09)
        cx, cy = caixa.x + pad + r_av, caixa.y + pad + r_av
        desenhar_avatar(s, cx, cy, r_av, quem)
        ind_w = caixa.w * 0.16
        texto_ajustado(s, quem.upper(),
                       R(cx + r_av + pad, cy - r_av, caixa.right - (cx + r_av + pad) - pad - ind_w, 2 * r_av),
                       COR_PERSONAGEM.get(quem, OURO), r_av * 1.2, 9, alinhar="esq")
        texto_ajustado(s, "%d/%d" % (d["idx"] + 1, len(d["linhas"])),
                       R(caixa.right - pad - ind_w, cy - r_av, ind_w, 2 * r_av),
                       CINZA, r_av * 0.9, 8, alinhar="esq", negrito=False)
        ys = cy + r_av + pad * 0.6
        pygame.draw.line(s, cor, (caixa.x + pad, ys), (caixa.right - pad, ys), max(1, int(m * 0.003)))

        chars = int((agora - d["t0"]) * 0.001 * VELOCIDADE_TEXTO)
        area = R(caixa.x + pad, ys + pad * 0.5, caixa.w - 2 * pad, caixa.bottom - ys - pad * 1.5)
        texto_ajustado(s, texto, area, TEXTO, min(caixa.w * 0.075, caixa.h * 0.11), 10,
                       alinhar="esq", negrito=False, revelar=chars)

        ultimo = d["idx"] >= len(d["linhas"]) - 1
        if ultimo:
            rotulo = {"jogo": "RESPONDER", "vitoria": "FINALIZAR"}.get(d["destino"], "CONTINUAR")
        else:
            rotulo = "CONTINUAR"
        self.botoes = [{"rect": botao, "label": rotulo, "acao": ("avancar",), "estilo": "confirmar"},
                       {"rect": caixa, "label": "", "acao": ("avancar",), "estilo": None},
                       {"rect": cena, "label": "", "acao": ("avancar",), "estilo": None}]
        self.desenhar_botao(s, self.botoes[0], agora)

    # -------------------------------------------------------------------- JOGO
    def layout_jogo(self, w, h):
        p = self.perg
        retrato = h >= w * 1.05
        if retrato:
            cab_h = 0.16 * h
            painel = R(0.04 * w, 0.17 * h, 0.92 * w, 0.26 * h)
            inter = R(0.04 * w, 0.45 * h, 0.92 * w, 0.52 * h)
        else:
            cab_h = 0.20 * h
            painel = R(0.03 * w, 0.22 * h, 0.52 * w, 0.74 * h)
            inter = R(0.58 * w, 0.22 * h, 0.39 * w, 0.74 * h)

        gap = max(4, int(0.02 * min(w, h)))
        botoes, caixa = [], None
        if p["modo"] == "escolha":
            ops = p["opcoes"][:4]
            bh = (inter.h - gap * (len(ops) - 1)) / len(ops)
            for i, op in enumerate(ops):
                botoes.append({"rect": R(inter.x, inter.y + i * (bh + gap), inter.w, bh),
                               "label": "%s)  %s" % (chr(65 + i), op),
                               "acao": ("opcao", i), "estilo": "opcao"})
        else:
            lin_h = inter.h * 0.15
            caixa = R(inter.x, inter.y, inter.w * 0.67, lin_h)
            conf = R(caixa.right + gap, inter.y, inter.right - caixa.right - gap, lin_h)
            botoes.append({"rect": conf, "label": "CONFIRMAR",
                           "acao": ("confirmar",), "estilo": "confirmar"})
            kb = R(inter.x, inter.y + lin_h + gap, inter.w, inter.h - lin_h - gap)
            if p["modo"] == "num":
                lg = min(kb.w, kb.h * 0.8)
                kb = R(kb.centerx - lg / 2, kb.y, lg, kb.h)
                linhas = LINHAS_NUM
            else:
                linhas = LINHAS_TEXTO
            botoes += construir_teclado(kb, linhas, gap)
        return {"cab_h": cab_h, "painel": painel, "caixa": caixa, "botoes": botoes}

    def desenhar_jogo(self, s, w, h):
        agora = pygame.time.get_ticks()
        t = agora / 1000.0
        m = min(w, h)
        niv = NIVEIS[self.nivel]
        lay = self.layout_jogo(w, h)
        self.botoes = lay["botoes"]
        painel, caixa, cab_h = lay["painel"], lay["caixa"], lay["cab_h"]

        fb = self.fb
        decorrido = agora - fb["t0"] if fb else 0
        dx = 0
        cor_borda = AZUL_BORDA
        if fb and fb["tipo"] == "erro":
            dx = int(math.sin(decorrido * 0.05) * 0.012 * w * (1 - decorrido / DURACAO_ERRO_MS))
            cor_borda = VERMELHO if int(decorrido / 120) % 2 == 0 else (120, 30, 30)
        elif fb:
            cor_borda = VERDE

        self.desenhar_bolhas(s, w, h, t)
        self.desenhar_cabecalho(s, w, h, cab_h, t, fb)

        p = painel.move(dx, 0)
        rrect(s, (0, 0, 0), p.move(0, int(0.008 * h)), m * 0.04)
        rrect(s, PAINEL, p, m * 0.04)
        rrect(s, cor_borda, p, m * 0.04, max(3, int(m * 0.008)))
        faixa = R(p.x + p.w * 0.04, p.y + p.h * 0.03, p.w * 0.92, p.h * 0.14)
        texto_ajustado(s, niv["titulo"], faixa, OURO, faixa.h * 0.8, 9)
        pygame.draw.line(s, AZUL_BORDA, (p.x + p.w * 0.06, p.y + p.h * 0.19),
                         (p.right - p.w * 0.06, p.y + p.h * 0.19), max(1, int(m * 0.003)))
        area = R(p.x + p.w * 0.06, p.y + p.h * 0.22, p.w * 0.88, p.h * 0.74)
        texto_ajustado(s, self.perg["pergunta"], area, TEXTO, 0.075 * m, 10, negrito=False)

        if caixa:
            c = caixa.move(dx, 0)
            cor_c = cor_borda if fb else (110, 220, 240)
            rrect(s, (4, 10, 22), c, c.h * 0.2)
            rrect(s, cor_c, c, c.h * 0.2, max(2, int(c.h * 0.05)))
            interno = R(c.x + c.h * 0.25, c.y + c.h * 0.1, c.w - c.h * 0.5, c.h * 0.8)
            if self.entrada:
                cursor = "|" if (not fb and int(t * 2) % 2 == 0) else " "
                texto_ajustado(s, self.entrada + cursor, interno, TEXTO, c.h * 0.55, 10, alinhar="esq")
            else:
                texto_ajustado(s, "Digite a resposta", interno, (85, 110, 130), c.h * 0.4, 9,
                               alinhar="esq", negrito=False)

        for b in self.botoes:
            cor_fb = None
            if fb and b["acao"][0] == "opcao" and b["acao"][1] == fb["opcao"]:
                cor_fb = (150, 36, 40) if fb["tipo"] == "erro" else (34, 130, 74)
            self.desenhar_botao(s, b, agora, cor_fb)

        if fb:
            self.desenhar_feedback(s, w, h, p, fb, decorrido)

    def desenhar_cabecalho(self, s, w, h, cab_h, t, fb):
        """Linha 1: nível e profundidade. Linha 2: 7 bolhas de progresso. Linha 3: TEMPO."""
        total = len(NIVEIS)
        niv = NIVEIS[self.nivel]
        texto_ajustado(s, "NÍVEL %d DE %d  -  %s m" % (self.nivel + 1, total, niv["profundidade"]),
                       R(0.05 * w, 0.008 * h, 0.9 * w, cab_h * 0.30),
                       OURO, cab_h * 0.26, 10, sombra=(0, 0, 0))

        esp = 0.9 * w / total
        raio = min(esp * 0.25, cab_h * 0.11)
        cy = cab_h * 0.52
        x0 = w * 0.05 + esp / 2
        pygame.draw.line(s, (30, 60, 90), (x0, cy), (x0 + esp * (total - 1), cy), max(2, int(raio * 0.3)))
        for i in range(total):
            x = x0 + esp * i
            if i < self.nivel or (i == self.nivel and fb and fb["tipo"] == "ok"):
                circ(s, (60, 190, 220), x, cy, raio)
                circ(s, (210, 250, 255), x - raio * 0.3, cy - raio * 0.3, raio * 0.25)
            elif i == self.nivel:
                brilho(s, (x, cy), raio * (2.2 + 0.3 * math.sin(t * 4)), OURO, 110)
                circ(s, OURO, x, cy, raio)
            else:
                circ(s, (12, 24, 44), x, cy, raio)
                circ(s, (70, 100, 130), x, cy, raio, max(2, int(raio * 0.2)))

        # barra de tempo: verde -> amarelo -> vermelho (pisca nos últimos segundos)
        frac = max(0.0, min(1.0, self.tempo / max(0.001, self.tempo_total)))
        barra = R(0.05 * w, cab_h * 0.72, 0.9 * w, cab_h * 0.22)
        if frac > 0.5:
            cor = lerp_cor((240, 200, 60), (70, 200, 110), (frac - 0.5) / 0.5)
        else:
            cor = lerp_cor((220, 60, 60), (240, 200, 60), frac / 0.5)
        alerta = 0 < self.tempo <= SEGUNDOS_ALERTA
        if alerta and int(self.tempo * 3) % 2 == 0:
            cor = (255, 80, 80)
        rrect(s, (4, 10, 22), barra, barra.h * 0.4)
        enchimento = R(barra.x + 2, barra.y + 2, (barra.w - 4) * frac, barra.h - 4)
        if enchimento.w > 4:
            rrect(s, cor, enchimento, barra.h * 0.35)
        rrect(s, (255, 90, 90) if alerta else (110, 150, 175), barra, barra.h * 0.4, 2)
        seg = int(math.ceil(max(0.0, self.tempo)))
        texto_ajustado(s, "TEMPO  %d:%02d" % (seg // 60, seg % 60),
                       R(barra.x, barra.y + barra.h * 0.08, barra.w, barra.h * 0.84),
                       (255, 255, 255), barra.h * 0.8, 8, sombra=(0, 0, 0))

    def desenhar_feedback(self, s, w, h, painel, fb, decorrido):
        m = min(w, h)
        erro = fb["tipo"] == "erro"
        dur = DURACAO_ERRO_MS if erro else DURACAO_ACERTO_MS
        alfa = int(170 * abs(math.sin(decorrido * 0.012))) if erro else int(130 * max(0.0, 1 - decorrido / dur))
        ov = pygame.Surface((w, h), pygame.SRCALPHA)
        cor = VERMELHO if erro else VERDE
        pygame.draw.rect(ov, (cor[0], cor[1], cor[2], alfa), (0, 0, w, h), max(4, int(m * 0.03)))
        s.blit(ov, (0, 0))

        if erro:
            msg = MSG_ERRO_ESCOLHA if self.perg["modo"] == "escolha" else MSG_ERRO
        else:
            msg = MSG_ACERTO
        bw, bh = painel.w * 0.82, max(m * 0.10, 30)
        r = R(painel.centerx - bw / 2, painel.bottom - bh / 2, bw, bh)
        rrect(s, (0, 0, 0), r.move(0, 3), bh * 0.3)
        rrect(s, (150, 30, 34) if erro else (30, 120, 70), r, bh * 0.3)
        rrect(s, (255, 130, 130) if erro else (140, 255, 180), r, bh * 0.3, max(2, int(bh * 0.06)))
        texto_ajustado(s, msg, R(r.x + bh * 0.2, r.y + bh * 0.1, r.w - bh * 0.4, r.h - bh * 0.2),
                       (255, 240, 240), bh * 0.6, 9)

    # --------------------------------------------------------------- FIM DE JOGO
    def desenhar_fim(self, s, w, h):
        t = pygame.time.get_ticks() / 1000.0
        self.desenhar_bolhas(s, w, h, t)
        fim = NIVEIS[self.nivel]["fim"]
        texto_ajustado(s, "FIM DE JOGO", R(0.05 * w, 0.03 * h, 0.9 * w, 0.12 * h),
                       (235, 100, 100), 0.11 * h, 14, sombra=(0, 0, 0))
        texto_ajustado(s, fim["titulo"], R(0.05 * w, 0.15 * h, 0.9 * w, 0.07 * h),
                       OURO, 0.05 * h, 10)
        desenhar_cena(s, R(0.04 * w, 0.24 * h, 0.92 * w, 0.46 * h), "noite", None, t)
        texto_ajustado(s, "Finais alternativos descobertos: %d de %d" % (len(self.finais_vistos), len(NIVEIS)),
                       R(0.05 * w, 0.715 * h, 0.9 * w, 0.05 * h), (170, 205, 220), 0.032 * h, 9,
                       negrito=False)

        tot = min(0.92 * w, 1.4 * h)
        gap = 0.03 * tot
        bw = (tot - gap) / 2
        bh = min(0.11 * h, bw * 0.4)
        y = 0.86 * h - bh / 2
        x0 = w / 2 - tot / 2
        self.botoes = [
            {"rect": R(x0, y, bw, bh), "label": "RECOMEÇAR", "acao": ("recomecar",), "estilo": "jogar"},
            {"rect": R(x0 + bw + gap, y, bw, bh), "label": "MENU", "acao": ("menu",), "estilo": "tecla"},
        ]
        for b in self.botoes:
            self.desenhar_botao(s, b, pygame.time.get_ticks())

    # ----------------------------------------------------------------- VITÓRIA
    def desenhar_vitoria(self, s, w, h):
        t = pygame.time.get_ticks() / 1000.0
        m = min(w, h)
        tam = max(3, int(m * 0.012))
        for c in self.brilhos:
            x = c["x"] * w + math.sin(t * 2 + c["fase"]) * m * 0.02
            circ(s, c["cor"], x, c["y"] * h, tam * 0.7)

        texto_ajustado(s, "TESOURO ENCONTRADO!", R(0.05 * w, 0.03 * h, 0.9 * w, 0.14 * h),
                       OURO, 0.13 * h, 14, sombra=(0, 0, 0))
        texto_ajustado(s, "John voltou para casa. Margaret não esperou em vão.",
                       R(0.05 * w, 0.17 * h, 0.9 * w, 0.08 * h), TEXTO, 0.05 * h, 10, negrito=False)
        desenhar_cena(s, R(0.04 * w, 0.26 * h, 0.92 * w, 0.52 * h), "final", None, t)

        bw = min(0.8 * w, 0.75 * h)
        bh = min(0.11 * h, bw * 0.25)
        pulso = 1 + 0.03 * math.sin(t * 3)
        rect = R(w / 2 - bw * pulso / 2, 0.88 * h - bh * pulso / 2, bw * pulso, bh * pulso)
        self.botoes = [{"rect": rect, "label": "JOGAR NOVAMENTE", "acao": ("jogar",), "estilo": "jogar"}]
        self.desenhar_botao(s, self.botoes[0], pygame.time.get_ticks())


# =============================================================================
# 9) INÍCIO DO PROGRAMA
# =============================================================================
if __name__ == "__main__":
    Jogo().rodar()
