import streamlit as st
import pandas as pd
from utils.components import *
import math

def calcular_repasses_gazit(df):
    # Dataframe com valores de repasse para Gazit

	df['Total Gazit Aroos'] = (
		df['Valor Locação Aroo 1'] * 0.7 +
		df['Valor Locação Aroo 2'] * 0.7 +
		df['Valor Locação Aroo 3'] * 0.7
	)

	df['Total Gazit Anexo'] = df['Valor Locação Anexo'] * 0.3

	df['Total Gazit'] = (
		df['Valor Locação Aroo 1'] * 0.7 +
		df['Valor Locação Aroo 2'] * 0.7 +
		df['Valor Locação Aroo 3'] * 0.7 +
		df['Valor Locação Anexo'] * 0.3
	)

	return df


def drop_colunas_eventos(df):
	df.drop(columns=[
		'Casa',
		'ID Evento',
		'Comercial Responsavel',
		'Status_Evento',
		'Observacoes',
		'Motivo_Declinio',
		'Nome Evento',
		'Valor AB',
		'Num_Pessoas',
		'Tipo_Evento',
		'Modelo_Evento'
	], inplace=True, axis=1)
	return df

def rename_colunas_eventos(df):
	df.rename(columns={
		'ID_Evento': 'ID Evento',
		'ID_Nome_Evento': 'Evento',
		'Comercial_Responsavel': 'Comercial Responsável',
		'Data Contratação': 'Data Contratação',
		'Data_Evento': 'Data Evento',
		'Modelo_Evento': 'Modelo Evento',
		'Num_Pessoas': 'Num Pessoas',
		'Valor AB': 'Valor A&B',
		'Valor Locação Notie': 'Valor Locação Notiê',
		'Valor Imposto': 'Imposto',
		'Valor Total Locação': 'Total Locação',
		'Valor Total': 'Valor Total',
		'Status_Evento': 'Status Evento',
		'Observacoes': 'Observações',
		'Motivo_Declinio': 'Motivo Declínio'
	}, inplace=True)
	return df

def rename_colunas_parcelas(df):
	if df is not None and not df.empty:
		df = df.copy()
		df.rename(columns={
			'ID_Parcela': 'ID Parcela',
			'ID_Evento': 'ID Evento',
			'Nome Evento': 'Nome Evento',
			'Categoria Parcela': 'Categoria Parcela',
			'Valor Parcela': 'Valor Parcela',
			'Data Vencimento': 'Data Vencimento',
			'Status_Pagamento': 'Status Pagamento',
			'Data Recebimento': 'Data Recebimento',
			'Repasse_Gazit_Bruto': 'Valor Total Bruto Gazit',
			'Repasse_Gazit_Liquido': 'Valor Total Líquido Gazit',
			'Valor Total Locação': 'Total Locação',
			'Repasse Gazit Bruto Aroos': 'AROO Valor Bruto Gazit',
			'Repasse Gazit Liquido Aroos': 'AROO Valor Líquido Gazit',
			'Repasse Gazit Bruto Anexo': 'ANEXO Valor Bruto Gazit',
			'Repasse Gazit Liquido Anexo': 'ANEXO Valor Líquido Gazit'
		}, inplace=True)
		return df
	else:
		return None
	

def parcela_sem_categoria(serie):
    # Parcela criada pela tela de Eventos da BlueMe (desde 16/11/2026) não tem categoria. Depois de um
    # astype(str), o vazio vira 'None' ou 'nan'.
    return serie.isna() | serie.astype(str).str.strip().isin(['', 'None', 'nan', 'NaN'])


