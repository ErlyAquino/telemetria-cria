"""Vídeos em time-lapse das fotos da horta, com as leituras dos sensores ao lado.

    uv run python gerar_timelapse.py                 os dois vídeos
    uv run python gerar_timelapse.py crescimento     só um (crescimento ou analise)

Precisa de pandas, Pillow e OpenCV (por exemplo, o ambiente uv de claudin-rob/python-dados).

- timelapse-horta-crescimento-2026-11-26-a-12-02.mp4   de 26/11 a 02/12/2026: os dias em que as
                                                       mudas cresceram
- timelapse-horta-dia-2026-12-04-a-08.mp4              de 04/12 a 08/12/2026, 08h00: o período do
                                                       relatório, em que elas murcharam

Cada vídeo tem 1920 x 1080. À esquerda, a foto, com data, hora e as logos do projeto; à direita,
seis gráficos do período inteiro, com a parte já percorrida em azul, um cursor na hora da foto e
o valor daquele instante: pH, condutividade, temperatura da solução, temperatura e umidade da
sala e CO2 da sala. A capa traz o financiamento.

Só entram as fotos com claridade (brilho acima de 100 e ruído abaixo de 2). As da noite, as do
lusco-fusco e as tiradas com a sala escura ficam fora: mostram mal as plantas e, por causa do
ruído da câmera, multiplicam o tamanho do arquivo. Nos gráficos, os trechos sem foto aparecem
como faixas mais escuras.

As fotos vêm de servidor/imagens/teste/no10 (uma a cada 10 min); a lista delas, de
dados/brilho-fotos.csv; as leituras, de dados/medianas-1min*.csv (gravados por
exportar_dados.py); as logos, da pasta logos/ da raiz. As faixas verdes são as de referência do
relatório.

Os vídeos saem em MPEG-4 (codec mp4v), o que o OpenCV grava sem programas extras. Abrem no VLC e
nos reprodutores de mesa, mas não em navegadores nem em todo celular. Com o ffmpeg instalado,
a conversão para H.264, que abre em qualquer lugar, é:

    ffmpeg -i timelapse-horta-dia-2026-12-04-a-08.mp4 -c:v libx264 -crf 20 -pix_fmt yuv420p saida.mp4
"""
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageChops, ImageDraw, ImageFont

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
FOTOS = RAIZ / "servidor/imagens/teste/no10"
# Em RAIZ/logos, nesta ordem. Todas pedem fundo branco; a da Secretaria é a versão de letras escuras,
# feita a partir de logo-see-pe.png (letras brancas) invertendo só o que não tem cor.
LOGOS = ["logo espaco cria.png", "ete.png", "nct.png", "FACEPE.png", "logo-see-pe-fundo-branco.png"]
FINANCIAMENTO = ["Projeto financiado pela FACEPE, Fundação de Amparo à Ciência e Tecnologia do Estado de Pernambuco",
                 "Edital nº 19/2026-FACEPE (Espaços CRIA) · Processo ARC-0645-1.03/26"]
LARGURA, ALTURA = 1920, 1080
FOTO_L, FOTO_A = 1280, 960            # a foto; embaixo dela, o rodapé com a data
PAINEL_L = LARGURA - FOTO_L           # os gráficos, à direita
E = 2                                 # o painel é desenhado no dobro do tamanho e reduzido: linhas lisas
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
FUNDO, FUNDO_NOITE, GRADE, FUTURO = (25, 25, 25), (14, 14, 14), (70, 70, 70), (112, 112, 112)
BRANCO, ESCURO = (255, 255, 255), (25, 25, 25)
CLARO, APAGADO, AZUL, LARANJA, VERDE = (240, 240, 240), (150, 150, 150), (86, 164, 245), (244, 114, 48), (44, 84, 40)
CABECALHO, BLOCO, MARGEM_E, MARGEM_D = 64, 163, 62, 18      # medidas do painel, em pixels do vídeo
TOPO_DO_GRAFICO, ALTURA_DO_GRAFICO = 40, 104                 # dentro de cada bloco
# (série, título, casas decimais, faixa de referência ou None)
GRAFICOS = [
    ("no12/ph", "pH (sem calibração)", 2, (5.5, 6.0)),
    ("no13/condutividade", "Condutividade (µS/cm)", 0, (1000, 1800)),
    ("no11/temperatura", "Temperatura da solução (°C)", 1, (0, 26)),
    ("no8/temperatura", "Temperatura da sala (°C)", 1, None),
    ("no8/umidade", "Umidade da sala (%)", 0, None),
    ("no7/co2", "CO₂ da sala (ppm)", 0, None),
]


