# Interface gráfica da ferramenta de limpeza, feita com tkinter (biblioteca padrão, sem instalar nada).

import threading                                   # roda a limpeza em segundo plano para a janela não travar
import tkinter as tk                               # biblioteca gráfica padrão do Python
from pathlib import Path                           # caminhos das pastas escolhidas
from tkinter import filedialog, messagebox, scrolledtext, ttk  # caixas de diálogo, área de texto e widgets modernos

import relatorio                                   # acesso ao LOG_PADRAO e às funções de log
from filtros import e_perigosa                     # confere se uma pasta é perigosa antes de apagar
from limpeza import PastaRecusada, varrer          # varredura, simulação e limpeza real
from localizar import pastas_temporarias           # descobre as pastas temporárias do sistema
from relatorio import gravar_log, montar_relatorio # monta o relatório e grava o log


def executar(pastas, dias, aplicar):  # faz o mesmo fluxo da linha de comando e devolve (texto, código de saída)
    if not pastas:  # nenhuma pasta válida foi informada
        return "Nenhuma pasta encontrada para limpar.", 1  # código 1, igual ao main.py
    for pasta in pastas:  # confere TODAS as pastas antes de apagar qualquer arquivo (RF4)
        motivo = e_perigosa(pasta)  # motivo da recusa, ou None se a pasta for segura
        if motivo:  # a pasta é perigosa
            texto = f"RECUSADA por segurança: {pasta} ({motivo})"  # texto da recusa
            gravar_log(texto, relatorio.LOG_PADRAO)  # registra a recusa no log
            return texto, 2  # código 2, igual ao main.py
    relatorios = []  # relatórios de cada pasta
    for pasta in pastas:  # percorre cada pasta válida
        try:  # tenta a varredura
            resultado = varrer(pasta, dias=dias, aplicar=aplicar)  # simula ou apaga
        except PastaRecusada as erro:  # defesa extra caso a pasta seja recusada nesta etapa
            return f"RECUSADA por segurança: {erro}", 2  # devolve o motivo com código 2
        relatorios.append(montar_relatorio(resultado))  # guarda o texto do relatório
    texto = "\n\n".join(relatorios)  # junta os relatórios de todas as pastas
    gravar_log(texto, relatorio.LOG_PADRAO)  # grava no histórico com data e hora (RF8)
    return texto, 0  # código 0: sucesso


