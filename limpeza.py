# Módulo que percorre a pasta, simula ou aplica a limpeza e guarda o resultado (RF2, RF3, RF5 e RF6).

import os                                  # os.walk percorre as pastas
import time                                # time.time() dá a hora atual em segundos
from dataclasses import dataclass, field   # cria a classe de resultado sem código repetitivo
from pathlib import Path                   # manipulação de caminhos

from filtros import e_antigo, e_perigosa   # regras de pasta perigosa e de arquivo antigo


class PastaRecusada(Exception):  # erro próprio, lançado quando a pasta é considerada perigosa
    pass  # não precisa de nada além do nome


@dataclass  # gera automaticamente o construtor e a representação da classe
class Resultado:  # guarda tudo o que a limpeza encontrou
    raiz: Path                    # pasta que foi analisada
    dias: int                     # idade mínima, em dias, dos arquivos selecionados
    aplicado: bool                # True se a limpeza foi real, False se foi simulação
    arquivos: int = 0             # quantidade de arquivos selecionados (apagados ou a apagar)
    bytes_total: int = 0          # soma do tamanho desses arquivos, em bytes
    ignorados: list = field(default_factory=list)  # lista de tuplas (caminho, motivo) dos itens ignorados


def varrer(raiz, dias=7, aplicar=False, agora=None):  # percorre a pasta e seleciona, simula ou apaga os arquivos antigos
    raiz = Path(raiz).resolve()  # transforma em caminho absoluto com atalhos resolvidos
    motivo = e_perigosa(raiz)  # verifica se a pasta é perigosa ANTES de qualquer ação (RF4)
    if motivo:  # se existir motivo, a pasta foi recusada
        raise PastaRecusada(f"{raiz}: {motivo}")  # interrompe sem apagar nada
    if agora is None:  # se ninguém informou a hora de referência
        agora = time.time()  # usa a hora atual
    resultado = Resultado(raiz=raiz, dias=dias, aplicado=aplicar)  # cria o objeto que vai guardar o resultado

    for pasta_atual, subpastas, nomes in os.walk(raiz, followlinks=False):  # percorre a árvore sem seguir pastas que são links (RF5)
        for subpasta in subpastas:  # examina cada subpasta encontrada
            if (Path(pasta_atual) / subpasta).is_symlink():  # se a subpasta for um link simbólico
                resultado.ignorados.append((Path(pasta_atual) / subpasta, "link simbólico, não seguido"))  # registra como ignorada; o os.walk já não entra nela
        for nome in nomes:  # examina cada arquivo encontrado na pasta atual
            caminho = Path(pasta_atual) / nome  # monta o caminho completo do arquivo
            if caminho.is_symlink():  # se for um link simbólico
                resultado.ignorados.append((caminho, "link simbólico, não seguido"))  # registra como ignorado
                continue  # pula para o próximo arquivo sem apagar o link nem o alvo dele
            try:  # tenta ler as informações do arquivo
                info = caminho.stat()  # lê tamanho e data de modificação
            except OSError as erro:  # o arquivo pode ter sumido ou estar sem acesso
                resultado.ignorados.append((caminho, f"sem acesso: {erro.strerror}"))  # registra o motivo
                continue  # segue para o próximo arquivo
            if not e_antigo(info.st_mtime, dias, agora):  # o arquivo é recente demais para ser selecionado
                continue  # ignora e segue em frente
            if aplicar:  # a opção --aplicar foi informada, então a limpeza é real (RF3)
                try:  # tenta apagar o arquivo
                    caminho.unlink()  # remove o arquivo do disco
                except OSError as erro:  # arquivo em uso ou sem permissão (RF6)
                    resultado.ignorados.append((caminho, f"em uso ou sem permissão: {erro.strerror}"))  # registra e continua
                    continue  # não conta como apagado
            resultado.arquivos += 1  # soma mais um arquivo selecionado
            resultado.bytes_total += info.st_size  # soma o tamanho do arquivo ao total
    return resultado  # devolve o resultado completo
