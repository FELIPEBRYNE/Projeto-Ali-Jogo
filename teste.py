# -*- coding: utf-8 -*-
"""
=============================================================================
 ESCAPE ROOM - 7 NÍVEIS  (Python + Pygame, arquivo único)
=============================================================================
 - Sem arquivos externos: tudo é desenhado com pygame.draw + SysFont.
 - Responsivo: todas as posições/tamanhos são frações da largura/altura da
   tela, então funciona em monitor horizontal (PC) e tela vertical (celular,
   ex.: Pydroid 3). O layout muda sozinho entre "retrato" e "paisagem".
 - Controles: só toque/clique. Há teclado virtual (numérico e QWERTY) e
   botões de múltipla escolha. (No PC o teclado físico também funciona.)

 COMO PERSONALIZAR: edite apenas a lista NIVEIS logo abaixo.
=============================================================================
"""

import math
import os
import random
import sys
import unicodedata

import pygame

# =============================================================================
# 1) CONTEÚDO DO JOGO  <-- EDITE AQUI
# =============================================================================
TITULO_JOGO = "ESCAPE ROOM"
SUBTITULO_JOGO = "Sete salas. Uma única saída."

# Cada nível é um dicionário. Campos:
#   "titulo"    : texto pequeno no topo do painel (nome da sala)
#   "pergunta"  : enigma exibido no painel central (quebra de linha automática;
#                 use "\n" para forçar uma nova linha)
#   "modo"      : "num"     -> teclado numérico na tela
#                 "texto"   -> teclado QWERTY na tela
#                 "escolha" -> 4 botões de alternativas
#   "resposta"  : (modos num/texto) resposta correta. Pode ser uma string ou
#                 uma lista de respostas aceitas. Maiúsculas/minúsculas,
#                 espaços e acentos são ignorados na comparação.
#   "opcoes"    : (modo escolha) lista com até 4 textos de alternativas
#   "correta"   : (modo escolha) índice da alternativa certa (0 = A, 1 = B...)
NIVEIS = [
    {
        "titulo": "NÍVEL 1 - Nome da sala",
        "pergunta": "Insira a pergunta do Nível 1 aqui",
        "modo": "num",
        "resposta": "1234",
    },
    {
        "titulo": "NÍVEL 2 - Nome da sala",
        "pergunta": "Insira a pergunta do Nível 2 aqui",
        "modo": "num",
        "resposta": "1234",
    },
    {
        "titulo": "NÍVEL 3 - Nome da sala",
        "pergunta": "Insira a pergunta do Nível 3 aqui",
        "modo": "texto",
        "resposta": "ABCD",
    },
    {
        "titulo": "NÍVEL 4 - Nome da sala",
        "pergunta": "Insira a pergunta do Nível 4 aqui",
        "modo": "texto",
        "resposta": "ABCD",
    },
    {
        "titulo": "NÍVEL 5 - Nome da sala",
        "pergunta": "Insira a pergunta do Nível 5 aqui (múltipla escolha)",
        "modo": "escolha",
        "opcoes": ["Alternativa A", "Alternativa B", "Alternativa C", "Alternativa D"],
        "correta": 0,
    },
    {
        "titulo": "NÍVEL 6 - Nome da sala",
        "pergunta": "Insira a pergunta do Nível 6 aqui",
        "modo": "num",
        "resposta": "1234",
    },
    {
        "titulo": "NÍVEL 7 - Nome da sala",
        "pergunta": "Insira a pergunta do Nível 7 aqui (a última!)",
        "modo": "texto",
        "resposta": "ABCD",
    },
]

# =============================================================================
# 2) CONFIGURAÇÕES GERAIS
# =============================================================================
FPS = 60
MAX_CARACTERES = 20          # tamanho máximo da resposta digitada
DURACAO_ERRO_MS = 900        # tempo da animação de resposta errada
DURACAO_ACERTO_MS = 1100     # tempo da animação de resposta certa

EM_ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ

