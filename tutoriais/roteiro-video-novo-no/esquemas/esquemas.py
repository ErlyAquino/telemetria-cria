"""Esquemas de montagem (Fritzing) do roteiro em vídeo "Do servidor ao primeiro sensor": ESP32 e potenciômetro.

    python esquemas.py              -> saida/*.fzz + *.png  (precisa de sessão gráfica para o Fritzing)
    python esquemas.py --sem-export -> só os .fzz

Usa o gerador de esquemas do repositório claudin-rob (fzgen.py e export.py), o mesmo das aulas, para as
imagens saírem no mesmo estilo. O claudin-rob é procurado ao lado do telemetria-cria; outro lugar, na
variável CLAUDIN_ROB. As peças extras (ESP32 DevKit V1) vêm de claudin-rob/ferramentas/fritzing/user-parts.

Trilhas de baixo da protoboard: W (linha vermelha) = 3V3 do ESP32, X (linha azul) = GND.
"""
import os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
CLAUDIN_ROB = os.environ.get("CLAUDIN_ROB") or os.path.abspath(os.path.join(AQUI, "../../../../claudin-rob"))
sys.path.insert(0, os.path.join(CLAUDIN_ROB, "aula-ads1115", "esquemas"))
from fzgen import *
from export import export

ESP32 = "esp32_p30_w11_9de09df6ee672a047957b8e804927eb5_1"
HALF = "13f88e58b86d08d73d112f0fb05e6968"
POT = "3234DFDC00PotentiometerModuleID"
LARANJA_3V3 = "#ff7033"
SAIDA = os.path.join(AQUI, "saida")


def base():
    """ESP32 ao lado da protoboard de 400 furos, com o 3V3 na trilha W e o GND na trilha X."""
    sk = Sketch()
    p = sk.add(Part(ESP32, "ESP32 DevKit V1", 0, 40))
    bb = sk.add(Part(HALF, "Protoboard", 180, 30))
    sk.wire(p, "3V3", bb, "pin3W", LARANJA_3V3)
    sk.wire(p, "connector1", bb, "pin3X", PRETO)        # GND
    return sk, p, bb


def e1():
    """Passo 1: só a alimentação."""
    sk, p, bb = base()
    return sk.save(SAIDA, "01_alimentacao")


def e2():
    """Passo 2: o potenciômetro. Extremos nas trilhas, pino do meio (cursor) no D34."""
    sk, p, bb = base()
    pot = sk.add(Part(POT, "Potenciômetro 10 kΩ", 0, 0))
    sk.mount(pot, "leg1", bb, "pin15B", others=[("wiper", "pin17B"), ("leg2", "pin19B")])
    sk.wire(bb, "pin15A", bb, "pin15X", PRETO)
    sk.wire(bb, "pin19A", bb, "pin19W", LARANJA_3V3)
    # O D34 fica do lado de fora da placa: o fio sai para a esquerda, passa por baixo dela e sobe reto até a
    # coluna do pino do meio, sem cobrir os nomes dos pinos, o potenciômetro nem as pontas dos outros fios.
    (x1, y1), (x2, y2) = p.pin(p.by_name("D34")), bb.pin("pin17A")
    sk.wire(p, "D34", bb, "pin17A", AMARELO, bend=((-150, 230), (x2 - x1, y2 - y1 + 230)))
    return sk.save(SAIDA, "02_potenciometro")


TODOS = (e1, e2)

if __name__ == "__main__":
    os.makedirs(SAIDA, exist_ok=True)
    for f in os.listdir(SAIDA):
        os.remove(os.path.join(SAIDA, f))
    for fn in TODOS:
        print("gerado", fn())
    if "--sem-export" not in sys.argv:
        for p in export(SAIDA):
            print("png", p, os.path.getsize(p) // 1024, "KB")
