# Módulo de regras de seleção: decide se uma pasta é perigosa (RF4) e se um arquivo é antigo (RF2).

import os                  # lê variáveis de ambiente como WINDIR e PROGRAMFILES
import platform            # descobre o sistema operacional em uso
from pathlib import Path   # trabalha com caminhos de forma portátil


def pastas_do_sistema():  # devolve duas listas de pastas protegidas
    exatas = []    # pastas protegidas apenas quando o caminho for exatamente igual
    prefixos = []  # pastas protegidas junto com tudo o que existe dentro delas
    if platform.system() == "Windows":  # regras específicas do Windows
        windir = os.environ.get("WINDIR")  # pega a pasta do Windows, por exemplo C:\Windows
        if windir:  # só aplica as regras se a variável existir
            exatas.append(Path(windir).resolve())  # C:\Windows em si é protegida
            prefixos.append(Path(windir, "System32").resolve())  # System32 e tudo dentro dela é protegido
        for variavel in ["PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA"]:  # variáveis das pastas de programas
            valor = os.environ.get(variavel)  # lê o valor da variável atual
            if valor:  # só inclui se a variável existir
                prefixos.append(Path(valor).resolve())  # Program Files e similares são protegidos
    else:  # regras para Linux e macOS
        protegidas = ["/etc", "/usr", "/bin", "/sbin", "/lib", "/lib64", "/boot", "/dev", "/proc", "/sys", "/System", "/Library", "/Applications", "/private/etc"]  # pastas do sistema protegidas com conteúdo
        prefixos.extend(Path(p) for p in protegidas)  # transforma cada texto em Path e adiciona na lista de prefixos
        exatas.extend(Path(p) for p in ["/var", "/home", "/private", "/Users"])  # protegidas só se forem o alvo exato, porque /var/tmp precisa continuar permitido
    return exatas, prefixos  # devolve as duas listas


def e_perigosa(pasta):  # devolve o motivo (texto) se a pasta for perigosa, ou None se for segura
    alvo = Path(pasta).resolve()  # caminho absoluto, seguindo atalhos para descobrir o destino real
    if alvo == Path(alvo.anchor):  # se o caminho for a raiz (/ no Linux ou C:\ no Windows)
        return "raiz do sistema"  # motivo da recusa
    casa = Path.home().resolve()  # pasta pessoal do usuário, com atalhos resolvidos
    if alvo == casa or alvo in casa.parents:  # a própria pasta pessoal ou qualquer pasta acima dela
        return "pasta pessoal, ou pasta acima dela"  # motivo da recusa
    exatas, prefixos = pastas_do_sistema()  # carrega as listas de proteção
    for sistema in exatas:  # confere cada pasta protegida pelo nome exato
        if alvo == sistema:  # o alvo é exatamente essa pasta
            return f"pasta do sistema: {sistema}"  # motivo da recusa
    for sistema in prefixos:  # confere cada pasta protegida com conteúdo
        if alvo == sistema or sistema in alvo.parents:  # o alvo é a pasta ou está dentro dela
            return f"pasta do sistema: {sistema}"  # motivo da recusa
    return None  # nenhum problema encontrado: a pasta é segura


def e_antigo(data_modificacao, dias, agora):  # diz se um arquivo é mais antigo que o número de dias pedido (RF2)
    limite = agora - dias * 86400  # 86400 é a quantidade de segundos em um dia; calcula o instante limite
    return data_modificacao < limite  # True se o arquivo foi modificado antes do limite