class Aplicativo(tk.Tk):  # janela principal da interface
    def __init__(self):  # monta a janela e todos os componentes
        super().__init__()  # inicializa a janela base do tkinter
        self.title("Limpeza de Pastas Temporárias")  # título exibido na barra da janela
        self.geometry("720x520")  # tamanho inicial da janela
        self.minsize(560, 420)  # tamanho mínimo para os botões não sumirem

        self.usar_sistema = tk.BooleanVar(value=True)  # guarda se a limpeza usa as pastas do sistema
        self.caminho = tk.StringVar()  # guarda a pasta escolhida pelo usuário
        self.dias = tk.StringVar(value="7")  # guarda o número de dias, como texto
        self.status = tk.StringVar(value="Pronto. Use Simular antes de apagar.")  # mensagem da barra de status
        self.em_execucao = False  # impede duas limpezas ao mesmo tempo
        self._resultado = None  # recebe (texto, código) da thread de trabalho

        quadro = ttk.Frame(self, padding=12)  # área principal com margem interna
        quadro.pack(fill="both", expand=True)  # ocupa a janela inteira

        ttk.Checkbutton(  # caixa para escolher entre as pastas do sistema e uma pasta própria
            quadro, text="Usar as pastas temporárias do sistema",  # texto da caixa
            variable=self.usar_sistema, command=self._atualizar_campos,  # liga à variável e ao método de atualização
        ).grid(row=0, column=0, columnspan=3, sticky="w")  # ocupa a largura toda

        ttk.Label(quadro, text="Pasta:").grid(row=1, column=0, sticky="w", pady=6)  # rótulo do campo de pasta
        self.entrada = ttk.Entry(quadro, textvariable=self.caminho)  # campo de texto com o caminho
        self.entrada.grid(row=1, column=1, sticky="ew", padx=6)  # estica na horizontal
        self.botao_pasta = ttk.Button(quadro, text="Escolher...", command=self._escolher_pasta)  # abre a seleção de pasta
        self.botao_pasta.grid(row=1, column=2)  # botão à direita do campo

        ttk.Label(quadro, text="Dias:").grid(row=2, column=0, sticky="w", pady=6)  # rótulo do número de dias
        ttk.Spinbox(quadro, from_=0, to=3650, textvariable=self.dias, width=8).grid(row=2, column=1, sticky="w", padx=6)  # caixa numérica de 0 a 3650

        barra_botoes = ttk.Frame(quadro)  # agrupa os dois botões de ação
        barra_botoes.grid(row=3, column=0, columnspan=3, sticky="w", pady=8)  # ocupa a largura toda
        self.botao_simular = ttk.Button(barra_botoes, text="Simular (seguro)", command=lambda: self._iniciar(False))  # simulação, nunca apaga
        self.botao_simular.pack(side="left", padx=(0, 8))  # botão à esquerda
        self.botao_apagar = ttk.Button(barra_botoes, text="Apagar de verdade", command=lambda: self._iniciar(True))  # limpeza real, pede confirmação
        self.botao_apagar.pack(side="left")  # botão ao lado do simular

        self.saida = scrolledtext.ScrolledText(quadro, height=15, wrap="word", state="disabled")  # área com rolagem para o relatório
        self.saida.grid(row=4, column=0, columnspan=3, sticky="nsew", pady=(4, 8))  # ocupa o espaço restante
        quadro.columnconfigure(1, weight=1)  # a coluna do campo de pasta cresce com a janela
        quadro.rowconfigure(4, weight=1)  # a área do relatório cresce com a janela

        ttk.Label(quadro, textvariable=self.status, foreground="gray").grid(row=5, column=0, columnspan=3, sticky="w")  # barra de status

        self._atualizar_campos()  # ajusta o estado inicial dos campos

    def _atualizar_campos(self):  # ativa ou desativa o campo de pasta conforme a caixa de marcação
        estado = "disabled" if self.usar_sistema.get() else "normal"  # estado que os campos devem ter
        self.entrada.configure(state=estado)  # aplica ao campo de texto
        self.botao_pasta.configure(state=estado)  # aplica ao botão de escolher pasta

    def _escolher_pasta(self):  # abre a janela do sistema para escolher uma pasta
        pasta = filedialog.askdirectory(title="Escolha a pasta a limpar")  # devolve "" se o usuário cancelar
        if pasta:  # só atualiza se o usuário escolheu algo
            self.caminho.set(pasta)  # mostra o caminho escolhido no campo

    def _iniciar(self, aplicar):  # valida os dados e começa a análise ou a limpeza
        if self.em_execucao:  # já existe uma execução em andamento
            return  # ignora o clique
        try:  # tenta converter o número de dias
            dias = int(self.dias.get())  # transforma o texto em inteiro
        except ValueError:  # o texto não é um número inteiro
            messagebox.showerror("Dias inválidos", "Digite um número inteiro de dias.")  # avisa o usuário
            return  # não continua
        if dias < 0:  # número negativo não faz sentido
            messagebox.showerror("Dias inválidos", "O número de dias não pode ser negativo.")  # avisa o usuário
            return  # não continua

        if self.usar_sistema.get():  # o usuário quer as pastas temporárias do sistema
            pastas = pastas_temporarias()  # descobre as pastas (RF1)
        else:  # o usuário escolheu uma pasta própria
            caminho = self.caminho.get().strip()  # remove espaços extras do caminho digitado
            if not caminho:  # nenhum caminho informado
                messagebox.showerror("Pasta não escolhida", "Escolha uma pasta ou marque as pastas do sistema.")  # avisa
                return  # não continua
            pastas = [Path(caminho)]  # usa somente a pasta informada (RF9)
        pastas = [p for p in pastas if p.is_dir()]  # mantém apenas pastas que existem de verdade

        if aplicar:  # limpeza real: exige confirmação, porque apagar não tem volta
            lista = "\n".join(str(p) for p in pastas) or "(nenhuma pasta válida)"  # lista as pastas que serão afetadas
            confirmou = messagebox.askyesno(  # caixa de confirmação com "Não" como opção padrão
                "Confirmar limpeza",  # título da caixa
                f"Os arquivos antigos destas pastas serão APAGADOS e não podem ser recuperados:\n\n{lista}\n\nDeseja continuar?",  # texto de aviso
                icon="warning", default="no",  # ícone de aviso e "Não" como padrão
            )
            if not confirmou:  # o usuário cancelou
                self.status.set("Limpeza cancelada.")  # informa na barra de status
                return  # nada é apagado

        self.em_execucao = True  # marca que há uma execução em andamento
        self._definir_botoes("disabled")  # desativa os botões durante a execução
        self.status.set("Analisando, aguarde...")  # informa o que está acontecendo
        self._resultado = None  # limpa o resultado anterior
        threading.Thread(target=self._trabalhar, args=(pastas, dias, aplicar), daemon=True).start()  # roda a limpeza em segundo plano
        self.after(100, self._verificar)  # verifica o andamento a cada 100 ms

    def _trabalhar(self, pastas, dias, aplicar):  # roda em segundo plano; NÃO mexe em widgets, só guarda o resultado
        try:  # protege a thread contra erros inesperados
            self._resultado = executar(pastas, dias, aplicar)  # executa a mesma lógica da linha de comando
        except Exception as erro:  # qualquer erro inesperado
            self._resultado = (f"Erro inesperado: {erro}", None)  # guarda a mensagem sem código de saída

    def _verificar(self):  # roda na janela principal e mostra o resultado quando a thread termina
        if self._resultado is None:  # a thread ainda não terminou
            self.after(100, self._verificar)  # confere de novo daqui a 100 ms
            return  # aguarda a próxima verificação
        texto, codigo = self._resultado  # separa o texto do código de saída
        self._mostrar(texto)  # mostra o relatório na área de texto
        mensagens = {  # mensagem da barra de status para cada código de saída
            0: "Concluído.",  # sucesso
            1: "Nenhuma pasta encontrada.",  # código 1
            2: "Pasta recusada por segurança.",  # código 2
        }
        self.status.set(mensagens.get(codigo, "Erro inesperado. Veja o relatório."))  # usa a mensagem correspondente
        self.em_execucao = False  # libera novas execuções
        self._definir_botoes("normal")  # reativa os botões

    def _mostrar(self, texto):  # escreve o texto na área de relatório, que fica somente leitura
        self.saida.configure(state="normal")  # libera a escrita temporariamente
        self.saida.delete("1.0", "end")  # apaga o conteúdo anterior
        self.saida.insert("end", texto)  # escreve o novo relatório
        self.saida.configure(state="disabled")  # volta para somente leitura

    def _definir_botoes(self, estado):  # ativa ou desativa os dois botões de ação ao mesmo tempo
        self.botao_simular.configure(state=estado)  # aplica ao botão de simulação
        self.botao_apagar.configure(state=estado)  # aplica ao botão de limpeza real


if __name__ == "__main__":  # executa a janela somente quando o arquivo é rodado diretamente
    Aplicativo().mainloop()  # abre a janela e fica esperando as ações do usuário
