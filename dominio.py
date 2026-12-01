"""Entidades e valores do domínio musical, sem dependência de interface ou áudio."""

from dataclasses import dataclass
from typing import List, Optional

BPM_PADRAO = 120
BPM_MINIMO = 10

VOLUME_MAXIMO = 127
VOLUME_PAUSA = 0

DURACAO_PADRAO_BEATS = 1.0
SEMITONS_POR_OITAVA = 12
QUANTIDADE_INSTRUMENTOS_MIDI = 128

INSTRUMENTO_PIANO = 0
INSTRUMENTO_CRAVO = 6
INSTRUMENTO_DULCIMER = 15
INSTRUMENTO_ORGAO = 20
INSTRUMENTO_VIOLAO = 24
INSTRUMENTO_FAGOTE = 70
INSTRUMENTO_STEEL_DRUMS = 114


@dataclass(frozen=True)
class ConfiguracaoVoz:
    """Valores iniciais imutáveis para manter a configuração-base de cada voz."""

    oitava: int
    volume: int
    instrumento: int


CONFIGURACOES_PADRAO_DAS_VOZES = (
    ConfiguracaoVoz(oitava=6, volume=100, instrumento=INSTRUMENTO_CRAVO),
    ConfiguracaoVoz(oitava=5, volume=80, instrumento=INSTRUMENTO_ORGAO),
    ConfiguracaoVoz(oitava=4, volume=60, instrumento=INSTRUMENTO_PIANO),
    ConfiguracaoVoz(oitava=3, volume=40, instrumento=INSTRUMENTO_FAGOTE),
)
MAXIMO_DE_VOZES = len(CONFIGURACOES_PADRAO_DAS_VOZES)


@dataclass(frozen=True)
class EventoMusical:
    """Evento de valor imutável; `nota_midi=None` representa uma pausa."""

    nota_midi: Optional[int]
    duracao_beats: float
    volume: int
    instrumento: int

    @property
    def eh_pausa(self) -> bool:
        return self.nota_midi is None


class Voz:
    """Agrupa os eventos e a configuração de uma única linha musical."""

    def __init__(self, id_voz: int, configuracao: ConfiguracaoVoz,
                 atraso_inicial_beats: int = 0):
        self.id_voz = id_voz
        self.configuracao = configuracao
        self.atraso_inicial_beats = atraso_inicial_beats
        self.eventos: List[EventoMusical] = []

    def adicionar_evento(self, evento: EventoMusical):
        """Centraliza a inclusão de eventos na voz."""
        self.eventos.append(evento)


class Musica:
    """Raiz do modelo: mantém as vozes e controla o andamento global."""

    def __init__(self, bpm_global: int = BPM_PADRAO):
        self.bpm_global = bpm_global
        self.vozes: List[Voz] = []

    def adicionar_voz(self, voz: Voz):
        self.vozes.append(voz)

    def aumentar_bpm(self, passo: int):
        self.bpm_global += passo

    def diminuir_bpm(self, passo: int):
        self.bpm_global = max(BPM_MINIMO, self.bpm_global - passo)
