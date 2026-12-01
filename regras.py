"""Regras extensíveis para converter caracteres em alterações e eventos musicais."""

from abc import ABC, abstractmethod
from typing import List, NamedTuple, Optional

from dominio import (
    DURACAO_PADRAO_BEATS,
    INSTRUMENTO_DULCIMER,
    INSTRUMENTO_STEEL_DRUMS,
    INSTRUMENTO_VIOLAO,
    QUANTIDADE_INSTRUMENTOS_MIDI,
    SEMITONS_POR_OITAVA,
    VOLUME_MAXIMO,
    VOLUME_PAUSA,
    EventoMusical,
    Musica,
    Voz,
)

NOTAS_BASE = {'C': 12, 'D': 14, 'E': 16, 'F': 17, 'G': 19, 'A': 21, 'B': 23}
ACIDENTES = {'#': 1, 'b': -1}
SEPARADOR_DE_DURACAO = ':'
DURACOES = {'1': 4.0, '2': 2.0, '3': 1.0, '4': 0.5, '5': 0.25, '6': 0.125, '7': 0.0625}

PASSO_BPM = 10
DIGITOS_IMPARES = "13579"
DIGITOS_PARES = "02468"


class ResultadoRegra(NamedTuple):
    caracteres_consumidos: int = 1
    gerou_nota: bool = False


SEM_NOTA = ResultadoRegra()


class ContextoDeLinha:
    """Encapsula o estado mutável de leitura de uma voz e o acesso à música."""

    def __init__(self, voz: Voz, musica: Musica):
        self._voz = voz
        self._musica = musica
        self.oitava = voz.configuracao.oitava
        self.volume = voz.configuracao.volume
        self.instrumento = voz.configuracao.instrumento
        self.ultima_nota_midi: Optional[int] = None
        self.anterior_foi_nota = False

    def subir_oitava(self):
        self.oitava += 1

    def descer_oitava(self):
        self.oitava -= 1

    def dobrar_volume(self):
        self.volume = min(VOLUME_MAXIMO, self.volume * 2)

    def trocar_instrumento(self, instrumento: int):
        self.instrumento = instrumento % QUANTIDADE_INSTRUMENTOS_MIDI

    def somar_ao_instrumento(self, incremento: int):
        self.trocar_instrumento(self.instrumento + incremento)

    def aumentar_bpm(self, passo: int):
        self._musica.aumentar_bpm(passo)

    def diminuir_bpm(self, passo: int):
        self._musica.diminuir_bpm(passo)

    def pode_repetir_nota(self) -> bool:
        return self.anterior_foi_nota and self.ultima_nota_midi is not None

    def registrar_nota(self, nota_midi: int, duracao_beats: float):
        self._adicionar_evento(nota_midi, duracao_beats, self.volume)
        self.ultima_nota_midi = nota_midi

    def repetir_ultima_nota(self):
        self._adicionar_evento(self.ultima_nota_midi, DURACAO_PADRAO_BEATS, self.volume)

    def registrar_pausa(self):
        self._adicionar_evento(None, DURACAO_PADRAO_BEATS, VOLUME_PAUSA)

    def _adicionar_evento(self, nota_midi: Optional[int], duracao_beats: float, volume: int):
        self._voz.adicionar_evento(
            EventoMusical(nota_midi, duracao_beats, volume, self.instrumento)
        )


class Regra(ABC):
    """Contrato polimórfico que permite adicionar regras sem mudar o interpretador."""

    simbolos = ""

    def reconhece(self, caractere: str) -> bool:
        return caractere in self.simbolos

    @abstractmethod
    def aplicar(self, contexto: ContextoDeLinha, linha: str, posicao: int) -> ResultadoRegra:
        """Aplica a regra ao caractere em `posicao` e informa quantos caracteres consumiu."""


