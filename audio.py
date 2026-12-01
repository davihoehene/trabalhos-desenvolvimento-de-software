"""Adaptadores para exportação MIDI e controle de reprodução de áudio."""

from midiutil import MIDIFile
import pygame

from dominio import EventoMusical, Musica, Voz

TEMPO_INICIAL_BEATS = 0


class ExportadorMIDI:
    """Traduz o modelo de domínio para MIDI, isolando a biblioteca externa."""

    def gerar_arquivo(self, musica: Musica, caminho_arquivo: str):
        if not musica.vozes:
            return

        midi = MIDIFile(len(musica.vozes))
        midi.addTempo(0, TEMPO_INICIAL_BEATS, musica.bpm_global)

        for voz in musica.vozes:
            self._adicionar_voz(midi, voz)

        self._gravar(midi, caminho_arquivo)

    def _adicionar_voz(self, midi: MIDIFile, voz: Voz):
        faixa = canal = voz.id_voz
        instrumento_corrente = voz.configuracao.instrumento
        tempo_atual = float(voz.atraso_inicial_beats)

        midi.addTrackName(faixa, TEMPO_INICIAL_BEATS, f"Voz {faixa}")
        midi.addProgramChange(faixa, canal, TEMPO_INICIAL_BEATS, instrumento_corrente)

        for evento in voz.eventos:
            if evento.instrumento != instrumento_corrente:
                instrumento_corrente = evento.instrumento
                midi.addProgramChange(faixa, canal, tempo_atual, instrumento_corrente)
            self._adicionar_nota_se_nao_for_pausa(midi, faixa, canal, evento, tempo_atual)
            tempo_atual += evento.duracao_beats

    @staticmethod
    def _adicionar_nota_se_nao_for_pausa(midi: MIDIFile, faixa: int, canal: int,
                                         evento: EventoMusical, tempo: float):
        if not evento.eh_pausa:
            midi.addNote(faixa, canal, evento.nota_midi, tempo,
                         evento.duracao_beats, evento.volume)

    @staticmethod
    def _gravar(midi: MIDIFile, caminho_arquivo: str):
        with open(caminho_arquivo, "wb") as arquivo_saida:
            midi.writeFile(arquivo_saida)


class ControladorDeAudio:
    """Concentra as operações do mixer para separar áudio da interface gráfica."""

    def __init__(self):
        pygame.mixer.init()

    def tocar(self, caminho_arquivo: str) -> bool:
        try:
            pygame.mixer.music.load(caminho_arquivo)
            pygame.mixer.music.play()
        except (pygame.error, OSError) as erro:
            print(f"Erro ao reproduzir áudio: {erro}")
            return False
        return True

    def esta_tocando(self) -> bool:
        return bool(pygame.mixer.music.get_busy())

    def parar(self):
        if self.esta_tocando():
            pygame.mixer.music.stop()
