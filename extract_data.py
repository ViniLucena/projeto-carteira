import os
import datetime
import pandas as pd
import yfinance as yf
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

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

def carregar_dados_banco(df, mapeamento):
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")
    
    if not db_url:
        print("ERRO: DATABASE_URL não encontrada no .env")
        return
    
    print("\nConectando ao banco de dados no supabase...")
    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            # 1. Inserir os ativos na tabela assets (ignorando os que já existem)
            print("Sincronizando o cadastro de ativos...")
            for ticker, meta in mapeamento.items():
                ticker_limpo = ticker.replace('.SA', '')
                query = text("""
                    INSERT INTO assets (ticker, name, asset_type)
                    VALUES (:ticker, :name, :type)
                    ON CONFLICT (ticker) DO NOTHING;
                """)
                conn.execute(query, {"ticker": ticker_limpo, "name": meta['name'], "type": meta['type']})
            # Efetivando os inserts
            conn.commit()
            # 2. Recuperando os IDs no banco para fazer o relacionamento das tabelas
            result = conn.execute(text("SELECT id, ticker FROM assets"))
            mapa_ids = {row.ticker : row.id for row in result}
            
        # 3. Preparar o dataframe para a tabela asset_prices
        print("Preparando dados de preço para a inserção...")
        df_banco = df.copy()
        
        # Mapeia o nome do ticker para o id real no banco
        df_banco['asset_id'] = df_banco['ticker'].map(mapa_ids)
        
        if df_banco['asset_id'].isna().any():
            tickers_faltando = df_banco[df_banco['asset_id'].isna()]['ticker'].unique()
            raise ValueError(f"Tickers sem ID no banco: {tickers_faltando}")
        
        # Filtrando apenas as colunas que a tabela asset_prices aceita
        df_banco = df_banco[['asset_id', 'date', 'adj_close', 'volume']]
        
        # 4. Inserir os preços no banco com tratamento de duplicatas (Upsert)
        print("Salvando histórico de preços e ignorando dados já existentes...")
        
        # Converte o DataFrame para uma lista de dicionários para usar com o SQLAlchemy
        registros_precos = df_banco.to_dict(orient='records')
        
        with engine.connect() as conn:
            query_upsert = text("""
                INSERT INTO asset_prices (asset_id, date, adj_close, volume)
                VALUES (:asset_id, :date, :adj_close, :volume)
                ON CONFLICT (asset_id, date) DO NOTHING;
            """)
            
            # O SQLAlchemy itera sobre os dicionários e insere um a um
            # O que for repetido, o banco ignora
            conn.execute(query_upsert, registros_precos)
            conn.commit()
            
        print("Carga finalizada. Novas cotações (se houver) foram incluídas.")

    except Exception as e:
        print(f"Erro durante a carga no banco: {e}")
    

if __name__ == "__main__":
    # Fase de extração e transformação
    df_final, mapeamento_ativos = extrair_dados_mercado()
    
    # Fase de carga no banco de dados
    if df_final is not None:
        carregar_dados_banco(df_final, mapeamento_ativos)