def T(texto):
    return pd.Timestamp("2026-" + texto)


# Em "eixos": para cada série, a faixa do eixo vertical e as marcas.
# Em "eventos": (de, até, legenda), para as fotos tiradas nesse intervalo.
VIDEOS = {
    "crescimento": dict(
        saida="timelapse-horta-crescimento-2026-11-26-a-12-02.mp4", dados="medianas-1min-crescimento.csv",
        inicio=T("11-26"), fim=T("12-03"), fps=15,
        periodo="26/11/2026 a 02/12/2026", descricao="os dias em que as mudas cresceram",
        eixos={"no12/ph": ((5.3, 8.6), [6, 7, 8]), "no13/condutividade": ((0, 2500), [1000, 2000]),
               "no11/temperatura": ((24, 31), [26, 28, 30]), "no8/temperatura": ((26, 34.5), [27, 30, 33]),
               "no8/umidade": ((30, 90), [40, 60, 80]), "no7/co2": ((300, 3800), [1000, 2000, 3000])},
        eventos=[(T("11-27 15:31"), T("11-27 16:20"), "câmera reposicionada"),
                 (T("11-30 17:07"), T("11-30 17:45"), "17h07: sensor de pH ligado"),
                 (T("12-01 14:19"), T("12-01 14:59"), "14h19 a 14h55: calibração da condutividade, em copos"),
                 (T("12-01 15:49"), T("12-01 16:15"), "câmera reposicionada")]),
    "analise": dict(
        saida="timelapse-horta-dia-2026-12-04-a-08.mp4", dados="medianas-1min.csv",
        inicio=T("12-04"), fim=T("12-08 08:00"), fps=10,
        periodo="04/12/2026 a 08/12/2026, 08h00", descricao="o período em que as mudas murcharam",
        eixos={"no12/ph": ((5.3, 8.1), [6, 7, 8]), "no13/condutividade": ((900, 2100), [1000, 1500, 2000]),
               "no11/temperatura": ((24.5, 31), [26, 28, 30]), "no8/temperatura": ((26, 32), [27, 29, 31]),
               "no8/umidade": ((30, 90), [40, 60, 80]), "no7/co2": ((350, 1000), [400, 600, 800])},
        eventos=[(T("12-04 11:41"), T("12-04 12:15"), "11h41: 1 L de água na solução"),
                 (T("12-04 13:42"), T("12-04 14:30"), "13h42 a 13h57: troca completa da solução"),
                 (T("12-08 07:47"), T("12-08 07:57"), "07h47 a 07h57: luz de cultivo ligada")]),
}


def fonte(tamanho, negrito=True):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf", tamanho)
    except OSError:
        return ImageFont.load_default(tamanho)


def br(x, casas):
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def dh(t):
    return f"{t:%d/%m}, {t:%Hh%M}"


F_HORA, F_RODAPE, F_TEXTO, F_TITULO, F_FINANCIAMENTO = fonte(38), fonte(34), fonte(24, False), fonte(54), fonte(27)
P_CABECALHO, P_TITULO, P_VALOR, P_EIXO = fonte(23 * E), fonte(19 * E, False), fonte(25 * E), fonte(14 * E, False)


