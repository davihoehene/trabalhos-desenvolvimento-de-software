import os
import tempfile
import unittest
from unittest.mock import patch

from audio import ExportadorMIDI
from dominio import INSTRUMENTO_CRAVO, Musica
from interpretador import InterpretadorDeTexto


class TestExportadorMIDI(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = os.path.join(self.pasta.name, "saida.mid")

    def tearDown(self):
        self.pasta.cleanup()

    def exportar(self, texto, bpm=120):
        musica = InterpretadorDeTexto().processar_texto(texto, bpm)
        with patch("audio.MIDIFile") as classe_midi:
            ExportadorMIDI().gerar_arquivo(musica, self.caminho)
        return classe_midi, classe_midi.return_value

    def test_uma_faixa_por_voz_e_tempo_definido_no_inicio(self):
        classe_midi, midi = self.exportar("C\nD", bpm=90)
        classe_midi.assert_called_once_with(2)
        midi.addTempo.assert_called_once_with(0, 0, 90)

    def test_pausa_avanca_o_tempo_sem_gerar_nota(self):
        _, midi = self.exportar("Cx xC")
        self.assertEqual(midi.addNote.call_count, 3)
        tempos = [chamada.args[3] for chamada in midi.addNote.call_args_list]
        self.assertEqual(tempos, [0.0, 1.0, 3.0])

    def test_atraso_inicial_desloca_a_primeira_nota(self):
        _, midi = self.exportar("C\n[4] E")
        primeira_nota_da_voz_1 = [c for c in midi.addNote.call_args_list if c.args[0] == 1][0]
        self.assertEqual(primeira_nota_da_voz_1.args[3], 4.0)

    def test_troca_de_instrumento_gera_program_change_no_instante_certo(self):
        _, midi = self.exportar("CD!E")
        midi.addProgramChange.assert_any_call(0, 0, 0, INSTRUMENTO_CRAVO)
        midi.addProgramChange.assert_any_call(0, 0, 2.0, 24)
        self.assertEqual(midi.addProgramChange.call_count, 2)

    def test_sem_vozes_nao_gera_arquivo(self):
        with patch("audio.MIDIFile") as classe_midi:
            ExportadorMIDI().gerar_arquivo(Musica(), self.caminho)
        classe_midi.assert_not_called()
        self.assertFalse(os.path.exists(self.caminho))

    def test_erro_de_gravacao_chega_ao_chamador(self):
        musica = InterpretadorDeTexto().processar_texto("C", 120)
        caminho_invalido = os.path.join(self.pasta.name, "inexistente", "saida.mid")
        with patch("audio.MIDIFile"):
            with self.assertRaises(OSError):
                ExportadorMIDI().gerar_arquivo(musica, caminho_invalido)


if __name__ == "__main__":
    unittest.main()
