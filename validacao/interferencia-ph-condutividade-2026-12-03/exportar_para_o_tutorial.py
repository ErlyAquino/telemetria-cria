"""Leva os resultados deste ensaio para o tutorial do sensor de condutividade (repositório claudin-rob).

Escreve, em claudin-rob/aula-agua/gerador/tutorial-tds/:
  ensaio-2026-12-03.json   os números que o tutorial cita (tutorial.js lê este arquivo);
  ensaio_*.png             as figuras 5 a 8 deste caderno.
Assim o tutorial e o caderno citam os mesmos números, e o tutorial pode ser
gerado sem este repositório por perto.

Uso (a partir de claudin-rob/python-dados/):  uv run python <este arquivo>
"""
import json
import shutil
from pathlib import Path

import analise as A
import analise_correcao as C

AQUI = Path(__file__).parent
TUTORIAL = AQUI.parent.parent.parent / "claudin-rob" / "aula-agua" / "gerador" / "tutorial-tds"

c, R, S, M, AL = A.cond, C.resultado, C.resposta_solucao, C.resposta_mineral, C.alimentacao


def entre(a, b):
    return A.ph[A.hora(a):A.hora(b)]


sozinho = [c[k]["ph"] for k in ("solta", "presa", "desligada", "religada", "saida")]
dados = {
    "data": "03/12/2026",
    "medidor_manual": 7.4,
    "piso_do_conversor_mv": 142,
    "sempre_ligado": {
        "ph_sozinho_min": min(sozinho), "ph_sozinho_max": max(sozinho),
        "manha": c["antes"]["ph"],
        "manobra2": c["juntas"]["ph"],
        "manobra3": float(entre("13:11:08", "13:11:20").iloc[0]),
        "manobra7_antes": c["religada"]["ph"],
        "manobra7_primeira": float(entre("13:42:35", "13:42:50").iloc[0]),
        "manobra7_fim": c["volta"]["ph_fim"], "manobra7_max": c["volta"]["ph_max"],
        "manobra8_antes": float(entre("14:05:25", "14:05:45").iloc[-1]),
        "manobra8_depois": float(entre("14:05:46", "14:06:00").iloc[0]),
        "deslocamento_min": c["juntas"]["ph"] - max(sozinho), "deslocamento_max": c["volta"]["ph_fim"] - min(sozinho),
    },
    "resposta": {
        "t99_s": S["t99"] / 1000, "aos50_v": S["aos50"] / 1000, "aos100_v": S["aos100"] / 1000, "aos200_v": S["aos200"] / 1000,
        "aos800_v": S["aos800"] / 1000, "estavel_v": S["estavel"] / 1000,
        "depois_100_v": S["depois_100"] / 1000, "depois_1000_v": S["depois_1000"] / 1000,
        "mineral_estavel_mv": M["estavel"], "zumbido_mv": float(C.zumbido_solucao),
    },
    "alimentacao": {
        "gpio_antes_min_v": AL["gpio_antes"].min() / 1000, "gpio_antes_max_v": AL["gpio_antes"].max() / 1000,
        "v3_min_v": AL["v3"].min() / 1000, "v3_max_v": AL["v3"].max() / 1000,
        "gpio_depois_min_v": AL["gpio_depois"].min() / 1000, "gpio_depois_max_v": AL["gpio_depois"].max() / 1000,
        "diferenca_mv": abs(AL["diferenca_mv"]), "diferenca_pct": abs(AL["diferenca_pct"]),
        "aos800_menos_estavel_mv": AL["aos800_menos_estavel"],
    },
    "final": {
        "entrada": f"{R['entrada']:%Hh%M}", "fim": f"{R['fim']:%Hh%M}", "minutos": R["minutos"],
        "leituras": R["n"], "descartadas": R["descartadas"], "descartadas_pct": 100 * R["fracao"], "seguidas": R["seguidas"],
        "ph_juntas": R["ph_juntas"], "ph_sozinha": R["ph_sozinha"],
        "estimativa_min": R["estimativa_min"], "estimativa_max": R["estimativa_max"],
        "com_sensor_ligado": R["n_pegou"], "desvio_com_sensor_ligado": abs(R["desvio_pegou"]),
        "maior_desvio_descartadas": R["maior_desvio_descartadas"],
        "condutividade": R["cond"], "avisos": R["avisos"], "intervalo_s": R["intervalo_s"], "degraus": R["degraus"],
        "espalhamento_juntas_mv": R["esp_juntas"], "espalhamento_sozinha_mv": R["esp_sozinha"],
        "trecho_descartado_s": (C.ANTES_MS + R["duracao_avisada"] + C.DEPOIS_MS) / 1000,
        "logo_depois_n": R["n_logo_depois"], "logo_depois_diferenca": abs(R["ph_restantes"] - R["ph_logo_depois"]),
        "afastadas": R["n_afastadas"], "afastada_ph": R["afastada_ph"], "afastada_fase_s": R["afastada_fase_s"],
    },
}


def arredondar(x):
    if isinstance(x, dict):
        return {k: arredondar(v) for k, v in x.items()}
    return round(float(x), 4) if isinstance(x, float) or hasattr(x, "dtype") else x


(TUTORIAL / "ensaio-2026-12-03.json").write_text(json.dumps(arredondar(dados), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for origem, destino in (
    ("f5-resposta-do-sensor.png", "ensaio_resposta.png"),
    ("f6-3v3-e-gpio32.png", "ensaio_alimentacao.png"),
    ("f7-antes-e-depois-da-correcao.png", "ensaio_antes_e_depois.png"),
    ("f8-ph-por-fase.png", "ensaio_ph_por_fase.png"),
):
    shutil.copyfile(AQUI / "figuras" / origem, TUTORIAL / destino)
print("escrito em", TUTORIAL)
