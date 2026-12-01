import unittest

from dominio import (
    BPM_MINIMO,
    INSTRUMENTO_CRAVO,
    INSTRUMENTO_DULCIMER,
    INSTRUMENTO_ORGAO,
    INSTRUMENTO_STEEL_DRUMS,
    INSTRUMENTO_VIOLAO,
    MAXIMO_DE_VOZES,
    VOLUME_MAXIMO,
)
from interpretador import InterpretadorDeTexto
from regras import Regra, ResultadoRegra, SEM_NOTA, criar_regras_padrao


def interpretar(texto, bpm=120):
    return InterpretadorDeTexto().processar_texto(texto, bpm)


def notas(voz):
    return [evento.nota_midi for evento in voz.eventos]


class TestNotasAcidentesEDuracoes(unittest.TestCase):
    def test_do_central_e_60_na_oitava_4(self):
        voz_oitava_4 = interpretar("\n\nC").vozes[2]
        self.assertEqual(notas(voz_oitava_4), [60])

    def test_acidentes_e_duracoes(self):
        voz = interpretar("C#:4 Db:2").vozes[0]
        sons = [e for e in voz.eventos if not e.eh_pausa]
        self.assertEqual([e.nota_midi for e in sons], [85, 85])
        self.assertEqual([e.duracao_beats for e in sons], [0.5, 2.0])

    def test_duracao_invalida_mantem_duracao_padrao(self):
        voz = interpretar("C:9").vozes[0]
        self.assertEqual(voz.eventos[0].duracao_beats, 1.0)

    def test_nota_no_fim_da_linha_nao_quebra(self):
        self.assertEqual(notas(interpretar("C#").vozes[0]), [85])
        self.assertEqual(notas(interpretar("C:").vozes[0]), [84])


class TestPolifonia(unittest.TestCase):
    def test_atraso_inicial_por_voz(self):
        musica = interpretar("C\n[2] E")
        self.assertEqual(musica.vozes[0].atraso_inicial_beats, 0)
        self.assertEqual(musica.vozes[1].atraso_inicial_beats, 2)
        self.assertEqual(len(musica.vozes[1].eventos), 1)

    def test_linhas_apos_a_quarta_sao_ignoradas(self):
        musica = interpretar("C\nD\nE\nF\nG\nA")
        self.assertEqual(len(musica.vozes), MAXIMO_DE_VOZES)

    def test_configuracao_inicial_de_cada_voz(self):
        musica = interpretar("C\nC\nC\nC")
        self.assertEqual([voz.eventos[0].nota_midi for voz in musica.vozes],
                         [84, 72, 60, 48])
        self.assertEqual([voz.eventos[0].volume for voz in musica.vozes],
                         [100, 80, 60, 40])


class TestRepeticaoEPausa(unittest.TestCase):
    def test_x_repete_a_nota_e_depois_do_espaco_vira_pausa(self):
        voz = interpretar("Cx x").vozes[0]
        self.assertEqual(notas(voz), [84, 84, None])
        self.assertEqual(voz.eventos[1].volume, 100)
        self.assertEqual(voz.eventos[2].volume, 0)

    def test_simbolo_sem_nota_anterior_vira_pausa(self):
        voz = interpretar("x").vozes[0]
        self.assertTrue(voz.eventos[0].eh_pausa)
        self.assertEqual(voz.eventos[0].duracao_beats, 1.0)

    def test_repeticoes_encadeadas(self):
        self.assertEqual(notas(interpretar("Cxx").vozes[0]), [84, 84, 84])


class TestVolumeOitavaEBpm(unittest.TestCase):
    def test_espaco_dobra_o_volume_com_teto(self):
        voz = interpretar("C C").vozes[0]
        self.assertEqual([e.volume for e in voz.eventos], [100, VOLUME_MAXIMO])

    def test_subir_e_descer_oitava(self):
        voz = interpretar("C?C VVC").vozes[0]
        self.assertEqual(notas(voz), [84, 96, 72])

    def test_bpm_aumenta_e_diminui_de_10_em_10(self):
        self.assertEqual(interpretar(">>", 120).bpm_global, 140)
        self.assertEqual(interpretar("<", 120).bpm_global, 110)

    def test_bpm_tem_minimo(self):
        self.assertEqual(interpretar("<<<<<<<<<<", 20).bpm_global, BPM_MINIMO)


class TestInstrumentos(unittest.TestCase):
    def test_troca_de_instrumento(self):
        voz = interpretar("C!D,E;F2G").vozes[0]
        self.assertEqual([e.instrumento for e in voz.eventos],
                         [INSTRUMENTO_CRAVO, INSTRUMENTO_VIOLAO, INSTRUMENTO_STEEL_DRUMS,
                          INSTRUMENTO_DULCIMER, 17])

    def test_digito_impar_escolhe_dulcimer(self):
        voz = interpretar("3C").vozes[0]
        self.assertEqual(voz.eventos[0].instrumento, INSTRUMENTO_DULCIMER)

    def test_digito_par_soma_ao_instrumento_da_voz(self):
        voz = interpretar("\n4C").vozes[1]
        self.assertEqual(voz.eventos[0].instrumento, INSTRUMENTO_ORGAO + 4)

    def test_soma_de_instrumento_da_a_volta_em_128(self):
        voz = interpretar("\n\n\n" + "8" * 20 + "C").vozes[3]
        self.assertEqual(voz.eventos[0].instrumento, (70 + 8 * 20) % 128)


class TestExtensibilidade(unittest.TestCase):
    def test_nova_regra_nao_exige_alterar_o_interpretador(self):
        class RegraSubirDuasOitavas(Regra):
            simbolos = "^"

            def aplicar(self, contexto, linha, posicao):
                contexto.subir_oitava()
                contexto.subir_oitava()
                return SEM_NOTA

        regras = criar_regras_padrao() + [RegraSubirDuasOitavas()]
        musica = InterpretadorDeTexto(regras).processar_texto("^C", 120)
        self.assertEqual(notas(musica.vozes[0]), [84 + 24])

    def test_resultado_padrao_consome_um_caractere_sem_nota(self):
        self.assertEqual(SEM_NOTA, ResultadoRegra(1, False))


if __name__ == "__main__":
    unittest.main()