def faixa_de_logos(altura, vao):
    """As logos lado a lado, na mesma altura, sobre branco (elas foram desenhadas para fundo claro)."""
    logos = []
    for nome in LOGOS:
        with Image.open(RAIZ / "logos" / nome) as im:
            im = im.convert("RGBA")
        sobre_branco = Image.new("RGB", im.size, BRANCO)
        sobre_branco.paste(im, mask=im)
        # Corta as margens vazias: o que sobra é a caixa do que difere do branco.
        diferenca = ImageChops.difference(sobre_branco, Image.new("RGB", im.size, BRANCO)).convert("L")
        im = sobre_branco.crop(diferenca.point(lambda v: 255 if v > 10 else 0).getbbox())
        logos.append(im.resize((round(im.width * altura / im.height), altura), Image.LANCZOS))
    faixa = Image.new("RGB", (sum(l.width for l in logos) + vao * (len(logos) - 1), altura), BRANCO)
    x = 0
    for l in logos:
        faixa.paste(l, (x, 0))
        x += l.width + vao
    return faixa


LOGOS_RODAPE, LOGOS_CAPA = faixa_de_logos(60, 18), faixa_de_logos(120, 48)
todas_as_fotos = pd.read_csv(AQUI / "dados" / "brilho-fotos.csv", parse_dates=["hora"])


