# Parcela de evento que conta no valor do evento. Fica de fora a estornada (status 106) e a cancelada.
# O estorno feito na BlueMe reabre o valor numa parcela nova (FK_PARCELA_ORIGEM): somar as duas conta em dobro.
# Parcela sem status continua contando. Uso: AND {FILTRO_PARCELAS_VALIDAS}, com T_PARCELAS_EVENTOS_PRICELESS como tpep.
FILTRO_PARCELAS_VALIDAS = 'COALESCE(tpep.FK_STATUS_PAGAMENTO, 0) <> 106 AND COALESCE(tpep.BIT_CANCELADA, 0) = 0'

# Parcelas das receitas extraordinárias (5 por linha em T_RECEITAS_EXTRAORDINARIAS), com o status de cada uma. A
# View_Parcelas_Agrupadas não traz o status. Uso: FROM ({PARCELAS_RECEITAS_EXTRAORDINARIAS}) vpa, com a estornada fora
# por AND {FILTRO_RECEITAS_CONCILIACAO}. Parcela sem status continua contando.
PARCELAS_RECEITAS_EXTRAORDINARIAS = ' UNION ALL '.join(
    f'SELECT ID, FK_EMPRESA, FK_CLIENTE, DATA_VENCIMENTO_PARCELA_{n} AS DATA_VENCIMENTO, '
    f'DATA_RECEBIMENTO_PARCELA_{n} AS DATA_RECEBIMENTO, VALOR_PARCELA_{n} AS VALOR_PARCELA, '
    f'FK_STATUS_PAGAMENTO_PARCELA_{n} AS STATUS_PGTO FROM T_RECEITAS_EXTRAORDINARIAS'
    for n in range(1, 6)
)

# Na Conciliação, o filtro vale só para recebimentos a partir desta data: os meses anteriores já foram conciliados com
# as parcelas estornadas na soma e não podem mudar.
INICIO_FILTRO_CONCILIACAO = '2026-12-01'
FILTRO_RECEITAS_CONCILIACAO = (
    f"(COALESCE(vpa.STATUS_PGTO, 0) <> 106 OR vpa.DATA_RECEBIMENTO < '{INICIO_FILTRO_CONCILIACAO}')"
)
FILTRO_EVENTOS_CONCILIACAO = (
    f"(({FILTRO_PARCELAS_VALIDAS}) OR tpep.DATA_RECEBIMENTO_PARCELA < '{INICIO_FILTRO_CONCILIACAO}')"
)
FILTRO_STATUS_EVENTO_CONCILIACAO = (
    f"(tep.FK_STATUS_EVENTO IN (100, 101) OR tpep.DATA_RECEBIMENTO_PARCELA < '{INICIO_FILTRO_CONCILIACAO}')"
)