def calcular_repasses_gazit_parcelas(df_parcelas, df_eventos, so_locacao_desde=None):
    # Repasse à Gazit por parcela recebida: 70% da locação das salas Aroo e 30% do Anexo, líquido de 14,53%.
    # Regra antiga (EPM): só a parcela marcada como Locação, rateada entre as salas pela proporção de cada uma
    # no total de locação. Regra da BlueMe (BLUEME-565, 16/12/2026): a parcela não tem categoria e é uma fatia
    # do total do evento, levando a parte de cada sala na mesma proporção (parcela / valor total do evento).
    # Decide por evento: com alguma parcela categorizada, vale a regra antiga para todas as dele, para nunca
    # contar a locação em dobro.
    # so_locacao_desde (página da Gazit): a parcela Locação do EPM pode trazer junto gerador, mão de obra e outros
    # itens. Na parcela recebida a partir dessa data, ou ainda não recebida, o repasse é só sobre a locação: ela leva
    # a locação do evento na proporção dela na soma das parcelas Locação. A recebida antes fica na regra antiga.
    # Passe só parcelas válidas (sem estornada nem cancelada).
    df_eventos['Valor Locacao Total Aroos'] = (
        df_eventos['Valor Locação Aroo 1'] +
        df_eventos['Valor Locação Aroo 2'] +
        df_eventos['Valor Locação Aroo 3']
    )
    df_parcelas = df_parcelas.merge(
        df_eventos[[
            'ID Evento', 'Total Gazit', 'Total Gazit Aroos', 'Total Gazit Anexo',
            'Valor Total Locação', 'Valor Locacao Total Aroos',
            'Valor Locação Anexo', 'Valor Locação Notie', 'Valor Locação Mirante',
            'Valor Total Evento'
        ]],
        how='inner', on='ID Evento'
    )

    colunas_float = [
        'Repasse_Gazit_Bruto', 'Repasse_Gazit_Liquido',
        'Repasse Gazit Bruto Aroos', 'Repasse Gazit Liquido Aroos',
        'Repasse Gazit Bruto Anexo', 'Repasse Gazit Liquido Anexo',
        'Valor Parcela AROO', 'Valor Parcela ANEXO',
        'Valor Parcela Notie', 'Valor Parcela Mirante'
    ]
    for col in colunas_float:
        if col not in df_parcelas.columns:
            df_parcelas[col] = 0.0

    sem_categoria = parcela_sem_categoria(df_parcelas['Categoria Parcela'])
    evento_com_categoria = (~sem_categoria).groupby(df_parcelas['ID Evento']).transform('any')
    rateio_do_total = sem_categoria & ~evento_com_categoria

    soma_locacao = (
        df_parcelas['Valor Parcela'].where(df_parcelas['Categoria Parcela'] == 'Locação', 0)
        .groupby(df_parcelas['ID Evento']).transform('sum')
    )
    if so_locacao_desde is None:
        so_locacao = pd.Series(False, index=df_parcelas.index)
    else:
        recebimento = pd.to_datetime(df_parcelas['Data Recebimento'], errors='coerce')
        so_locacao = recebimento.isna() | (recebimento >= pd.Timestamp(so_locacao_desde))

    for idx, row in df_parcelas.iterrows():
        if row['Categoria Parcela'] == 'Locação':
            base = row['Valor Total Locação']
            if so_locacao.loc[idx] and base:
                base = max(base, soma_locacao.loc[idx])
        elif rateio_do_total.loc[idx]:
            base = row['Valor Total Evento']
        else:
            base = 0
        if pd.notna(base) and base != 0:
            porcentagem = row['Valor Parcela'] / base
            df_parcelas.at[idx, 'Valor Parcela AROO'] = round(row['Valor Locacao Total Aroos'] * porcentagem, 2)
            df_parcelas.at[idx, 'Valor Parcela ANEXO'] = round(row['Valor Locação Anexo'] * porcentagem, 2)
            df_parcelas.at[idx, 'Valor Parcela Notie'] = round(row['Valor Locação Notie'] * porcentagem, 2)
            df_parcelas.at[idx, 'Valor Parcela Mirante'] = round(row['Valor Locação Mirante'] * porcentagem, 2)
            df_parcelas.at[idx, 'Repasse_Gazit_Bruto'] = round(row['Total Gazit'] * porcentagem, 2)
            df_parcelas.at[idx, 'Repasse Gazit Bruto Aroos'] = round(row['Total Gazit Aroos'] * porcentagem, 2)
            df_parcelas.at[idx, 'Repasse Gazit Bruto Anexo'] = round(row['Total Gazit Anexo'] * porcentagem, 2)
        else:
            df_parcelas.at[idx, 'Repasse_Gazit_Bruto'] = 0.0
            df_parcelas.at[idx, 'Repasse Gazit Bruto Aroos'] = 0.0
            df_parcelas.at[idx, 'Repasse Gazit Bruto Anexo'] = 0.0
            df_parcelas.at[idx, 'Valor Parcela AROO'] = 0.0
            df_parcelas.at[idx, 'Valor Parcela ANEXO'] = 0.0
            df_parcelas.at[idx, 'Valor Parcela Notie'] = 0.0
            df_parcelas.at[idx, 'Valor Parcela Mirante'] = 0.0

    mask = (df_parcelas['Categoria Parcela'] == 'Locação') | rateio_do_total
    df_parcelas.loc[mask, 'Repasse_Gazit_Liquido'] = (df_parcelas.loc[mask, 'Repasse_Gazit_Bruto'] * 0.8547).round(2)
    df_parcelas.loc[mask, 'Repasse Gazit Liquido Aroos'] = (df_parcelas.loc[mask, 'Repasse Gazit Bruto Aroos'] * 0.8547).round(2)
    df_parcelas.loc[mask, 'Repasse Gazit Liquido Anexo'] = (df_parcelas.loc[mask, 'Repasse Gazit Bruto Anexo'] * 0.8547).round(2)
    df_parcelas['Rateio do Total'] = rateio_do_total

    return df_parcelas
