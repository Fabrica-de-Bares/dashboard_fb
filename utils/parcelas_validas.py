# Parcela de evento que conta no valor do evento. Fica de fora a estornada (status 106) e a cancelada.
# O estorno feito na BlueMe reabre o valor numa parcela nova (FK_PARCELA_ORIGEM): somar as duas conta em dobro.
# Parcela sem status continua contando. Uso: AND {FILTRO_PARCELAS_VALIDAS}, com T_PARCELAS_EVENTOS_PRICELESS como tpep.
FILTRO_PARCELAS_VALIDAS = 'COALESCE(tpep.FK_STATUS_PAGAMENTO, 0) <> 106 AND COALESCE(tpep.BIT_CANCELADA, 0) = 0'
