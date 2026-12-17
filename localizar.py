# Módulo que descobre quais são as pastas temporárias do sistema operacional atual (RF1).

import os                  # acesso às variáveis de ambiente como TEMP e WINDIR
import platform            # descobre o sistema operacional: "Windows", "Linux" ou "Darwin" (macOS)
from pathlib import Path   # caminhos que funcionam igual no Windows e no Linux


def pastas_temporarias():  # devolve a lista de pastas temporárias que existem neste computador
    sistema = platform.system()  # guarda o nome do sistema operacional atual
    candidatas = []  # lista que recebe os caminhos candidatos antes de verificar se existem

    if sistema == "Windows":  # no Windows, as pastas vêm de variáveis de ambiente
        temp = os.environ.get("TEMP")  # lê %TEMP%; devolve None se a variável não existir
        if temp:  # só continua se a variável tiver algum valor
            candidatas.append(Path(temp))  # adiciona a pasta %TEMP% à lista de candidatas
        windir = os.environ.get("WINDIR")  # lê %WINDIR%, normalmente C:\Windows
        if windir:  # só continua se a variável existir
            candidatas.append(Path(windir) / "Temp")  # monta %WINDIR%\Temp
    else:  # Linux, macOS e demais sistemas parecidos com Unix
        candidatas.append(Path("/tmp"))  # pasta temporária padrão
        candidatas.append(Path("/var/tmp"))  # pasta temporária que costuma sobreviver a reinícios

    existentes = []  # lista final com apenas as pastas que existem de verdade
    for pasta in candidatas:  # percorre cada candidata
        if pasta.is_dir() and pasta not in existentes:  # existe no disco e ainda não foi adicionada (evita duplicar %TEMP% e %WINDIR%\Temp)
            existentes.append(pasta)  # guarda a pasta na lista final
    return existentes  # devolve as pastas encontradas
