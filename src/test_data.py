import os

import data
import unittest
import shutil
import tempfile

from openpyxl import Workbook

from headers_keys import DIREITOS_EVENTUAIS


class TestData(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_validate_existence(self):
        files = [
            "src/output_test/test_data/contracheque-tjpi-2019-03.xlsx",
            "src/output_test/test_data/direitos-pessoais-tjpi-2019-03.xlsx",
            "src/output_test/test_data/indenizacoes-tjpi-2019-03.xlsx",
            "src/output_test/test_data/direitos-eventuais-tjpi-2019-03.xlsx",
            "src/output_test/test_data/controle-de-arquivos-tjrr-2019-09.xlsx",
        ]

        with self.assertRaises(SystemExit) as cm:
            dados = data.load(files, "2019", "09", "TJRR", self.test_dir)
            dados.validate()
        self.assertEqual(cm.exception.code, data.STATUS_DATA_UNAVAILABLE)

    def test_not_zip(self):
        files = [
            "src/output_test/test_data/contracheque-tjrr-2018-01.xlsx",
            "src/output_test/test_data/direitos-pessoais-tjrr-2018-01.xlsx",
            "src/output_test/test_data/indenizacoes-tjrr-2018-01.xlsx",
            "src/output_test/test_data/direitos-eventuais-tjrr-2018-01.xlsx",
            "src/output_test/test_data/controle-de-arquivos-tjrr-2018-01.xlsx",
        ]

        dados = data.load(files, "2018", "01", "TJRR", self.test_dir)
        dados.validate()

    def test_validate_zeroless(self):
        files = [
            "src/output_test/test_data/contracheque-tjpe-2019-05.xlsx",
            "src/output_test/test_data/direitos-pessoais-tjpe-2019-05.xlsx",
            "src/output_test/test_data/indenizacoes-tjpe-2019-05.xlsx",
            "src/output_test/test_data/direitos-eventuais-tjpe-2019-05.xlsx",
            "src/output_test/test_data/controle-de-arquivos-tjpe-2019-05.xlsx",
        ]
        dados = data.load(files, "2019", "05", "TJPE", self.test_dir)
        dados.validate()

    def test_validate_summary(self):
        files = [
            "src/output_test/test_data/contracheque-tjba-2019-06.xlsx",
            "src/output_test/test_data/direitos-pessoais-tjba-2019-06.xlsx",
            "src/output_test/test_data/indenizacoes-tjba-2019-06.xlsx",
            "src/output_test/test_data/direitos-eventuais-tjba-2019-06.xlsx",
            "src/output_test/test_data/controle-de-arquivos-tjba-2019-06.xlsx",
        ]
        with self.assertRaises(SystemExit) as cm:
            dados = data.load(files, "2019", "06", "TJBA", self.test_dir)
            dados.validate()
        self.assertEqual(cm.exception.code, data.STATUS_DATA_UNAVAILABLE)


    def test_coluna_extra_nao_desloca_abono(self):
        # Regressão da issue #48 (TJRR): uma coluna extra (ex.: ID do
        # registro, 5.000.003) antes do "Abono constitucional" não pode
        # ser lida como valor do abono. As colunas devem ser alinhadas
        # pelo cabeçalho, não só pela posição.
        colunas = [
            "Tribunal", "Magistrado", "Mês/Ano Ref.", "ID",
            "Abono constitucional de 1/3 de férias (R$)",
            "Indenização de férias (R$)", "Antecipação de férias (R$)",
            "Gratificação natalina (R$)",
            "Antecipação de gratificação natalina (R$)",
            "Substituição (R$)",
            "Gratificação por exercício cumulativo (R$)",
            "Gratificação por encargo Curso/Concurso (R$)",
            "Pagamentos retroativos (R$)", "JETON (R$)",
            "Outra (R$)", "Detalhe", "Outra (R$)", "Detalhe",
            "Total de Direitos Eventuais",
        ]
        linha = ["TJRR", "EVALDO JORGE LEITE", "09/2025", 5000003,
                 0, 0, 0, 1000, 0, 0, 0, 0, 0, 0, 0, "-", 0, "-", 1000]

        wb = Workbook()
        ws = wb.active
        ws.append(colunas)
        ws.append(linha)
        path = os.path.join(self.test_dir, "direitos-eventuais-tjrr.xlsx")
        wb.save(path)

        dados = data._read(path, DIREITOS_EVENTUAIS)

        self.assertEqual(18, len(dados[0]))
        # Índice 3 é o Abono (headers_keys.HEADERS); o ID não pode cair nele.
        self.assertEqual(0, dados[0][3])
        # E o restante não pode ficar deslocado: gratificação natalina é o 6.
        self.assertEqual(1000, dados[0][6])


if __name__ == "__main__":
    unittest.main()
