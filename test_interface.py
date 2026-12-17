# Testes da lógica da interface gráfica. Não abrem janela e usam somente a pasta tmp_path do pytest.

import os                        # os.utime para definir datas antigas
import time                      # hora atual para calcular datas
from pathlib import Path         # caminhos

import pytest                    # biblioteca de testes

tkinter = pytest.importorskip("tkinter")  # pula todos estes testes se o tkinter não estiver instalado
import gui                       # módulo da interface, importado depois de confirmar o tkinter

DIA = 86400                      # segundos em um dia


def criar_arquivo(pasta, nome, dias_atras):  # cria um arquivo de teste com data antiga
    pasta.mkdir(parents=True, exist_ok=True)  # cria a pasta se necessário
    arquivo = pasta / nome  # caminho do arquivo
    arquivo.write_bytes(b"x" * 100)  # grava 100 bytes
    antigo = time.time() - dias_atras * DIA  # data no passado
    os.utime(arquivo, (antigo, antigo))  # aplica a data antiga
    return arquivo  # devolve o caminho


@pytest.fixture
def log_isolado(tmp_path, monkeypatch):  # redireciona o log para dentro de tmp_path, para não tocar no log real
    log = tmp_path / "teste.log"  # arquivo de log de teste
    monkeypatch.setattr(gui.relatorio, "LOG_PADRAO", log)  # troca o caminho padrão do log
    return log  # devolve o caminho para os testes que quiserem conferir


def test_simular_nao_apaga(tmp_path, log_isolado):  # simulação devolve código 0 e mantém o arquivo
    pasta = tmp_path / "limpeza"  # pasta de teste
    arquivo = criar_arquivo(pasta, "velho.tmp", 30)  # arquivo antigo
    texto, codigo = gui.executar([pasta], dias=7, aplicar=False)  # roda a simulação
    assert codigo == 0  # sucesso
    assert "SIMULAÇÃO" in texto  # o relatório indica que foi simulação
    assert arquivo.exists()  # nada foi apagado


def test_aplicar_apaga_antigos(tmp_path, log_isolado):  # limpeza real apaga o antigo e mantém o recente
    pasta = tmp_path / "limpeza"  # pasta de teste
    antigo = criar_arquivo(pasta, "velho.tmp", 30)  # arquivo antigo
    recente = criar_arquivo(pasta, "novo.tmp", 1)  # arquivo recente
    texto, codigo = gui.executar([pasta], dias=7, aplicar=True)  # limpeza real
    assert codigo == 0  # sucesso
    assert not antigo.exists()  # o antigo foi apagado
    assert recente.exists()  # o recente foi mantido
    assert "LIMPEZA REAL" in texto  # o relatório indica limpeza real


def test_pasta_perigosa_recusada_sem_apagar(tmp_path, log_isolado):  # raiz do sistema recebe código 2
    texto, codigo = gui.executar([Path(tmp_path.anchor)], dias=7, aplicar=True)  # tenta a raiz com limpeza real
    assert codigo == 2  # código de recusa
    assert "RECUSADA" in texto  # mensagem de recusa
    assert log_isolado.exists()  # a recusa ficou registrada no log de teste


def test_sem_pastas_devolve_codigo_1(log_isolado):  # lista vazia devolve código 1
    texto, codigo = gui.executar([], dias=7, aplicar=False)  # nenhuma pasta
    assert codigo == 1  # nenhuma pasta encontrada
    assert "Nenhuma pasta" in texto  # mensagem adequada
