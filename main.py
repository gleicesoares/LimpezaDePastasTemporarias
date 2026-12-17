# Ponto de entrada da ferramenta: lê as opções da linha de comando e coordena a limpeza.

import argparse             # lê as opções passadas na linha de comando
import sys                  # usado para devolver o código de saída ao sistema
from pathlib import Path    # caminhos das pastas informadas pelo usuário

from filtros import e_perigosa          # verifica se uma pasta é perigosa antes de qualquer ação
from limpeza import PastaRecusada, varrer  # varredura e erro de pasta recusada
from localizar import pastas_temporarias   # descobre as pastas temporárias do sistema
from relatorio import LOG_PADRAO, gravar_log, montar_relatorio  # relatório na tela e no log


def montar_parser():  # cria o leitor de opções da linha de comando
    parser = argparse.ArgumentParser(  # cria o analisador de argumentos
        description="Encontra e remove arquivos temporários antigos. Sem --aplicar, apenas simula."  # texto de ajuda geral
    )
    parser.add_argument(  # opção --dias
        "--dias", type=int, default=7,  # número inteiro, padrão 7 dias
        help="seleciona apenas arquivos mais antigos que esta quantidade de dias (padrão: 7)",  # texto de ajuda
    )
    parser.add_argument(  # opção --aplicar
        "--aplicar", action="store_true",  # vira True apenas se a opção for digitada
        help="apaga de verdade os arquivos selecionados (sem esta opção, nada é apagado)",  # texto de ajuda
    )
    parser.add_argument(  # opção --raiz
        "--raiz", default=None,  # padrão None: usar as pastas temporárias do sistema
        help="limpa somente esta pasta, em vez das pastas temporárias do sistema",  # texto de ajuda
    )
    return parser  # devolve o analisador pronto


def main(argv=None):  # função principal; recebe os argumentos (ou usa os da linha de comando se None)
    parser = montar_parser()  # cria o analisador
    args = parser.parse_args(argv)  # lê e valida as opções informadas
    if args.dias < 0:  # número de dias negativo não faz sentido
        parser.error("--dias não pode ser negativo")  # encerra com erro de uso (código 2)

    if args.raiz:  # o usuário escolheu uma pasta específica
        pastas = [Path(args.raiz)]  # usa apenas essa pasta
    else:  # nenhuma pasta foi escolhida
        pastas = pastas_temporarias()  # usa as pastas temporárias do sistema (RF1)
    pastas = [p for p in pastas if p.is_dir()]  # mantém somente as pastas que existem de verdade

    if not pastas:  # nenhuma pasta encontrada
        print("Nenhuma pasta encontrada para limpar.")  # aviso na tela
        return 1  # código de saída 1: nenhuma pasta encontrada

    for pasta in pastas:  # confere TODAS as pastas antes de apagar qualquer arquivo (RF4)
        motivo = e_perigosa(pasta)  # verifica se a pasta é perigosa
        if motivo:  # se for perigosa
            mensagem = f"RECUSADA por segurança: {pasta} ({motivo})"  # texto da recusa
            print(mensagem)  # mostra na tela
            gravar_log(mensagem, LOG_PADRAO)  # registra no log
            return 2  # código de saída 2: pasta recusada por segurança

    relatorios = []  # lista com o relatório de cada pasta
    for pasta in pastas:  # percorre cada pasta válida
        try:  # tenta a varredura
            resultado = varrer(pasta, dias=args.dias, aplicar=args.aplicar)  # simula ou aplica a limpeza
        except PastaRecusada as erro:  # defesa extra caso a pasta seja recusada nesta etapa
            print(f"RECUSADA por segurança: {erro}")  # mostra o motivo
            return 2  # código de saída 2
        relatorios.append(montar_relatorio(resultado))  # adiciona o texto do relatório da pasta

    texto = "\n\n".join(relatorios)  # junta os relatórios de todas as pastas
    print(texto)  # mostra o relatório na tela (RF7)
    gravar_log(texto, LOG_PADRAO)  # grava no histórico com data e hora (RF8)
    return 0  # código de saída 0: sucesso


if __name__ == "__main__":  # executa somente quando o arquivo é rodado diretamente (python main.py)
    sys.exit(main())  # devolve o código retornado por main() ao sistema