class RegraNota(Regra):
    """Interpreta notas e seus modificadores locais de acidente e duração."""

    simbolos = "".join(NOTAS_BASE)

    def aplicar(self, contexto, linha, posicao):
        cursor = posicao
        acidente = 0
        duracao = DURACAO_PADRAO_BEATS

        if self._ha_acidente(linha, cursor):
            acidente = ACIDENTES[linha[cursor + 1]]
            cursor += 1
        if self._ha_duracao(linha, cursor):
            duracao = DURACOES[linha[cursor + 2]]
            cursor += 2

        nota_midi = (NOTAS_BASE[linha[posicao]]
                     + contexto.oitava * SEMITONS_POR_OITAVA
                     + acidente)
        contexto.registrar_nota(nota_midi, duracao)
        return ResultadoRegra(caracteres_consumidos=cursor - posicao + 1, gerou_nota=True)

    @staticmethod
    def _ha_acidente(linha: str, cursor: int) -> bool:
        return cursor + 1 < len(linha) and linha[cursor + 1] in ACIDENTES

    @staticmethod
    def _ha_duracao(linha: str, cursor: int) -> bool:
        return (cursor + 2 < len(linha)
                and linha[cursor + 1] == SEPARADOR_DE_DURACAO
                and linha[cursor + 2] in DURACOES)


class RegraAumentarBpm(Regra):
    simbolos = ">"

    def aplicar(self, contexto, linha, posicao):
        contexto.aumentar_bpm(PASSO_BPM)
        return SEM_NOTA


class RegraDiminuirBpm(Regra):
    simbolos = "<"

    def aplicar(self, contexto, linha, posicao):
        contexto.diminuir_bpm(PASSO_BPM)
        return SEM_NOTA


class RegraSubirOitava(Regra):
    simbolos = "?"

    def aplicar(self, contexto, linha, posicao):
        contexto.subir_oitava()
        return SEM_NOTA


class RegraDescerOitava(Regra):
    simbolos = "V"

    def aplicar(self, contexto, linha, posicao):
        contexto.descer_oitava()
        return SEM_NOTA


class RegraDobrarVolume(Regra):
    simbolos = " "

    def aplicar(self, contexto, linha, posicao):
        contexto.dobrar_volume()
        return SEM_NOTA


class RegraTrocarInstrumento(Regra):
    def __init__(self, simbolos: str, instrumento: int):
        self.simbolos = simbolos
        self._instrumento = instrumento

    def aplicar(self, contexto, linha, posicao):
        contexto.trocar_instrumento(self._instrumento)
        return SEM_NOTA


class RegraSomarAoInstrumento(Regra):
    simbolos = DIGITOS_PARES

    def aplicar(self, contexto, linha, posicao):
        contexto.somar_ao_instrumento(int(linha[posicao]))
        return SEM_NOTA


class RegraIgnorar(Regra):
    simbolos = "\n#b:"

    def aplicar(self, contexto, linha, posicao):
        return SEM_NOTA


class RegraRepetirOuPausar(Regra):
    """Regra padrão: repete a nota anterior ou, se não houver, gera uma pausa."""

    def reconhece(self, caractere):
        return True

    def aplicar(self, contexto, linha, posicao):
        if contexto.pode_repetir_nota():
            contexto.repetir_ultima_nota()
            return ResultadoRegra(gerou_nota=True)
        contexto.registrar_pausa()
        return SEM_NOTA


def criar_regras_padrao() -> List[Regra]:
    """Monta o conjunto padrão, mantendo a seleção de regras fora do interpretador."""
    return [
        RegraNota(),
        RegraAumentarBpm(),
        RegraDiminuirBpm(),
        RegraSubirOitava(),
        RegraDescerOitava(),
        RegraDobrarVolume(),
        RegraTrocarInstrumento("!", INSTRUMENTO_VIOLAO),
        RegraTrocarInstrumento(",", INSTRUMENTO_STEEL_DRUMS),
        RegraTrocarInstrumento(";" + DIGITOS_IMPARES, INSTRUMENTO_DULCIMER),
        RegraSomarAoInstrumento(),
        RegraIgnorar(),
    ]
