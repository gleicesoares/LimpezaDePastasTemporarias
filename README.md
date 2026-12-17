# Limpeza de Pastas Temporárias

Ferramenta de linha de comando que encontra e remove arquivos temporários antigos das pastas temporárias do sistema. Ela é **segura por padrão**: sem a opção `--aplicar`, apenas simula e mostra o que seria apagado.

## ⚠️ Aviso de segurança sobre `--aplicar`

Apagar arquivos **não tem volta**. Antes de usar `--aplicar`:

1. Rode sempre primeiro **sem** `--aplicar` e confira o relatório.
2. Teste em uma pasta de exemplo com `--raiz`, nunca direto em uma pasta importante.
3. Lembre que a ferramenta recusa pastas perigosas (raiz do sistema, pasta pessoal e as pastas acima dela, pastas do sistema), mas isso não substitui a sua conferência.

## Requisitos

- Python 3.10 ou superior.
- Somente a biblioteca padrão (`pathlib`, `os`, `argparse`, `platform`, `dataclasses`).
- Para os testes: `pytest`, instalado por usuário.

## Instalação (laboratório, sem permissão de administrador)

Na pasta do projeto, instale apenas o pytest, que é o único pacote externo:

```
pip install --user pytest
```

Se o computador não tiver o comando `pip`, use `python -m pip install --user pytest`.

## Como executar

```
python main.py                      # simulação nas pastas temporárias do sistema, arquivos com mais de 7 dias
python main.py --dias 3             # simulação com arquivos com mais de 3 dias
python main.py --dias 3 --aplicar   # limpeza real, apaga de verdade
python main.py --raiz CAMINHO       # limpa somente a pasta indicada (simulação)
python main.py --raiz CAMINHO --aplicar   # limpa somente a pasta indicada, de verdade
```

### Opções

| Opção | Função |
|---|---|
| `--dias N` | Seleciona apenas arquivos mais antigos que N dias. Padrão: 7. |
| `--aplicar` | Apaga os arquivos selecionados. Sem esta opção, nada é apagado. |
| `--raiz CAMINHO` | Limpa somente esta pasta, em vez das pastas temporárias do sistema. |

### Pastas consultadas

- **Windows:** `%TEMP%` e `%WINDIR%\Temp`.
- **Linux e macOS:** `/tmp` e `/var/tmp`.

### Relatório e log

O relatório aparece na tela com a quantidade de arquivos, o espaço ocupado (B, KB, MB ou GB) e a lista de itens ignorados com o motivo. A mesma saída é gravada, com data e hora, no arquivo `limpeza_temp.log` na sua pasta pessoal. Cada execução é acrescentada ao final, sem apagar as anteriores.

### Códigos de saída

| Código | Significado |
|---|---|
| 0 | Sucesso |
| 1 | Nenhuma pasta encontrada |
| 2 | Pasta recusada por segurança (ou opção inválida) |

## Interface gráfica

Além da linha de comando, há uma janela feita com `tkinter`, que já vem com o Python (não precisa instalar nada):

```
python gui.py
```

Na janela, marque **Usar as pastas temporárias do sistema** ou escolha uma pasta com o botão **Escolher...**, defina os dias e clique em **Executar**. Sem marcar a caixa **Apagar efetivamente (--aplicar)**, a execução só simula. Marcando-a, a janela mostra o mesmo comando da linha de comando (com `--aplicar`) e pede confirmação antes de apagar. A interface usa as mesmas regras de segurança e o mesmo log da linha de comando.

## Como testar

Na pasta do projeto:

```
python -m pytest
```

Os testes criam e apagam arquivos **somente** dentro da pasta temporária do pytest (`tmp_path`). Nenhum teste mexe em arquivo real.

## Estrutura do projeto

| Arquivo | Responsabilidade |
|---|---|
| `localizar.py` | Descobre as pastas temporárias do sistema. |
| `filtros.py` | Regras de pasta perigosa e de arquivo antigo. |
| `limpeza.py` | Varredura, simulação e limpeza real. |
| `relatorio.py` | Formatação do relatório e gravação do log. |
| `main.py` | Ponto de entrada, opções da linha de comando e códigos de saída. |
| `gui.py` | Interface gráfica em tkinter, usando os mesmos módulos. |
| `test_limpeza.py` | Testes automatizados da ferramenta. |
| `test_interface.py` | Testes da lógica da interface, sem abrir janela. |

## Compatibilidade

O código funciona em Windows e Linux sem alterações: os caminhos são detectados pelo sistema e as regras de segurança mudam automaticamente conforme o sistema operacional.
