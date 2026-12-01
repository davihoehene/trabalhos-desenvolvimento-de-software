"""Orquestra a leitura do texto e delega cada caractere às regras configuradas."""

import re
from typing import List, Optional, Tuple

from dominio import CONFIGURACOES_PADRAO_DAS_VOZES, MAXIMO_DE_VOZES, Musica, Voz
from regras import ContextoDeLinha, Regra, RegraRepetirOuPausar, criar_regras_padrao

PADRAO_ATRASO_INICIAL = re.compile(r'^\s*\[(\d+)\]')


class InterpretadorDeTexto:
    """Coordena parsing sem acoplar o fluxo a implementações específicas de regras."""

    def __init__(self, regras: Optional[List[Regra]] = None):
        # A injeção permite estender ou substituir regras sem alterar esta classe.
        self._regras = regras if regras is not None else criar_regras_padrao()
        self._regra_padrao = RegraRepetirOuPausar()

    def processar_texto(self, texto: str, bpm_inicial: int) -> Musica:
        musica = Musica(bpm_global=bpm_inicial)
        linhas = texto.split('\n')[:MAXIMO_DE_VOZES]

        for id_voz, linha in enumerate(linhas):
            atraso_inicial, linha = self._separar_atraso_inicial(linha)
            voz = Voz(id_voz, CONFIGURACOES_PADRAO_DAS_VOZES[id_voz], atraso_inicial)
            self._processar_linha(linha, voz, musica)
            musica.adicionar_voz(voz)

        return musica

    @staticmethod
    def _separar_atraso_inicial(linha: str) -> Tuple[int, str]:
        correspondencia = PADRAO_ATRASO_INICIAL.match(linha)
        if correspondencia is None:
            return 0, linha
        return int(correspondencia.group(1)), linha[correspondencia.end():]

    def _processar_linha(self, linha: str, voz: Voz, musica: Musica):
        """Mantém o estado de cada linha isolado das demais vozes."""
        contexto = ContextoDeLinha(voz, musica)
        posicao = 0
        while posicao < len(linha):
            regra = self._escolher_regra(linha[posicao])
            resultado = regra.aplicar(contexto, linha, posicao)
            contexto.anterior_foi_nota = resultado.gerou_nota
            posicao += resultado.caracteres_consumidos

    def _escolher_regra(self, caractere: str) -> Regra:
        for regra in self._regras:
            if regra.reconhece(caractere):
                return regra
        return self._regra_padrao
