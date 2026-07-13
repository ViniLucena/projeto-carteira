import os
import streamlit as st
import matplotlib
matplotlib.use('Agg') 
import matplotlib.pyplot as pltimport 
import pandas as pd
import numpy as np
import yfinance as yf
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Importando as funcoes quantitativas
from src.optimizer import get_historical_prices, calculate_metrics, optimize_portfolio

# Configuração da página web
st.set_page_config(page_title="Motor Quantitativo", layout="wide")

st.title("Painel de Risco e Otimização de Portfólio")
st.markdown("Monitoramento de risco e cálculo da Fronteira Eficiente de Markowitz.")

# 1. Conexão e Extração
load_dotenv()
db_url = os.getenv("DATABASE_URL")

if not db_url:
    st.error("DATABASE_URL não encontrada. Verifique o arquivo .env")
    st.stop()

# O decorator @st.cache_data evita que o app faça queries no banco toda vez que você clicar em algo
@st.cache_data
def load_data():
    engine = create_engine(db_url)
    return get_historical_prices(engine)

with st.spinner("Extraindo dados do Supabase..."):
    df_precos_completo = load_data()
    # Garante que as datas do banco não tenham fuso horário para alinhar perfeitamente com o YFinance
    df_precos_completo.index = pd.to_datetime(df_precos_completo.index).tz_localize(None)



st.sidebar.header("Adicionar Novo Ativo")
st.sidebar.markdown("Insira um ativo permanentemente no Supabase.")

novo_ticker = st.sidebar.text_input("Digite o Ticker (Ex: AAPL34.SA):").upper()

if st.sidebar.button("Salvar no Banco de Dados"):
    if novo_ticker:
        with st.spinner(f"Processando {novo_ticker}..."):
            try:
                # 1. Valida se o ativo existe no Yahoo Finance
                hist = yf.Ticker(novo_ticker).history(period="3y")
                
                if hist.empty:
                    st.sidebar.error("Ticker não encontrado no Yahoo Finance.")
                else:
                    # 2. Conecta ao Supabase para a transação
                    engine = create_engine(db_url)
                    with engine.begin() as conn:
                        
                        # Verifica se o ativo já está cadastrado para evitar duplicidade
                        query_check = text("SELECT id FROM assets WHERE ticker = :ticker")
                        existe = conn.execute(query_check, {"ticker": novo_ticker}).fetchone()
                        
                        if existe:
                            st.sidebar.warning("Este ativo já existe no banco de dados!")
                        else:
                            # 3. Insere na tabela 'assets' e pega o ID gerado
                            query_insert = text("INSERT INTO assets (ticker) VALUES (:ticker) RETURNING id")
                            novo_id = conn.execute(query_insert, {"ticker": novo_ticker}).scalar()
                            
                            # 4. Prepara a matriz de preços para a tabela 'asset_prices'
                            df_insert = hist[['Close']].copy().reset_index()
                            df_insert.columns = ['date', 'adj_close']
                            df_insert['asset_id'] = novo_id
                            df_insert['date'] = df_insert['date'].dt.tz_localize(None) # Limpa fuso horário
                            
                            # Dispara os preços para o Supabase
                            df_insert.to_sql('asset_prices', con=conn, if_exists='append', index=False)
                            
                            st.sidebar.success(f"{novo_ticker} salvo com sucesso!")
                            
                            # 5. O COMANDO MÁGICO: Limpa o cache e reinicia a página
                            load_data.clear()
                            st.rerun()

            except Exception as e:
                st.sidebar.error(f"Erro ao salvar: {e}")


st.sidebar.markdown("---")
st.sidebar.header("Configurações do Portfólio")

# Extrai todos os tickers disponíveis nas colunas do banco de dados atualizado
todos_os_tickers = list(df_precos_completo.columns)

# Cria o componente de seleção múltipla na barra lateral
tickers_selecionados = st.sidebar.multiselect(
    "Selecione os ativos para otimização:",
    options=todos_os_tickers,
    default=todos_os_tickers # Inicia com todos marcados
)

# Verifica se o usuário deixou pelo menos dois ativos selecionados para poder calcular covariância
if len(tickers_selecionados) < 2:
    st.warning("Selecione pelo menos 2 ativos para realizar a otimização de portfólio.")
    st.stop()

# Filtra a matriz de preços dinamicamente com base na escolha do usuário
df_precos = df_precos_completo[tickers_selecionados]

# 2. Processamento Quantitativo
df_retornos, retornos_anuais, volatilidade_anual, matriz_covariancia, sharpe_ratio = calculate_metrics(df_precos)

