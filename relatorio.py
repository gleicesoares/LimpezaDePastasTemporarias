# Módulo que monta o relatório mostrado na tela e grava o histórico no arquivo de log (RF7 e RF8).

from datetime import datetime  # pega a data e a hora atuais para o cabeçalho do log
from pathlib import Path       # caminho do arquivo de log

LOG_PADRAO = Path.home() / "limpeza_temp.log"  # arquivo de log na pasta pessoal, fora do projeto


def formatar_tamanho(num_bytes):  # converte um número de bytes para B, KB, MB ou GB (RF7)
    tamanho = float(num_bytes)  # usa número decimal para poder dividir
    for unidade in ["B", "KB", "MB"]:  # unidades que vêm antes do GB
        if tamanho < 1024:  # o valor ainda cabe nesta unidade
            if unidade == "B":  # bytes são sempre inteiros
                return f"{int(tamanho)} B"  # devolve sem casas decimais
            return f"{tamanho:.1f} {unidade}"  # devolve com uma casa decimal
        tamanho /= 1024  # divide por 1024 para subir para a próxima unidade
    return f"{tamanho:.1f} GB"  # se passou de MB, o valor já está em GB


def montar_relatorio(resultado):  # monta o texto do relatório de uma pasta
    modo = "LIMPEZA REAL (arquivos apagados)" if resultado.aplicado else "SIMULAÇÃO (nada foi apagado)"  # texto do modo de execução
    acao = "Arquivos apagados" if resultado.aplicado else "Arquivos que seriam apagados"  # rótulo da quantidade conforme o modo
    linhas = [  # lista com as linhas do relatório
        f"Pasta analisada: {resultado.raiz}",  # pasta usada na varredura
        f"Modo: {modo}",  # modo escolhido
        f"Critério: arquivos com mais de {resultado.dias} dia(s)",  # idade mínima usada
        f"{acao}: {resultado.arquivos}",  # quantidade de arquivos
        f"Espaço: {formatar_tamanho(resultado.bytes_total)}",  # espaço ocupado com unidade adequada
        f"Ignorados: {len(resultado.ignorados)}",  # total de itens ignorados
    ]
    for caminho, motivo in resultado.ignorados:  # percorre cada item ignorado
        linhas.append(f"  - {caminho}: {motivo}")  # mostra o caminho e o motivo
    return "\n".join(linhas)  # junta tudo em um único texto separado por quebras de linha


def gravar_log(texto, arquivo_log=LOG_PADRAO):  # acrescenta o relatório ao log com data e hora (RF8)
    cabecalho = datetime.now().strftime("=== Execução em %d/%m/%Y %H:%M:%S ===")  # monta o cabeçalho com a data e a hora atuais
    with open(arquivo_log, "a", encoding="utf-8") as arquivo:  # abre em modo "a" (acrescentar) para não apagar execuções anteriores
        arquivo.write(f"{cabecalho}\n{texto}\n\n")  # grava cabeçalho, relatório e uma linha em branco