# Paleta de cores (R, G, B)
OURO = (222, 178, 70)
OURO_ESCURO = (150, 112, 40)
PAINEL = (22, 18, 32)
TEXTO = (236, 228, 210)
CINZA = (125, 120, 140)
VERDE = (70, 200, 110)
VERMELHO = (220, 60, 60)

# Estilos de botão: (cor de fundo, cor da borda, cor do texto)
ESTILOS = {
    "tecla":     ((46, 42, 66),  (98, 90, 135),  (236, 228, 210)),
    "apagar":    ((90, 36, 40),  (170, 70, 76),  (255, 225, 225)),
    "confirmar": ((34, 110, 66), (80, 200, 120), (235, 255, 240)),
    "opcao":     ((38, 34, 58),  (222, 178, 70), (240, 232, 215)),
    "jogar":     ((130, 28, 34), (235, 190, 80), (255, 240, 210)),
}


# =============================================================================
# 3) FUNÇÕES AUXILIARES DE DESENHO
# =============================================================================
def R(x, y, w, h):
    """Cria um pygame.Rect aceitando floats (converte para int)."""
    return pygame.Rect(int(x), int(y), int(w), int(h))


def rrect(surf, cor, rect, raio, largura=0):
    """Retângulo arredondado (com fallback para versões antigas do pygame)."""
    try:
        pygame.draw.rect(surf, cor, rect, largura, border_radius=int(raio))
    except TypeError:
        pygame.draw.rect(surf, cor, rect, largura)


_cache_fontes = {}
_cache_tamanhos = {}


def fonte(tam, negrito=True):
    """Fonte do sistema com cache (criar fontes a cada frame é lento)."""
    tam = max(8, int(tam))
    chave = (tam, negrito)
    if chave not in _cache_fontes:
        _cache_fontes[chave] = pygame.font.SysFont(
            "arial,dejavusans,helvetica,freesans", tam, bold=negrito)
    return _cache_fontes[chave]


def quebrar_texto(texto, f, largura_max):
    """Quebra o texto em linhas que cabem em largura_max (pixels)."""
    linhas = []
    for paragrafo in texto.split("\n"):
        atual = ""
        for palavra in paragrafo.split(" "):
            # Palavra maior que a largura inteira: quebra por caracteres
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


def texto_ajustado(surf, texto, rect, cor, tam_max, tam_min=10,
                   alinhar="centro", negrito=True, espaco=1.15, sombra=None):
    """
    Desenha texto DENTRO de rect, com quebra automática de linha e reduzindo
    o tamanho da fonte até caber. Nunca vaza da área.
    """
    rect = R(rect.x, rect.y, rect.w, rect.h)
    if rect.w < 4 or rect.h < 4:
        return
    if sombra:
        off = max(1, int(tam_max * 0.05))
        texto_ajustado(surf, texto, rect.move(off, off), sombra, tam_max,
                       tam_min, alinhar, negrito, espaco)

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
    for linha in linhas:
        img = f.render(linha, True, cor)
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
        r = int(raio * (1 - i / passos))
        pygame.draw.circle(s, (cor[0], cor[1], cor[2], int(alfa * (i + 1) / passos)),
                           (raio, raio), r)
    surf.blit(s, (int(centro[0]) - raio, int(centro[1]) - raio))


def forma_arco(surf, cor, rect):
    """Forma de porta em arco (retângulo + semicírculo no topo)."""
    r = rect.w // 2
    pygame.draw.rect(surf, cor, (rect.x, rect.y + r, rect.w, rect.h - r))
    pygame.draw.circle(surf, cor, (rect.centerx, rect.y + r), r)


def normaliza(s):
    """Maiúsculas, sem espaços e sem acentos (para comparar respostas)."""
    s = unicodedata.normalize("NFD", str(s).upper())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return "".join(s.split())


