# Testes automatizados. Todos criam e apagam arquivos SOMENTE dentro da pasta tmp_path do pytest.

import os                       # os.utime e os.symlink usados nos testes
import time                     # hora atual para calcular datas antigas
from pathlib import Path        # caminhos

import pytest                   # biblioteca de testes e fixture tmp_path

from filtros import e_perigosa  # regra de pasta perigosa
from limpeza import PastaRecusada, varrer  # varredura e erro de recusa
from localizar import pastas_temporarias   # descoberta das pastas temporárias
from relatorio import formatar_tamanho, gravar_log  # formatação e log

DIA = 86400  # quantidade de segundos em um dia


def criar_arquivo(pasta, nome, dias_atras, tamanho=10):  # cria um arquivo de teste com data de modificação no passado
    pasta.mkdir(parents=True, exist_ok=True)  # cria a pasta se ela não existir
    arquivo = pasta / nome  # monta o caminho do arquivo
    arquivo.write_bytes(b"x" * tamanho)  # grava bytes de conteúdo com o tamanho pedido
    antigo = time.time() - dias_atras * DIA  # calcula a data de modificação no passado
    os.utime(arquivo, (antigo, antigo))  # define as datas de acesso e modificação
    return arquivo  # devolve o caminho criado


def test_simulacao_nao_apaga_nada(tmp_path):  # sem --aplicar, o arquivo antigo deve continuar existindo
    raiz = tmp_path / "limpeza"  # pasta de teste dentro de tmp_path
    antigo = criar_arquivo(raiz, "velho.tmp", 30)  # arquivo com 30 dias
    resultado = varrer(raiz, dias=7, aplicar=False)  # roda somente a simulação
    assert antigo.exists()  # o arquivo continua no disco
    assert resultado.arquivos == 1  # mas foi contado como selecionado
    assert resultado.aplicado is False  # e o modo registrado é simulação


def test_aplicar_apaga_so_os_antigos(tmp_path):  # com aplicar=True, apaga antigos e mantém recentes
    raiz = tmp_path / "limpeza"  # pasta de teste
    antigo = criar_arquivo(raiz, "velho.tmp", 30)  # arquivo antigo
    recente = criar_arquivo(raiz, "novo.tmp", 1)  # arquivo de 1 dia, mais novo que o limite de 7 dias
    resultado = varrer(raiz, dias=7, aplicar=True)  # faz a limpeza real
    assert not antigo.exists()  # o antigo foi apagado
    assert recente.exists()  # o recente foi mantido
    assert resultado.arquivos == 1  # apenas um arquivo foi contado


def test_recusa_raiz_pessoal_e_acima_dela(tmp_path):  # regras de pasta perigosa, sem tocar em nenhum arquivo
    assert e_perigosa(Path(tmp_path.anchor)) is not None  # a raiz do sistema é recusada
    assert e_perigosa(Path.home()) is not None  # a pasta pessoal é recusada
    assert e_perigosa(Path.home().parent) is not None  # a pasta acima da pessoal também é recusada
    assert e_perigosa(tmp_path / "pasta_normal") is None  # uma pasta comum é aceita


def test_recusa_antes_de_apagar(tmp_path, monkeypatch):  # se a pasta for perigosa, nenhum arquivo é apagado
    casa_falsa = tmp_path / "casa"  # simula uma pasta pessoal dentro de tmp_path
    arquivo = criar_arquivo(casa_falsa, "importante.tmp", 30)  # arquivo antigo dentro dela
    monkeypatch.setattr(Path, "home", lambda: casa_falsa)  # faz o programa achar que casa_falsa é a pasta pessoal
    with pytest.raises(PastaRecusada):  # espera que a varredura seja recusada
        varrer(casa_falsa, dias=7, aplicar=True)  # tenta limpar com --aplicar
    assert arquivo.exists()  # o arquivo não foi apagado


def test_symlink_nao_e_seguido(tmp_path):  # links simbólicos não podem levar a limpeza para fora da pasta
    raiz = tmp_path / "limpeza"  # pasta que será limpa
    fora = tmp_path / "fora"  # pasta externa que não pode ser tocada
    externo = criar_arquivo(fora, "externo.tmp", 30)  # arquivo antigo fora da pasta limpa
    raiz.mkdir()  # cria a pasta limpa
    try:  # tenta criar o link simbólico
        os.symlink(fora, raiz / "atalho", target_is_directory=True)  # link apontando para a pasta externa
    except (OSError, NotImplementedError):  # no Windows pode faltar permissão para criar links
        pytest.skip("sistema sem permissão para criar links simbólicos")  # pula o teste nesse caso
    resultado = varrer(raiz, dias=7, aplicar=True)  # faz a limpeza real
    assert externo.exists()  # o arquivo externo continua intacto
    assert any("link" in motivo for _, motivo in resultado.ignorados)  # o link ficou registrado como ignorado


def test_arquivo_bloqueado_vira_ignorado(tmp_path, monkeypatch):  # arquivo sem permissão não derruba o programa (RF6)
    raiz = tmp_path / "limpeza"  # pasta de teste
    bloqueado = criar_arquivo(raiz, "bloqueado.tmp", 30)  # arquivo que vai simular estar em uso
    livre = criar_arquivo(raiz, "livre.tmp", 30)  # arquivo normal, deve ser apagado
    original = Path.unlink  # guarda a função original de apagar

    def falso_unlink(self, *args, **kwargs):  # substitui unlink para simular arquivo em uso
        if self.name == "bloqueado.tmp":  # só para o arquivo bloqueado
            raise PermissionError(13, "Permission denied")  # simula erro de permissão
        return original(self, *args, **kwargs)  # os demais arquivos seguem o comportamento normal

    monkeypatch.setattr(Path, "unlink", falso_unlink)  # aplica a substituição só durante este teste
    resultado = varrer(raiz, dias=7, aplicar=True)  # a limpeza deve continuar mesmo com o erro
    assert bloqueado.exists()  # o arquivo bloqueado continua lá
    assert not livre.exists()  # o arquivo livre foi apagado
    assert any(caminho.name == "bloqueado.tmp" for caminho, _ in resultado.ignorados)  # o bloqueado aparece como ignorado


def test_formatar_tamanho():  # conversão de bytes para as unidades B, KB, MB e GB (RF7)
    assert formatar_tamanho(500) == "500 B"  # menos de 1 KB fica em bytes
    assert formatar_tamanho(2048) == "2.0 KB"  # 2048 bytes são 2 KB
    assert formatar_tamanho(3 * 1024 ** 2) == "3.0 MB"  # 3 MB exatos
    assert formatar_tamanho(5 * 1024 ** 3) == "5.0 GB"  # 5 GB exatos


def test_log_acrescenta_execucoes(tmp_path):  # cada execução é adicionada ao final do log (RF8)
    log = tmp_path / "teste.log"  # arquivo de log dentro de tmp_path
    gravar_log("primeira", log)  # primeira execução
    gravar_log("segunda", log)  # segunda execução
    conteudo = log.read_text(encoding="utf-8")  # lê todo o conteúdo do log
    assert conteudo.count("=== Execução em") == 2  # há dois cabeçalhos com data e hora
    assert "primeira" in conteudo and "segunda" in conteudo  # os dois relatórios foram preservados


def test_pastas_temporarias_existem():  # toda pasta devolvida pela descoberta precisa existir (RF1)
    pastas = pastas_temporarias()  # descobre as pastas do sistema atual
    assert all(p.is_dir() for p in pastas)  # todas são pastas reais
