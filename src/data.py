"""O codigo do crawler é escrito na liguagem GO.
Pode ser visto aqui: https://github.com/dadosjusbr/coletor-cnj
"""
import re
import sys
import os
import subprocess
import unicodedata

import pandas as pd

from headers_keys import (CONTRACHEQUE, DIREITOS_EVENTUAIS,
                          DIREITOS_PESSOAIS, EXPECTED_COLUMNS, INDENIZACOES)

# Se for erro de não existir planilhas o retorno vai ser esse:
STATUS_DATA_UNAVAILABLE = 4
# Caso o erro for a planilha, que é invalida por algum motivo, o retorno vai ser esse:
STATUS_INVALID_FILE = 5


def _normalize_header(header):
    # O pandas renomeia cabeçalhos repetidos ("Outra", "Detalhe") com
    # sufixo ".1", ".2"; o sufixo não faz parte do nome da coluna.
    normalized = re.sub(r"\.\d+$", "", str(header).strip())
    normalized = unicodedata.normalize("NFKD", normalized)
    normalized = "".join(c for c in normalized if not unicodedata.combining(c))
    normalized = normalized.casefold().replace("(r$)", "")
    return re.sub(r"\s+", " ", normalized).strip()


def _align_columns(frame, expected_columns):
    """Reordena/descarta colunas para o layout posicional esperado.

    Se alguma coluna esperada não for encontrada pelo cabeçalho (layout
    antigo ou renomeado), devolve o frame como veio, preservando o
    comportamento posicional anterior em vez de descartar dados.
    """
    available = {}
    for index, header in enumerate(frame.columns):
        available.setdefault(_normalize_header(header), []).append(index)

    indices = []
    for column in expected_columns:
        candidates = available.get(_normalize_header(column))
        if not candidates:
            return frame
        # Cabeçalhos repetidos ("Outra"/"Detalhe") são consumidos em ordem.
        indices.append(candidates.pop(0))
    return frame.iloc[:, indices]


def _read(file, categoria=None):
    try:
        frame = pd.read_excel(file, engine="openpyxl")
    except Exception as excep:
        print(f"Erro lendo as planilhas: {excep}", file=sys.stderr)
        sys.exit(STATUS_INVALID_FILE)
    expected = EXPECTED_COLUMNS.get(categoria)
    if expected is not None:
        frame = _align_columns(frame, expected)
    return frame.to_numpy()


def _convert_file(file, output_path):
    """
    Converte os arquivos ODS que estão corrompidos, para XLSX.
    """
    subprocess.run(
        ["libreoffice", "--headless", "--invisible", "--convert-to", "xlsx", file], capture_output=True, text=True
    )  # Pega a saída para não interferir no print dos dados
    file_name = file.split(sep="/")[-1]
    file_name = f'{file_name.split(sep=".")[0]}.xlsx'
    # Move para o diretório passado por parâmetro
    subprocess.run(["mv", file_name, f"{output_path}/{file_name}"])
    return f"{output_path}/{file_name}"


def load(file_names, year, month, court, output_path):
    """Carrega os arquivos passados como parâmetros.

    :param file_names: slice contendo os arquivos baixados pelo coletor.
    Os nomes dos arquivos devem seguir uma convenção e começar com contracheque,
    indenizações, direitos-eventuais e direitos_pessoais.

    :param year e month: usados para fazer a validação na planilha de controle de dados

    :return um objeto Data() pronto para operar com os arquivos
    """

    contracheque = _read(_convert_file(
        [c for c in file_names if "contracheque" in c][0], output_path), CONTRACHEQUE)
    indenizacoes = _read(_convert_file(
        [i for i in file_names if "indenizacoes" in i][0], output_path), INDENIZACOES)
    direitos_eventuais = _read(
        _convert_file(
            [de for de in file_names if "direitos-eventuais" in de][0], output_path),
        DIREITOS_EVENTUAIS,
    )
    direitos_pessoais = _read(
        _convert_file(
            [dp for dp in file_names if "direitos-pessoais" in dp][0], output_path),
        DIREITOS_PESSOAIS,
    )
    controle_de_arquivos = _read(
        _convert_file(
            [ca for ca in file_names if "controle-de-arquivos" in ca][0], output_path)
    )

    return Data(
        contracheque,
        indenizacoes,
        direitos_eventuais,
        direitos_pessoais,
        controle_de_arquivos,
        year,
        month,
        court,
    )


class Data:
    def __init__(
        self,
        contracheque,
        indenizacoes,
        direitos_eventuais,
        direitos_pessoais,
        controle_de_arquivos,
        year,
        month,
        court,
    ):
        self.contracheque = contracheque
        self.indenizacoes = indenizacoes
        self.direitos_eventuais = direitos_eventuais
        self.direitos_pessoais = direitos_pessoais
        self.controle_de_arquivos = controle_de_arquivos
        self.year = year
        self.month = month
        self.court = court

    def validate(self):
        """Validação inicial dos arquivos passados como parâmetros.
        Aborta a execução do script em caso de erro.

        Caso o validade fique pare o script na leitura da planilha 
        de controle de dados dara um erro retornando o codigo de erro 4,
        esse codigo significa que não existe dados para a data pedida.
        """
        # Esses nome vem do conteúdo do arquivo controle-de-arquivos.
        # Ex: TJPI_01_21.xls
        month_zeroless = self.month.lstrip("0")
        FILE_NAME = f"{self.court}_{self.month}_{self.year[2:]}.xls".lower()
        FILE_NAME_ZEROLESS = f"{self.court}_{month_zeroless}_{self.year[2:]}.xls".lower(
        )
        have_spreadsheet = False

        for row in self.controle_de_arquivos:
            # As vezes os arquivos vem com a extensão em maiúsculo.
            lrow = str(row).lower()
            if FILE_NAME in lrow or FILE_NAME_ZEROLESS in lrow:
                have_spreadsheet = True
                break

        if not have_spreadsheet:
            sys.stderr.write(
                f"Não existem planilhas contendo o string {FILE_NAME} na entrada {self.controle_de_arquivos}.")
            sys.exit(STATUS_DATA_UNAVAILABLE)

        # Estamos dando erro quando não temos dados detalhados. Isto pois todo o pipeline
        # de processamento do CNJ assume detalhe.
        # A coluna Magistrado possui valor '0' quando os dados estão sumarizados, não consideramos os dados se esse for o caso.
        # Discussão em: https://github.com/dadosjusbr/parser-cnj/issues/32
        if len(self.contracheque) == 1 or self.contracheque[0][1] in (0,'0'):
            sys.stderr.write(f"Dados de contracheque sumarizados.")
            sys.exit(STATUS_DATA_UNAVAILABLE)