def desenhar_cadeado(surf, cx, cy, tam, estado, t):
    """Cadeado desenhado com formas. estado: 'fechado' | 'atual' | 'aberto'."""
    cores = {"fechado": CINZA, "atual": (240, 192, 70), "aberto": VERDE}
    cor = cores[estado]
    escuro = tuple(int(c * 0.45) for c in cor)
    corpo_w, corpo_h = tam, tam * 0.8
    raio = corpo_w * 0.30
    perna = raio * 0.8
    total = corpo_h + perna + raio
    topo = cy - total / 2
    corpo = R(cx - corpo_w / 2, topo + raio + perna, corpo_w, corpo_h)
    esp = max(2, int(tam * 0.16))
    meio = topo + raio

    if estado == "atual":
        brilho(surf, (cx, cy), tam * (1.0 + 0.12 * math.sin(t * 4)), cor, 110)

    if estado == "aberto":
        meio -= raio * 0.8
        pygame.draw.line(surf, cor, (cx - raio, meio), (cx - raio, meio + perna * 0.5), esp)
    else:
        pygame.draw.line(surf, cor, (cx - raio, meio), (cx - raio, corpo.top), esp)
    pygame.draw.line(surf, cor, (cx + raio, meio), (cx + raio, corpo.top), esp)
    pygame.draw.arc(surf, cor,
                    R(cx - raio - esp / 2, meio - raio - esp / 2,
                      2 * raio + esp, 2 * raio + esp), 0, math.pi, esp)

    rrect(surf, cor, corpo, tam * 0.15)
    rrect(surf, escuro, corpo, tam * 0.15, max(1, esp // 3))
    # buraco da chave
    pygame.draw.circle(surf, escuro, (corpo.centerx, int(corpo.centery - tam * 0.04)),
                       max(2, int(tam * 0.09)))
    pygame.draw.rect(surf, escuro, (corpo.centerx - max(1, int(tam * 0.03)),
                                    int(corpo.centery), max(2, int(tam * 0.06)),
                                    max(2, int(tam * 0.2))))


def desenhar_porta(surf, cx, base_y, altura, t, aberta=False):
    """Porta em arco com moldura de pedra. Se aberta, mostra luz dourada."""
    larg = altura * 0.62
    pad = larg * 0.10
    topo = base_y - altura
    moldura = R(cx - larg / 2 - pad, topo - pad, larg + 2 * pad, altura + pad)
    interior = R(cx - larg / 2, topo, larg, altura)
    forma_arco(surf, (62, 56, 72), moldura)
    forma_arco(surf, (40, 36, 50), R(moldura.x + 3, moldura.y + 3, moldura.w - 6, moldura.h))

    if aberta:
        brilho(surf, (cx, topo + altura * 0.5), altura * (0.95 + 0.05 * math.sin(t * 3)),
               (255, 220, 120), 120)
        forma_arco(surf, (255, 226, 140), interior)
        forma_arco(surf, (255, 245, 205),
                   R(interior.x + larg * 0.18, interior.y + larg * 0.18,
                     larg * 0.64, altura - larg * 0.18))
        # folha da porta aberta (em perspectiva, à esquerda)
        yt, yb = interior.y + larg * 0.5, interior.bottom
        xl, lp = interior.x, larg * 0.30
        pygame.draw.polygon(surf, (84, 52, 30),
                            [(xl, yt), (xl + lp, yt + altura * 0.05),
                             (xl + lp, yb - altura * 0.05), (xl, yb)])
    else:
        forma_arco(surf, (84, 52, 30), interior)
        # tábuas verticais
        for i in range(1, 5):
            x = interior.x + larg * i / 5
            pygame.draw.line(surf, (56, 34, 20), (x, interior.y + larg * 0.5),
                             (x, interior.bottom), max(1, int(larg * 0.015)))
        # faixas de metal
        for fy in (0.35, 0.78):
            y = topo + altura * fy
            pygame.draw.rect(surf, (48, 46, 54), (interior.x, y, larg, altura * 0.04))
        # fechadura brilhando
        ky = topo + altura * 0.55
        brilho(surf, (cx, ky), larg * (0.34 + 0.05 * math.sin(t * 2.5)), OURO, 120)
        pygame.draw.circle(surf, (20, 14, 10), (int(cx), int(ky)), max(3, int(larg * 0.05)))
        pygame.draw.rect(surf, (20, 14, 10), (cx - larg * 0.018, ky, larg * 0.036, larg * 0.10))


def desenhar_tocha(surf, x, y, tam, t, fase):
    """Tocha de parede com chama tremeluzente."""
    pygame.draw.rect(surf, (70, 48, 30), (x - tam * 0.06, y, tam * 0.12, tam * 0.55))
    pygame.draw.rect(surf, (50, 50, 58), (x - tam * 0.14, y - tam * 0.04, tam * 0.28, tam * 0.08))
    tremor = math.sin(t * 9 + fase) * 0.06 + math.sin(t * 13 + fase * 2) * 0.04
    fy = y - tam * 0.2
    brilho(surf, (x, fy), tam * (1.3 + tremor * 2), (255, 140, 40), 90)
    pygame.draw.circle(surf, (255, 120, 30), (int(x), int(fy)), int(tam * (0.20 + tremor)))
    pygame.draw.circle(surf, (255, 205, 80), (int(x), int(fy + tam * 0.03)), int(tam * (0.12 + tremor * 0.7)))


# =============================================================================
# 4) TECLADOS VIRTUAIS (definição das linhas de teclas)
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
    """Distribui as teclas dentro de rect (centralizando cada linha)."""
    n_lin = len(linhas)
    max_unid = max(sum(t[2] for t in l) for l in linhas)
    kw = (rect.w - gap * (max_unid - 1)) / max_unid          # largura de 1 unidade
    kh = (rect.h - gap * (n_lin - 1)) / n_lin
    kh = min(kh, kw * 1.7)                                    # evita teclas esticadas
    y = rect.y + (rect.h - (kh * n_lin + gap * (n_lin - 1))) / 2
    botoes = []
    for linha in linhas:
        larguras = [kw * t[2] + gap * (t[2] - 1) for t in linha]
        total = sum(larguras) + gap * (len(linha) - 1)
        x = rect.centerx - total / 2
        for t, lg in zip(linha, larguras):
            botoes.append({"rect": R(x, y, lg, kh), "label": t[0],
                           "acao": t[1], "estilo": t[3]})
            x += lg + gap
        y += kh + gap
    return botoes


# =============================================================================
# 5) CLASSE PRINCIPAL DO JOGO
# =============================================================================
class Jogo:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITULO_JOGO)
        self.tela = self.criar_janela()
        self.relogio = pygame.time.Clock()

        self.estado = "menu"        # "menu" | "jogo" | "vitoria"
        self.nivel = 0
        self.entrada = ""           # texto digitado pelo jogador
        self.fb = None              # feedback atual: {"tipo","t0","opcao"}
        self.botoes = []            # botões da tela atual (para detectar toques)
        self.flash = None           # (acao, tempo) -> efeito de botão pressionado
        self.fundo = None
        self.fundo_tam = None

        # partículas decorativas (posições relativas 0..1)
        self.vagalumes = [{"x": random.random(), "y": random.random(),
                           "vx": random.uniform(-0.03, 0.03),
                           "vy": random.uniform(-0.03, 0.03),
                           "fase": random.uniform(0, 6.28)} for _ in range(40)]
        cores = [(240, 80, 80), (250, 200, 60), (90, 200, 120), (90, 160, 250), (220, 110, 240)]
        self.confete = [{"x": random.random(), "y": random.random(),
                         "vy": random.uniform(0.12, 0.35),
                         "fase": random.uniform(0, 6.28),
                         "cor": random.choice(cores)} for _ in range(70)]

    # ------------------------------------------------------------------ janela
    @staticmethod
    def criar_janela():
        if EM_ANDROID:
            try:
                return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            except Exception:
                pass
        return pygame.display.set_mode((960, 640), pygame.RESIZABLE)

    # ------------------------------------------------------------ laço principal
    def rodar(self):
        while True:
            dt = self.relogio.tick(FPS) / 1000.0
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

        # Pygame 1.9 precisa recriar a janela ao redimensionar (pygame 2 faz sozinho)
        elif ev.type == pygame.VIDEORESIZE and not hasattr(pygame, "WINDOWRESIZED"):
            self.tela = pygame.display.set_mode((ev.w, ev.h), pygame.RESIZABLE)

        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.clique(ev.pos)    # toque na tela também gera este evento

        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                if self.estado == "menu":
                    pygame.quit()
                    sys.exit()
                self.estado = "menu"
            elif self.estado == "jogo":
                modo = NIVEIS[self.nivel]["modo"]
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
        """Executa a ação de um botão (ou tecla)."""
        nome = acao[0]
        if nome == "jogar":
            self.nivel, self.entrada, self.fb = 0, "", None
            self.estado = "jogo"
            return
        if self.estado != "jogo" or self.fb:     # ignora entradas durante o feedback
            return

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

    def verificar(self, indice_opcao):
        """Compara a resposta do jogador com a resposta do nível atual."""
        niv = NIVEIS[self.nivel]
        if niv["modo"] == "escolha":
            correto = (indice_opcao == niv["correta"])
        else:
            aceitas = niv["resposta"]
            if not isinstance(aceitas, (list, tuple)):
                aceitas = [aceitas]
            correto = normaliza(self.entrada) in [normaliza(a) for a in aceitas]
        self.fb = {"tipo": "ok" if correto else "erro",
                   "t0": pygame.time.get_ticks(), "opcao": indice_opcao}

    # --------------------------------------------------------------- atualização
    def atualizar(self, dt):
        # Fim da animação de feedback
        if self.fb:
            dur = DURACAO_ACERTO_MS if self.fb["tipo"] == "ok" else DURACAO_ERRO_MS
            if pygame.time.get_ticks() - self.fb["t0"] >= dur:
                if self.fb["tipo"] == "ok":
                    self.nivel += 1
                    self.entrada = ""
                    if self.nivel >= len(NIVEIS):
                        self.nivel = len(NIVEIS) - 1
                        self.estado = "vitoria"
                else:
                    self.entrada = ""
                self.fb = None

        for v in self.vagalumes:
            v["x"] = (v["x"] + v["vx"] * dt) % 1.0
            v["y"] = (v["y"] + v["vy"] * dt) % 1.0
        for c in self.confete:
            c["y"] += c["vy"] * dt
            if c["y"] > 1.05:
                c["y"] = -0.05
                c["x"] = random.random()

    # ------------------------------------------------------------------ desenho
    def desenhar(self):
        s = self.tela
        w, h = s.get_size()
        self.desenhar_fundo(s, w, h)
        if self.estado == "menu":
            self.desenhar_menu(s, w, h)
        elif self.estado == "jogo":
            self.desenhar_jogo(s, w, h)
        else:
            self.desenhar_vitoria(s, w, h)

    def desenhar_fundo(self, s, w, h):
        """Fundo sombrio (gradiente + tijolos + vinheta), recriado só ao redimensionar."""
        if self.fundo_tam != (w, h):
            f = pygame.Surface((w, h))
            for y in range(h):
                t = y / max(1, h)
                pygame.draw.line(f, (int(14 + 10 * t), int(10 + 6 * t), int(24 + 12 * t)),
                                 (0, y), (w, y))
            bh = max(20, int(h * 0.06))
            bw = bh * 2
            cor_t = (30, 24, 40)
            for linha, y in enumerate(range(0, h, bh)):
                pygame.draw.line(f, cor_t, (0, y), (w, y))
                off = bw // 2 if linha % 2 else 0
                for x in range(-off, w, bw):
                    pygame.draw.line(f, cor_t, (x, y), (x, y + bh))
            v = pygame.Surface((w, h), pygame.SRCALPHA)
            passos = 24
            esp = max(2, int(min(w, h) * 0.35 / passos))
            for i in range(passos):
                a = int(210 * (1 - i / passos) ** 2)
                pygame.draw.rect(v, (0, 0, 0, a),
                                 (i * esp, i * esp, w - 2 * i * esp, h - 2 * i * esp), esp)
            f.blit(v, (0, 0))
            self.fundo, self.fundo_tam = f, (w, h)
        s.blit(self.fundo, (0, 0))

    def desenhar_vagalumes(self, s, w, h, t):
        m = min(w, h)
        for v in self.vagalumes:
            b = 0.5 + 0.5 * math.sin(t * 2 + v["fase"])
            cor = (int(OURO[0] * (0.3 + 0.7 * b)), int(OURO[1] * (0.3 + 0.7 * b)),
                   int(OURO[2] * 0.4 * b))
            pygame.draw.circle(s, cor, (int(v["x"] * w), int(v["y"] * h)),
                               max(1, int(m * (0.003 + 0.003 * b))))

    # --------------------------------------------------------------- botões
    def desenhar_botao(self, s, b, agora, cor_fb=None):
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
            rrect(s, (0, 0, 0), rect.move(0, sd), raio)             # sombra
        rrect(s, fundo, rect, raio)
        rrect(s, borda, rect, raio, max(2, int(rect.h * 0.04)))
        pad = rect.h * 0.12
        area = R(rect.x + pad, rect.y + pad * 0.6, rect.w - 2 * pad, rect.h - pad * 1.2)
        fator = 0.38 if b["estilo"] == "opcao" else 0.5
        texto_ajustado(s, b["label"], area, txt, rect.h * fator, 9)

    # -------------------------------------------------------------------- MENU
    def desenhar_menu(self, s, w, h):
        t = pygame.time.get_ticks() / 1000.0
        m = min(w, h)
        self.desenhar_vagalumes(s, w, h, t)

        # Título e subtítulo
        texto_ajustado(s, TITULO_JOGO, R(0.05 * w, 0.05 * h, 0.9 * w, 0.14 * h),
                       OURO, 0.14 * h, 14, sombra=(0, 0, 0))
        texto_ajustado(s, SUBTITULO_JOGO, R(0.05 * w, 0.185 * h, 0.9 * w, 0.055 * h),
                       (190, 180, 200), 0.04 * h, 10, negrito=False)

        # Porta misteriosa com tochas
        altura = 0.38 * h
        larg = min(altura * 0.62, 0.5 * w)
        altura = larg / 0.62
        base = 0.27 * h + altura
        desenhar_tocha(s, w / 2 - larg * 0.95, base - altura * 0.62, altura * 0.16, t, 0)
        desenhar_tocha(s, w / 2 + larg * 0.95, base - altura * 0.62, altura * 0.16, t, 2.1)
        desenhar_porta(s, w / 2, base, altura, t)

        # Botão JOGAR (pulsa levemente)
        bw = min(0.7 * w, 0.6 * h)
        bh = min(0.12 * h, bw * 0.3)
        pulso = 1 + 0.03 * math.sin(t * 3)
        rect = R(w / 2 - bw * pulso / 2, 0.76 * h - bh * pulso / 2, bw * pulso, bh * pulso)
        self.botoes = [{"rect": rect, "label": "JOGAR", "acao": ("jogar",), "estilo": "jogar"}]
        self.desenhar_botao(s, self.botoes[0], pygame.time.get_ticks())

        texto_ajustado(s, "Toque em JOGAR para começar", R(0.05 * w, 0.88 * h, 0.9 * w, 0.05 * h),
                       (120, 112, 140), 0.03 * h, 9, negrito=False)

    # -------------------------------------------------------------------- JOGO
    def layout_jogo(self, w, h):
        """Calcula todos os retângulos da tela de jogo em proporções da tela."""
        niv = NIVEIS[self.nivel]
        retrato = h >= w * 1.05
        if retrato:      # celular em pé
            cab_h = 0.12 * h
            painel = R(0.04 * w, 0.13 * h, 0.92 * w, 0.29 * h)
            inter = R(0.04 * w, 0.44 * h, 0.92 * w, 0.53 * h)
        else:            # PC / celular deitado: pergunta à esquerda, resposta à direita
            cab_h = 0.17 * h
            painel = R(0.03 * w, 0.19 * h, 0.52 * w, 0.77 * h)
            inter = R(0.58 * w, 0.19 * h, 0.39 * w, 0.77 * h)

        gap = max(4, int(0.02 * min(w, h)))
        botoes, caixa = [], None

        if niv["modo"] == "escolha":
            ops = niv["opcoes"][:4]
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
            if niv["modo"] == "num":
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

        # Animação de feedback (tremor + cores)
        fb = self.fb
        decorrido = agora - fb["t0"] if fb else 0
        dx = 0
        cor_borda = OURO_ESCURO
        if fb and fb["tipo"] == "erro":
            dx = int(math.sin(decorrido * 0.05) * 0.012 * w * (1 - decorrido / DURACAO_ERRO_MS))
            cor_borda = VERMELHO if int(decorrido / 120) % 2 == 0 else (120, 30, 30)
        elif fb:
            cor_borda = VERDE

        self.desenhar_vagalumes(s, w, h, t)
        self.desenhar_cabecalho(s, w, h, cab_h, t, fb)

        # ---- Painel central da pergunta
        p = painel.move(dx, 0)
        rrect(s, (0, 0, 0), p.move(0, int(0.008 * h)), m * 0.04)
        rrect(s, PAINEL, p, m * 0.04)
        rrect(s, cor_borda, p, m * 0.04, max(3, int(m * 0.008)))
        faixa = R(p.x + p.w * 0.04, p.y + p.h * 0.03, p.w * 0.92, p.h * 0.14)
        texto_ajustado(s, niv["titulo"], faixa, OURO, faixa.h * 0.8, 9)
        pygame.draw.line(s, OURO_ESCURO, (p.x + p.w * 0.06, p.y + p.h * 0.19),
                         (p.right - p.w * 0.06, p.y + p.h * 0.19), max(1, int(m * 0.003)))
        area = R(p.x + p.w * 0.06, p.y + p.h * 0.22, p.w * 0.88, p.h * 0.74)
        texto_ajustado(s, niv["pergunta"], area, TEXTO, 0.075 * m, 11, negrito=False)

        # ---- Caixa de resposta (modos num/texto)
        if caixa:
            c = caixa.move(dx, 0)
            cor_c = cor_borda if fb else OURO
            rrect(s, (12, 10, 20), c, c.h * 0.2)
            rrect(s, cor_c, c, c.h * 0.2, max(2, int(c.h * 0.05)))
            interno = R(c.x + c.h * 0.25, c.y + c.h * 0.1, c.w - c.h * 0.5, c.h * 0.8)
            if self.entrada:
                cursor = "|" if (not fb and int(t * 2) % 2 == 0) else " "
                texto_ajustado(s, self.entrada + cursor, interno, TEXTO, c.h * 0.55, 10,
                               alinhar="esq")
            else:
                texto_ajustado(s, "Digite a resposta", interno, (95, 90, 110), c.h * 0.4, 9,
                               alinhar="esq", negrito=False)

        # ---- Botões / teclado
        for i, b in enumerate(self.botoes):
            cor_fb = None
            if fb and b["acao"][0] == "opcao" and b["acao"][1] == fb["opcao"]:
                cor_fb = (150, 36, 40) if fb["tipo"] == "erro" else (34, 130, 74)
            self.desenhar_botao(s, b, agora, cor_fb)

        # ---- Faixa de mensagem de feedback + borda piscando na tela toda
        if fb:
            self.desenhar_feedback(s, w, h, p, fb, decorrido, niv)

    def desenhar_cabecalho(self, s, w, h, cab_h, t, fb):
        """'SALA X DE 7' + sete cadeados que mudam de cor conforme o progresso."""
        total = len(NIVEIS)
        texto_ajustado(s, "SALA %d DE %d" % (self.nivel + 1, total),
                       R(0.1 * w, 0.012 * h, 0.8 * w, cab_h * 0.40),
                       OURO, cab_h * 0.34, 10, sombra=(0, 0, 0))
        esp = 0.9 * w / total
        tam = min(esp * 0.5, cab_h * 0.38)
        cy = cab_h * 0.72
        x0 = w * 0.05 + esp / 2
        pygame.draw.line(s, (50, 44, 66), (x0, cy), (x0 + esp * (total - 1), cy),
                         max(2, int(tam * 0.12)))
        for i in range(total):
            if i < self.nivel or (i == self.nivel and fb and fb["tipo"] == "ok"):
                estado = "aberto"
            elif i == self.nivel:
                estado = "atual"
            else:
                estado = "fechado"
            desenhar_cadeado(s, x0 + esp * i, cy, tam, estado, t)

    def desenhar_feedback(self, s, w, h, painel, fb, decorrido, niv):
        m = min(w, h)
        erro = fb["tipo"] == "erro"
        dur = DURACAO_ERRO_MS if erro else DURACAO_ACERTO_MS

        # Borda piscando ao redor da tela inteira
        if erro:
            alfa = int(170 * abs(math.sin(decorrido * 0.012)))
        else:
            alfa = int(130 * max(0.0, 1 - decorrido / dur))
        ov = pygame.Surface((w, h), pygame.SRCALPHA)
        cor = VERMELHO if erro else VERDE
        pygame.draw.rect(ov, (cor[0], cor[1], cor[2], alfa), (0, 0, w, h),
                         max(4, int(m * 0.03)))
        s.blit(ov, (0, 0))

        # Faixa com a mensagem, sobre a borda inferior do painel
        if erro:
            msg = "Resposta incorreta!" if niv["modo"] == "escolha" else "Código Incorreto!"
        else:
            msg = "Sala desbloqueada!" if self.nivel < len(NIVEIS) - 1 else "Você conseguiu!"
        bw, bh = painel.w * 0.82, max(m * 0.10, 30)
        r = R(painel.centerx - bw / 2, painel.bottom - bh / 2, bw, bh)
        rrect(s, (0, 0, 0), r.move(0, 3), bh * 0.3)
        rrect(s, (150, 30, 34) if erro else (30, 120, 70), r, bh * 0.3)
        rrect(s, (255, 130, 130) if erro else (140, 255, 180), r, bh * 0.3, max(2, int(bh * 0.06)))
        texto_ajustado(s, msg, R(r.x + bh * 0.2, r.y + bh * 0.1, r.w - bh * 0.4, r.h - bh * 0.2),
                       (255, 240, 240), bh * 0.6, 9)

    # ----------------------------------------------------------------- VITÓRIA
    def desenhar_vitoria(self, s, w, h):
        t = pygame.time.get_ticks() / 1000.0
        m = min(w, h)

        # Confete caindo
        tam = max(3, int(m * 0.014))
        for c in self.confete:
            x = c["x"] * w + math.sin(t * 2 + c["fase"]) * m * 0.02
            pygame.draw.rect(s, c["cor"], (int(x), int(c["y"] * h), tam, int(tam * 1.6)))

        texto_ajustado(s, "PARABÉNS!", R(0.05 * w, 0.04 * h, 0.9 * w, 0.15 * h),
                       OURO, 0.15 * h, 14, sombra=(0, 0, 0))
        texto_ajustado(s, "Você escapou das %d salas!" % len(NIVEIS),
                       R(0.05 * w, 0.20 * h, 0.9 * w, 0.075 * h),
                       TEXTO, 0.06 * h, 10, negrito=False)

        # Porta aberta com luz dourada
        altura = 0.36 * h
        larg = min(altura * 0.62, 0.5 * w)
        altura = larg / 0.62
        desenhar_porta(s, w / 2, 0.31 * h + altura, altura, t, aberta=True)

        bw = min(0.8 * w, 0.75 * h)
        bh = min(0.12 * h, bw * 0.25)
        pulso = 1 + 0.03 * math.sin(t * 3)
        rect = R(w / 2 - bw * pulso / 2, 0.84 * h - bh * pulso / 2, bw * pulso, bh * pulso)
        self.botoes = [{"rect": rect, "label": "JOGAR NOVAMENTE",
                        "acao": ("jogar",), "estilo": "jogar"}]
        self.desenhar_botao(s, self.botoes[0], pygame.time.get_ticks())


# =============================================================================
# 6) INÍCIO DO PROGRAMA
# =============================================================================
if __name__ == "__main__":
    Jogo().rodar()
