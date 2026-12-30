import os
import warnings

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

    def _escrever_planilha(self, colunas, linha, nome):
        wb = Workbook()
        ws = wb.active
        ws.append(colunas)
        ws.append(linha)
        path = os.path.join(self.test_dir, nome)
        wb.save(path)
        return path

    def test_layout_parcial_avisa_e_usa_fallback_posicional(self):
        # Layout parcialmente reconhecido (falta o JETON): o fallback
        # posicional continua valendo (não aborta), mas avisa nomeando
        # a categoria e a coluna faltante, em vez de ser silencioso.
        colunas = [
            "Tribunal", "Magistrado", "Mês/Ano Ref.",
            "Abono constitucional de 1/3 de férias (R$)",
            "Indenização de férias (R$)", "Antecipação de férias (R$)",
            "Gratificação natalina (R$)",
            "Antecipação de gratificação natalina (R$)",
            "Substituição (R$)",
            "Gratificação por exercício cumulativo (R$)",
            "Gratificação por encargo Curso/Concurso (R$)",
            "Pagamentos retroativos (R$)",
            "Outra (R$)", "Detalhe", "Outra (R$)", "Detalhe",
            "Total de Direitos Eventuais",
        ]
        linha = ["TJRR", "EVALDO JORGE LEITE", "09/2025",
                 0, 0, 0, 1000, 0, 0, 0, 0, 0, 0, "-", 0, "-", 1000]
        path = self._escrever_planilha(
            colunas, linha, "direitos-eventuais-parcial.xlsx")

        with warnings.catch_warnings(record=True) as avisos:
            warnings.simplefilter("always")
            dados = data._read(path, DIREITOS_EVENTUAIS)

        # Frame posicional, como veio (17 colunas, sem alinhamento).
        self.assertEqual(17, len(dados[0]))
        self.assertEqual(1, len(avisos))
        mensagem = str(avisos[0].message)
        self.assertIn(DIREITOS_EVENTUAIS, mensagem)
        self.assertIn("JETON (R$)", mensagem)

    def test_layout_sem_colunas_reconhecidas_nao_avisa(self):
        # Nenhuma coluna reconhecida = layout antigo: fallback
        # posicional silencioso, sem aviso.
        colunas = ["Coluna A", "Coluna B", "Coluna C"]
        linha = ["TJRR", "EVALDO JORGE LEITE", 1000]
        path = self._escrever_planilha(
            colunas, linha, "direitos-eventuais-antigo.xlsx")

        with warnings.catch_warnings(record=True) as avisos:
            warnings.simplefilter("always")
            dados = data._read(path, DIREITOS_EVENTUAIS)

        self.assertEqual(3, len(dados[0]))
        self.assertEqual([], avisos)

    def test_cabecalho_ambiguo_avisa_e_usa_fallback_posicional(self):
        # Cabeçalho esperado repetido além do previsto ("Tribunal" 2x):
        # não dá para saber qual ocorrência é a certa, então avisa e
        # usa o fallback posicional em vez de alinhar no escuro.
        colunas = [
            "Tribunal", "Tribunal", "Magistrado", "Mês/Ano Ref.",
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
        linha = ["TJRR", "TJRR", "EVALDO JORGE LEITE", "09/2025",
                 0, 0, 0, 1000, 0, 0, 0, 0, 0, 0, 0, "-", 0, "-", 1000]
        path = self._escrever_planilha(
            colunas, linha, "direitos-eventuais-ambiguo.xlsx")

        with warnings.catch_warnings(record=True) as avisos:
            warnings.simplefilter("always")
            dados = data._read(path, DIREITOS_EVENTUAIS)

        self.assertEqual(19, len(dados[0]))
        self.assertEqual(1, len(avisos))
        mensagem = str(avisos[0].message)
        self.assertIn(DIREITOS_EVENTUAIS, mensagem)
        self.assertIn("Tribunal", mensagem)


if __name__ == "__main__":
    unittest.main()
