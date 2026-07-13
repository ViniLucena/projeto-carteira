import pandas as pd
import numpy as np

def get_historical_prices(engine):
    """
    Extrai a série temporal de preços do banco de dados e pivota 
    para o formato de matriz (linhas = datas, colunas = ativos).
    """
    query = """
        SELECT a.ticker, ap.date, ap.adj_close
        FROM asset_prices ap
        JOIN assets a ON ap.asset_id = a.id
        ORDER BY ap.date ASC;
    """
    df_raw = pd.read_sql(query, engine)
    df_raw['date'] = pd.to_datetime(df_raw['date'])
    
    df_precos = df_raw.pivot(index='date', columns='ticker', values='adj_close')
    df_precos.dropna(inplace=True)
    
    return df_precos

def calculate_metrics(df_precos, taxa_livre_risco=0.105):
    """
    Calcula retornos logarítmicos, volatilidade, matriz de covariância 
    e Índice de Sharpe da carteira.
    """
    dias_uteis = 252
    
    # Retornos logarítmicos
    df_retornos = (df_precos / df_precos.shift(1)).apply(np.log).dropna()

    # Métricas Anualizadas
    retornos_anuais = df_retornos.mean() * dias_uteis
    volatilidade_anual = df_retornos.std() * np.sqrt(dias_uteis)
    matriz_covariancia = df_retornos.cov() * dias_uteis

    # Índice de Sharpe
    sharpe_ratio = (retornos_anuais - taxa_livre_risco) / volatilidade_anual

    return df_retornos, retornos_anuais, volatilidade_anual, matriz_covariancia, sharpe_ratio

def optimize_portfolio(retornos_anuais, matriz_covariancia, taxa_livre_risco=0.105, num_simulacoes=10000):
    """
    Roda a simulação de Monte Carlo e retorna os dados de todas as simulações,
    além dos pesos matemáticos exatos da Carteira Ótima (Máximo Sharpe).
    """
    num_ativos = len(retornos_anuais)
    
    resultados_retorno = []
    resultados_volatilidade = []
    resultados_pesos = []
    resultados_sharpe = []

    for _ in range(num_simulacoes):
        # Gera pesos aleatórios que somam 100%
        pesos = np.random.random(num_ativos)
        pesos /= np.sum(pesos)
        
        # Cálculo de Risco e Retorno da simulação
        retorno_carteira = np.dot(pesos, retornos_anuais)
        volatilidade_carteira = np.sqrt(np.dot(pesos.T, np.dot(matriz_covariancia, pesos)))
        sharpe_carteira = (retorno_carteira - taxa_livre_risco) / volatilidade_carteira
        
        # Armazena os resultados
        resultados_retorno.append(retorno_carteira)
        resultados_volatilidade.append(volatilidade_carteira)
        resultados_sharpe.append(sharpe_carteira)
        resultados_pesos.append(pesos)

    # Consolida em um DataFrame
    df_simulacao = pd.DataFrame({
        'Retorno': resultados_retorno,
        'Volatilidade': resultados_volatilidade,
        'Sharpe': resultados_sharpe
    })

    # Isola a Carteira Ótima
    indice_max_sharpe = df_simulacao['Sharpe'].idxmax()
    pesos_otimos = resultados_pesos[indice_max_sharpe]
    
    # Formata os pesos ótimos em um dicionário para fácil leitura
    tickers = retornos_anuais.index
    alocacao_ideal = {tickers[i]: pesos_otimos[i] for i in range(num_ativos)}

    return df_simulacao, alocacao_ideal