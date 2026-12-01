"""Interface Tkinter e coordenação de entrada, exportação e reprodução."""

import os
import tkinter as tk
from tkinter import filedialog, messagebox

from audio import ControladorDeAudio, ExportadorMIDI
from dominio import BPM_MINIMO, BPM_PADRAO
from interpretador import InterpretadorDeTexto

ARQUIVO_TEMPORARIO_MIDI = "temp_playback.mid"
INTERVALO_VERIFICACAO_AUDIO_MS = 250
FILTRO_TXT = [("Arquivos de Texto", "*.txt")]
FILTRO_MIDI = [("Arquivos MIDI", "*.mid")]


class ErroDeArquivo(Exception):
    pass


class GerenciadorDeArquivos:
    """Mantém a responsabilidade de acesso a texto fora dos componentes de UI."""

    @staticmethod
    def ler_texto(caminho_arquivo: str) -> str:
        try:
            with open(caminho_arquivo, 'r', encoding='utf-8') as arquivo:
                return arquivo.read()
        except (OSError, UnicodeDecodeError) as erro:
            raise ErroDeArquivo(f"Não foi possível ler '{caminho_arquivo}': {erro}") from erro

    @staticmethod
    def guardar_texto(caminho_arquivo: str, conteudo: str):
        try:
            with open(caminho_arquivo, 'w', encoding='utf-8') as arquivo:
                arquivo.write(conteudo)
        except OSError as erro:
            raise ErroDeArquivo(f"Não foi possível guardar '{caminho_arquivo}': {erro}") from erro


class InterfaceGeradorMusical:
    """Apresenta a aplicação e coordena serviços recebidos por injeção."""

    def __init__(self, root, interpretador=None, exportador=None, audio=None):
        self.root = root
        self.root.title("Gerador de Música")
        self.root.geometry("600x500")

        self.interpretador = interpretador or InterpretadorDeTexto()
        self.exportador = exportador or ExportadorMIDI()
        self.audio = audio or ControladorDeAudio()
        self._id_verificacao_audio = None

        self._construir_interface()

    def _construir_interface(self):
        """Decompõe a montagem da UI em áreas para manter cada etapa coesa."""
        self._construir_barra_de_acoes()
        self._construir_configuracao_global()
        self._construir_area_de_texto()
        self._construir_controles_de_reproducao()
        self._construir_barra_de_estado()

    def _construir_barra_de_acoes(self):
        frame = tk.Frame(self.root)
        frame.pack(pady=10)
        tk.Button(frame, text="Abrir TXT", command=self.abrir_txt).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Guardar TXT", command=self.guardar_txt).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Exportar MIDI", command=self.exportar_midi).pack(side=tk.LEFT, padx=5)

    def _construir_configuracao_global(self):
        frame = tk.Frame(self.root)
        frame.pack(pady=5)
        tk.Label(frame, text="BPM Inicial Global:").pack(side=tk.LEFT)
        self.entrada_bpm = tk.Entry(frame, width=5)
        self.entrada_bpm.insert(0, str(BPM_PADRAO))
        self.entrada_bpm.pack(side=tk.LEFT, padx=5)

        info_vozes = "(V0: Oit6/Cravo | V1: Oit5/Órgão | V2: Oit4/Piano | V3: Oit3/Fagote)"
        tk.Label(self.root, text=info_vozes, fg="gray").pack()

    def _construir_area_de_texto(self):
        self.area_texto = tk.Text(self.root, height=15, width=70)
        self.area_texto.pack(pady=10)

    def _construir_controles_de_reproducao(self):
        frame = tk.Frame(self.root)
        frame.pack(pady=10)
        tk.Button(frame, text="GERAR E TOCAR", command=self.tocar_audio,
                  bg="lightblue").pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="PARAR", command=self.parar_audio,
                  bg="lightcoral").pack(side=tk.LEFT, padx=5)

    def _construir_barra_de_estado(self):
        self.label_estado = tk.Label(self.root, text="Estado: Pronto.", fg="blue")
        self.label_estado.pack(side=tk.BOTTOM, pady=10)

    def _definir_estado(self, mensagem: str):
        self.label_estado.config(text=mensagem)

    def _informar_erro(self, titulo: str, erro: Exception):
        messagebox.showerror(titulo, str(erro))
        self._definir_estado(f"Erro: {titulo}.")

    def _ler_bpm(self) -> int:
        try:
            bpm = int(self.entrada_bpm.get())
        except ValueError:
            return BPM_PADRAO
        return bpm if bpm >= BPM_MINIMO else BPM_PADRAO

    def _obter_musica_processada(self):
        texto = self.area_texto.get("1.0", tk.END).strip()
        return self.interpretador.processar_texto(texto, self._ler_bpm())

    def abrir_txt(self):
        caminho = filedialog.askopenfilename(filetypes=FILTRO_TXT)
        if not caminho:
            return
        try:
            conteudo = GerenciadorDeArquivos.ler_texto(caminho)
        except ErroDeArquivo as erro:
            self._informar_erro("Falha ao abrir o arquivo", erro)
            return
        self.area_texto.delete("1.0", tk.END)
        self.area_texto.insert(tk.END, conteudo)
        self._definir_estado(f"Carregado: {os.path.basename(caminho)}")

    def guardar_txt(self):
        caminho = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=FILTRO_TXT)
        if not caminho:
            return
        try:
            GerenciadorDeArquivos.guardar_texto(caminho, self.area_texto.get("1.0", tk.END))
        except ErroDeArquivo as erro:
            self._informar_erro("Falha ao guardar o arquivo", erro)
            return
        self._definir_estado("Ficheiro TXT guardado com sucesso.")

    def exportar_midi(self):
        caminho = filedialog.asksaveasfilename(defaultextension=".mid", filetypes=FILTRO_MIDI)
        if not caminho:
            return
        try:
            self.exportador.gerar_arquivo(self._obter_musica_processada(), caminho)
        except OSError as erro:
            self._informar_erro("Falha ao exportar o MIDI", erro)
            return
        self._definir_estado("Ficheiro MIDI exportado com sucesso.")

    def tocar_audio(self):
        self.parar_audio()
        try:
            self.exportador.gerar_arquivo(self._obter_musica_processada(),
                                          ARQUIVO_TEMPORARIO_MIDI)
        except OSError as erro:
            self._informar_erro("Falha ao gerar o áudio", erro)
            return
        if not self.audio.tocar(ARQUIVO_TEMPORARIO_MIDI):
            self._definir_estado("Não foi possível reproduzir o áudio.")
            return
        self._definir_estado("A reproduzir áudio...")
        self._agendar_verificacao_do_audio()

    def parar_audio(self):
        self._cancelar_verificacao_do_audio()
        self.audio.parar()
        self._definir_estado("Reprodução parada.")

    def _agendar_verificacao_do_audio(self):
        self._id_verificacao_audio = self.root.after(
            INTERVALO_VERIFICACAO_AUDIO_MS, self._verificar_fim_do_audio)

    def _cancelar_verificacao_do_audio(self):
        if self._id_verificacao_audio is not None:
            self.root.after_cancel(self._id_verificacao_audio)
            self._id_verificacao_audio = None

    def _verificar_fim_do_audio(self):
        if self.audio.esta_tocando():
            self._agendar_verificacao_do_audio()
            return
        self._id_verificacao_audio = None
        self._definir_estado("Reprodução concluída.")


if __name__ == "__main__":
    janela = tk.Tk()
    app = InterfaceGeradorMusical(janela)
    janela.mainloop()