def gerar(v):
    inicio, fim, fps = v["inicio"], v["fim"], v["fps"]
    m = pd.read_csv(AQUI / "dados" / v["dados"], parse_dates=["hora"])
    m["serie"] = m.no + "/" + m.grandeza
    m1 = m.pivot(index="hora", columns="serie", values="valor").loc[inicio:fim]
    m1 = m1.reindex(columns=[g[0] for g in GRAFICOS])        # uma série sem nenhum dado vira coluna vazia
    m10 = m1.resample("10min").median()                      # o que os gráficos desenham
    f = todas_as_fotos
    fotos = f[(f.hora >= inicio) & (f.hora < fim) & (f.brilho > 100) & (f.ruido < 2)].hora.tolist()
    # Noites e horas de sala escura: os intervalos sem foto no vídeo.
    noites = [(a, b) for a, b in zip([inicio] + fotos, fotos + [fim]) if b - a > pd.Timedelta("40min")]

    def px(t):
        """Posição horizontal da hora t no painel (já na escala E)."""
        return E * (MARGEM_E + (PAINEL_L - MARGEM_E - MARGEM_D) * ((t - inicio) / (fim - inicio)))

    def py(i, valor, faixa):
        base = CABECALHO + i * BLOCO + TOPO_DO_GRAFICO + ALTURA_DO_GRAFICO
        fracao = min(max((valor - faixa[0]) / (faixa[1] - faixa[0]), 0), 1)
        return E * (base - ALTURA_DO_GRAFICO * fracao)

    def trechos(i, serie, faixa, ate=None):
        """A série como listas de pontos (x, y), partidas onde falta dado."""
        s = m10[serie] if ate is None else m10[serie].loc[:ate]
        pedacos, atual = [], []
        for t, valor in s.items():
            if pd.isna(valor):
                if len(atual) > 1:
                    pedacos.append(atual)
                atual = []
            else:
                atual.append((px(t + pd.Timedelta("5min")), py(i, valor, faixa)))
        if len(atual) > 1:
            pedacos.append(atual)
        return pedacos

    # O fundo do painel, igual em todos os quadros.
    fundo = Image.new("RGB", (PAINEL_L * E, ALTURA * E), FUNDO)
    d = ImageDraw.Draw(fundo)
    d.text((MARGEM_E * E, 22 * E), "Sensores da horta e da sala", font=P_CABECALHO, fill=CLARO, anchor="lm")
    d.text((MARGEM_E * E, 48 * E), "verde: faixa de referência · escuro: noite ou sala escura, fora do vídeo", font=P_EIXO,
           fill=APAGADO, anchor="lm")
    dias = pd.date_range(inicio, fim, freq="D")
    for i, (serie, titulo, casas, referencia) in enumerate(GRAFICOS):
        faixa, marcas = v["eixos"][serie]
        topo, base = py(i, faixa[1], faixa), py(i, faixa[0], faixa)
        for a, b in noites:
            d.rectangle([px(a), topo, px(b), base], fill=FUNDO_NOITE)
        if referencia:
            d.rectangle([px(inicio), py(i, referencia[1], faixa), px(fim), py(i, referencia[0], faixa)], fill=VERDE)
        for marca in marcas:
            y = py(i, marca, faixa)
            d.line([px(inicio), y, px(fim), y], fill=GRADE, width=1)
            d.text((px(inicio) - 6 * E, y), br(marca, 0), font=P_EIXO, fill=APAGADO, anchor="rm")
        for dia in dias:
            d.line([px(dia), topo, px(dia), base], fill=GRADE, width=1)
            if i == len(GRAFICOS) - 1 and px(fim) - px(dia) > 40 * E:
                d.text((px(dia) + 3 * E, base + 12 * E), f"{dia:%d/%m}", font=P_EIXO, fill=APAGADO, anchor="lm")
        d.text((MARGEM_E * E, topo - 20 * E), titulo, font=P_TITULO, fill=CLARO, anchor="lm")
        for pedaco in trechos(i, serie, faixa):
            d.line(pedaco, fill=FUTURO, width=2 * E, joint="curve")
        # Onde a série não tem dado por muito tempo, o gráfico diz desde ou até quando.
        com_dado = m10[serie].dropna().index
        if len(com_dado) == 0:
            nota, a, b = "sem dados no período", inicio, fim
        elif com_dado[0] - inicio >= fim - com_dado[-1]:
            nota, a, b = f"sem dados antes de {dh(m1[serie].first_valid_index())}", inicio, com_dado[0]
        else:
            nota, a, b = f"sem dados depois de {dh(m1[serie].last_valid_index())}", com_dado[-1], fim
        if (b - a) / (fim - inicio) > 0.45:
            d.text(((px(a) + px(b)) / 2, (topo + base) / 2), nota, font=P_EIXO, fill=APAGADO, anchor="mm")

    def painel(hora):
        im = fundo.copy()
        d = ImageDraw.Draw(im)
        for i, (serie, titulo, casas, referencia) in enumerate(GRAFICOS):
            faixa = v["eixos"][serie][0]
            topo, base = py(i, faixa[1], faixa), py(i, faixa[0], faixa)
            for pedaco in trechos(i, serie, faixa, hora):
                d.line(pedaco, fill=AZUL, width=3 * E, joint="curve")
            d.line([px(hora), topo, px(hora), base], fill=CLARO, width=E)
            recentes = m1[serie].loc[hora - pd.Timedelta("15min"):hora].dropna()
            if len(recentes):
                valor = recentes.iloc[-3:].median()
                x, y = px(hora), py(i, valor, faixa)
                d.ellipse([x - 5 * E, y - 5 * E, x + 5 * E, y + 5 * E], fill=AZUL, outline=FUNDO, width=E)
                d.text(((PAINEL_L - MARGEM_D) * E, topo - 21 * E), br(valor, casas), font=P_VALOR, fill=CLARO, anchor="rm")
            else:
                d.text(((PAINEL_L - MARGEM_D) * E, topo - 21 * E), "sem dado", font=P_TITULO, fill=APAGADO, anchor="rm")
        return im.resize((PAINEL_L, ALTURA), Image.LANCZOS)

    def quadro(hora, n):
        im = Image.new("RGB", (LARGURA, ALTURA), FUNDO)
        with Image.open(FOTOS / f"{hora:%Y-%m-%d}" / f"{hora:%H-%M-%S}.jpg") as foto:
            im.paste(foto.convert("RGB").resize((FOTO_L, FOTO_A), Image.LANCZOS), (0, 0))
        im.paste(painel(hora), (FOTO_L, 0))
        d = ImageDraw.Draw(im, "RGBA")
        meio = (FOTO_A + ALTURA) // 2
        d.rectangle([0, FOTO_A, FOTO_L, ALTURA], fill=BRANCO)                                    # rodapé branco, para as logos
        d.rectangle([0, FOTO_A, FOTO_L * n // max(len(fotos) - 1, 1), FOTO_A + 5], fill=LARANJA)  # avanço
        d.text((22, meio + 3), f"{DIAS[hora.weekday()]} {hora:%d/%m/%Y}  {hora:%Hh%M}", font=F_RODAPE, fill=ESCURO, anchor="lm")
        im.paste(LOGOS_RODAPE, (FOTO_L - 20 - LOGOS_RODAPE.width, meio + 3 - LOGOS_RODAPE.height // 2))
        for de, ate, legenda in v["eventos"]:
            if de <= hora <= ate:
                largura = d.textlength(legenda, font=F_HORA)
                d.rectangle([0, 0, largura + 40, 64], fill=LARANJA + (235,))
                d.text((20, 32), legenda, font=F_HORA, fill="white", anchor="lm")
        return im

    def capa():
        im = Image.new("RGB", (LARGURA, ALTURA), FUNDO)
        d = ImageDraw.Draw(im)
        for y, texto, f, cor in [
                (190, "Horta do Espaço CRIA", F_TITULO, CLARO),
                (270, v["periodo"], F_HORA, CLARO),
                (345, f"{len(fotos)} fotos com claridade, uma a cada 10 minutos, e as leituras dos sensores: {v['descricao']}",
                 F_TEXTO, APAGADO),
                (390, "ETE Epitácio Pessoa · rede de telemetria, nós do projeto teste", F_TEXTO, APAGADO),
                (500, FINANCIAMENTO[0], F_FINANCIAMENTO, CLARO),
                (548, FINANCIAMENTO[1], F_FINANCIAMENTO, CLARO)]:
            d.text((LARGURA // 2, y), texto, font=f, fill=cor, anchor="mm")
        topo = 660
        d.rectangle([0, topo, LARGURA, topo + LOGOS_CAPA.height + 80], fill=BRANCO)
        im.paste(LOGOS_CAPA, ((LARGURA - LOGOS_CAPA.width) // 2, topo + 40))
        return im

    saida = AQUI / v["saida"]
    conferir = os.environ.get("QUADROS_DE_CONFERENCIA")      # pasta opcional para alguns quadros em JPG
    gravador = cv2.VideoWriter(str(saida), cv2.VideoWriter_fourcc(*"mp4v"), fps, (LARGURA, ALTURA))
    assert gravador.isOpened(), "o OpenCV não abriu o gravador de vídeo"

    def gravar(im, vezes=1, nome=None):
        bgr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
        for _ in range(vezes):
            gravador.write(bgr)
        if conferir and nome:
            im.save(Path(conferir) / f"{saida.stem[:26]}-{nome}.jpg", quality=90)

    gravar(capa(), 5 * fps, "capa")
    for n, hora in enumerate(fotos):
        ultimo = quadro(hora, n)
        gravar(ultimo, nome=n if n in (len(fotos) // 6, len(fotos) // 2, len(fotos) - 2) else None)
    gravar(ultimo, 2 * fps)                                  # segura a última foto por 2 s
    gravador.release()
    print(f"{saida.name}: {len(fotos)} fotos, {len(fotos) / fps + 7:.0f} s, {saida.stat().st_size / 1e6:.1f} MB")


for nome in sys.argv[1:] or VIDEOS:
    gerar(VIDEOS[nome])