with st.spinner("Rodando Simulação de Monte Carlo..."):
    df_simulacao, alocacao_ideal = optimize_portfolio(retornos_anuais, matriz_covariancia)

# 3. Interface: Alocação Ótima
st.header("Alocação Ótima (Máximo Sharpe)")

# Formatação limpa dos pesos
df_pesos = pd.DataFrame(list(alocacao_ideal.items()), columns=['Ativo', 'Peso Ideal (%)'])
df_pesos['Peso Ideal (%)'] = df_pesos['Peso Ideal (%)'] * 100
df_pesos = df_pesos.sort_values(by='Peso Ideal (%)', ascending=False).reset_index(drop=True)

# Exibe a tabela na tela
st.dataframe(df_pesos.style.format({"Peso Ideal (%)": "{:.2f}%"}), use_container_width='stretch')

# 4. Interface: Gráfico da Fronteira Eficiente
st.header("Fronteira Eficiente de Markowitz")

fig, ax = pltimport.subplots(figsize=(10, 6))
scatter = ax.scatter(df_simulacao['Volatilidade'], df_simulacao['Retorno'], 
                     c=df_simulacao['Sharpe'], cmap='viridis', marker='o', s=10, alpha=0.3)

# Destacando a carteira ótima
indice_max_sharpe = df_simulacao['Sharpe'].idxmax()
ax.scatter(df_simulacao.loc[indice_max_sharpe, 'Volatilidade'], 
           df_simulacao.loc[indice_max_sharpe, 'Retorno'], 
           marker='*', color='red', s=400, label='Máximo Sharpe')

pltimport.colorbar(scatter, label='Índice de Sharpe')
ax.set_title('Simulação de 10.000 Portfólios')
ax.set_xlabel('Volatilidade (Risco)')
ax.set_ylabel('Retorno Esperado')
ax.legend()

# Renderiza o gráfico no Streamlit
st.pyplot(fig)

st.markdown("---")
st.header("Calculadora de Aportes (Rebalanceamento)")
st.markdown("Insira os valores abaixo para descobrir a quantidade ideal de cotas para atingir a alocação perfeita.")

# Layout em duas colunas para os inputs do usuário
col1, col2 = st.columns(2)
with col1:
    patrimonio_atual = st.number_input("Patrimônio Atual na Carteira (R$)", min_value=0.0, value=10000.0, step=100.0)
with col2:
    novo_aporte = st.number_input("Novo Aporte do Mês (R$)", min_value=0.0, value=1000.0, step=100.0)

capital_total_alvo = patrimonio_atual + novo_aporte

if capital_total_alvo > 0:
    # 1. Pega a última linha da matriz de preços (o fechamento mais recente)
    ultimos_precos = df_precos.iloc[-1]

    # 2. Cria uma tabela cruzando os pesos ideais com o capital total
    df_ordens = pd.DataFrame(list(alocacao_ideal.items()), columns=['Ativo', 'Peso Ideal'])
    df_ordens['Capital Alvo (R$)'] = df_ordens['Peso Ideal'] * capital_total_alvo
    
    # 3. Mapeia o preço atual para calcular o número de cotas
    df_ordens['Preço Atual (R$)'] = df_ordens['Ativo'].map(ultimos_precos)
    
    # 4. Calcula as cotas totais ideais (arredondando para baixo usando np.floor para não estourar o orçamento)
    df_ordens['Cotas Totais Ideais'] = (df_ordens['Capital Alvo (R$)'] / df_ordens['Preço Atual (R$)']).apply(np.floor)

    # 5. Formatação visual limpa para o Dashboard
    df_ordens_display = df_ordens[['Ativo', 'Peso Ideal', 'Preço Atual (R$)', 'Capital Alvo (R$)', 'Cotas Totais Ideais']].copy()
    df_ordens_display['Peso Ideal'] = (df_ordens_display['Peso Ideal'] * 100).map("{:.2f}%".format)
    df_ordens_display['Preço Atual (R$)'] = df_ordens_display['Preço Atual (R$)'].map("R$ {:.2f}".format)
    df_ordens_display['Capital Alvo (R$)'] = df_ordens_display['Capital Alvo (R$)'].map("R$ {:.2f}".format)
    df_ordens_display['Cotas Totais Ideais'] = df_ordens_display['Cotas Totais Ideais'].astype(int)

    # Exibe a tabela interativa
    st.dataframe(df_ordens_display, use_container_width='stretch')
    
    st.info("**Como usar:** Esta tabela mostra a quantidade **TOTAL** de cotas que você deveria ter de cada ativo na sua corretora hoje. Basta olhar para a sua carteira real e subtrair o que você já tem. A diferença é a ordem exata de compra (ou venda) que você deve lançar no home broker!")