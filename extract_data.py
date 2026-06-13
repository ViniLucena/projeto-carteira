import datetime
import pandas as pd
import yfinance as yf

# Fallback para o type checker não reclamar
try:
    from yfinance.exceptions import YFinanceError
except ImportError:  # pragma: no cover
    YFinanceError = Exception

def extrair_dados_mercado():
    # 1. Mapeamento: ticker B3 -> metadados
    ativos = {
        "VALE3.SA":  {"type": "ACAO", "name": "Vale S.A."},
        "ITUB4.SA":  {"type": "ACAO", "name": "Itaú Unibanco Holding S.A."},
        "EGIE3.SA":  {"type": "ACAO", "name": "Engie Brasil Energia S.A."},
        "HGLG11.SA": {"type": "FII",  "name": "CGHG Logística FII"},
        "KNRI11.SA": {"type": "FII",  "name": "Kinea Renda Imobiliária FII"},
        "KNCR11.SA": {"type": "FII",  "name": "Kinea Recebíveis Imobiliários FII"},
    }

    # 2. Período: 3 anos até hoje
    data_fim = datetime.date.today()
    data_inicio = data_fim - datetime.timedelta(days=3 * 365)
    print(f"Iniciando extração de {data_inicio} até {data_fim}...")

    #3. Coleta e armazenamento dos ativos
    registros = []
    tickers_validos = []

    for ticker, meta in ativos.items():
        try:
            ativo = yf.Ticker(ticker)
            df_hist = ativo.history(start=data_inicio, end=data_fim, auto_adjust=True)

            if df_hist.empty:
                print(f"Nenhum dado para {ticker}")
                continue

            # Garantindo que o índice é DatetimeIndex (para o Pylance não reclamar)
            if not isinstance(df_hist.index, pd.DatetimeIndex):
                print(f"Índice inesperado para {ticker}, pulando.")
                continue

            # Converte timezone para America/Sao_Paulo e depois remove tz info (para o Pylance não reclamar)
            if df_hist.index.tz is not None:
                df_hist.index = df_hist.index.tz_convert('America/Sao_Paulo').tz_localize(None)

            if 'Close' not in df_hist.columns or 'Volume' not in df_hist.columns:
                print(f"Colunas inesperadas para {ticker}: {df_hist.columns}")
                continue

            # Usando pd.DatetimeIndex para acessar .date (para o Pylance não reclamar)
            datas = pd.DatetimeIndex(df_hist.index).date
            # Criando um dataframe temporário para cada ticker
            df_temp = pd.DataFrame({
                'date': datas,
                'ticker': ticker.replace('.SA', ''),
                'tipo': meta['type'],
                'nome': meta['name'],
                'adj_close': df_hist['Close'].round(2),
                'volume': df_hist['Volume'].fillna(0).astype(int)
            })

            registros.append(df_temp)
            tickers_validos.append(ticker)
            print(f"{ticker}: {len(df_temp)} dias extraídos")

        except YFinanceError as e:
            print(f"Erro no ticker {ticker}: {e}")
        except Exception as e:
            print(f"Erro inesperado {ticker}: {e}")

    if not registros:
        print("Nenhum dado foi extraído.")
        return None, None

    # 4. Concatena tudo
    df_final = pd.concat(registros, ignore_index=True)
    df_final.sort_values(['ticker', 'date'], inplace=True)
    df_final.reset_index(drop=True, inplace=True)

    print(f"\nExtração concluída: {len(tickers_validos)} ativos, {len(df_final)} registros.")
    return df_final, ativos


if __name__ == "__main__":
    df, mapeamento = extrair_dados_mercado()
    if df is not None:
        print("\n--- AMOSTRA DO DATAFRAME TRATADO ---")
        print(df.head(10))