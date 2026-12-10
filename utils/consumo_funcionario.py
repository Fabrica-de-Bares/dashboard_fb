"""Consumo de funcionário: contagem da BlueMe (tipo 104) no lugar do lançamento do EPM.

Regra única, igual à do Dash BlueMe (blueme-dashboard, queries/cmv/17 e 29):

- A partir da competência nov/2026, o lançamento de Consumo Interno do EPM
  (T_PERDAS_E_CONSUMO_CONSOLIDADOS, FK_MOTIVO = 106) prevalece, para não mudar resultado já
  fechado. A contagem de Consumo Funcionário da BlueMe só entra no mês em que a casa não tem
  esse lançamento. Antes de nov/2026, só o EPM.
- Mês de referência = mês da data da contagem. O padrão é a casa lançar ao longo do próprio
  mês; para lançar no mês seguinte, a tela tem a opção "mês anterior", que grava o último dia
  do mês anterior. Contagens até o ID 726 (antes dessa regra): até o dia 10 valem para o mês
  anterior.
- Valor: só linhas de Alimentos e Bebidas (N1 100 e 101). Preço = média do mês de referência
  na casa; sem ela, a última média mensal da casa até o mês; sem média, a última compra da
  casa; sem ela, a última compra do grupo.
"""

VIGENCIA = "2026-11-01"


def cte_contagens_consumo(filtro_empresa: str, desde: str = VIGENCIA) -> str:
    """CTEs `linha` e `contagem` (uma linha por contagem: ID_Contagem, FK_EMPRESA, Competencia, Valor).

    `filtro_empresa` é a condição SQL sobre `tac.FK_EMPRESA` (ex.: "IN (122)").
    """
    return f'''
  linha AS (
    SELECT
      tac.ID AS ID_Contagem,
      tac.FK_EMPRESA,
      DATE_FORMAT(
        IF(tac.ID <= 726 AND DAY(tac.DATA_AGRUPAMENTO) <= 10, DATE_SUB(tac.DATA_AGRUPAMENTO, INTERVAL 1 MONTH), tac.DATA_AGRUPAMENTO),
        '%Y-%m-01'
      ) AS Competencia,
      ci.FK_INSUMO,
      ci.QUANTIDADE_INSUMO
    FROM T_AGRUPAMENTO_CONTAGENS tac
    INNER JOIN T_CONTAGEM_INSUMOS ci ON ci.FK_AGRUPAMENTO_CONTAGENS = tac.ID
    INNER JOIN T_INSUMOS_NIVEL_5 n5 ON n5.ID = ci.FK_INSUMO
    INNER JOIN T_INSUMOS_NIVEL_4 n4 ON n4.ID = n5.FK_INSUMOS_NIVEL_4
    INNER JOIN T_INSUMOS_NIVEL_3 n3 ON n3.ID = n4.FK_INSUMOS_NIVEL_3
    INNER JOIN T_INSUMOS_NIVEL_2 n2 ON n2.ID = n3.FK_INSUMOS_NIVEL_2
    WHERE tac.FK_ESTOQUE_TIPO_CONTAGEM = 104
      AND n2.FK_INSUMOS_NIVEL_1 IN (100, 101)
      AND ci.QUANTIDADE_INSUMO > 0
      AND tac.FK_EMPRESA {filtro_empresa}
      AND tac.DATA_AGRUPAMENTO >= '{desde}'
  ),
  contagem AS (
    SELECT
      l.ID_Contagem,
      l.FK_EMPRESA,
      l.Competencia,
      SUM(ROUND(l.QUANTIDADE_INSUMO * COALESCE(
        mm.PRECO_UNITARIO,
        (SELECT p.PRECO_UNITARIO FROM T_PRECO_INSUMO_COMPRA p
          WHERE p.FK_EMPRESA = l.FK_EMPRESA AND p.FK_INSUMO_NIVEL_5 = l.FK_INSUMO
            AND p.TIPO_PRECO = 'MEDIA_MES' AND p.MES_REFERENCIA < l.Competencia
          ORDER BY p.MES_REFERENCIA DESC, p.ID DESC LIMIT 1),
        ul.PRECO_UNITARIO,
        gl.PRECO_UNITARIO,
        0
      ), 2)) AS Valor
    FROM linha l
    LEFT JOIN T_PRECO_INSUMO_COMPRA mm
      ON mm.FK_EMPRESA = l.FK_EMPRESA AND mm.FK_INSUMO_NIVEL_5 = l.FK_INSUMO
      AND mm.TIPO_PRECO = 'MEDIA_MES' AND mm.MES_REFERENCIA = l.Competencia
    LEFT JOIN T_PRECO_INSUMO_COMPRA ul
      ON ul.FK_EMPRESA = l.FK_EMPRESA AND ul.FK_INSUMO_NIVEL_5 = l.FK_INSUMO
      AND ul.TIPO_PRECO = 'ULTIMA_LOCAL' AND ul.MES_REFERENCIA IS NULL
    LEFT JOIN T_PRECO_INSUMO_COMPRA gl
      ON gl.FK_EMPRESA = 0 AND gl.FK_INSUMO_NIVEL_5 = l.FK_INSUMO
      AND gl.TIPO_PRECO = 'ULTIMA_GLOBAL' AND gl.MES_REFERENCIA IS NULL
    WHERE l.Competencia >= '{VIGENCIA}'
    GROUP BY l.ID_Contagem, l.FK_EMPRESA, l.Competencia
    HAVING Valor > 0
  )'''


def sem_lancamento_no_epm(alias_contagem: str = "c") -> str:
    """Condição SQL: a contagem só vale se a casa não tem Consumo Interno no EPM no mês."""
    return f'''NOT EXISTS (
      SELECT 1 FROM T_PERDAS_E_CONSUMO_CONSOLIDADOS p
      WHERE p.FK_EMPRESA = {alias_contagem}.FK_EMPRESA
        AND p.FK_MOTIVO = 106
        AND p.DATA_BAIXA >= {alias_contagem}.Competencia
        AND p.DATA_BAIXA < DATE_ADD({alias_contagem}.Competencia, INTERVAL 1 MONTH)
    )'''
