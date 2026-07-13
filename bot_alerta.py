import os
import requests
from sqlalchemy import create_engine
from dotenv import load_dotenv
from src.optimizer import get_historical_prices, calculate_metrics, optimize_portfolio

def executar_rotina_alerta():
    print("Iniciando varredura quantitativa da carteira")
    
    # 1. Carrega credenciais
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")
    webhook_n8n = os.getenv("N8N_WEBHOOK_URL")
    
    if not db_url:
        raise ValueError("DATABASE_URL não encontrada.")

    # 2. Conecta ao banco e roda o motor quantitativo
    engine = create_engine(db_url)
    df_precos = get_historical_prices(engine)
    
    _, retornos_anuais, _, matriz_covariancia, _ = calculate_metrics(df_precos)
    
    print("Simulando cenários de Markowitz")
    # No bot, podemos usar menos simulações (ex: 5000) para economizar processamento, 
    # já que ele rodará em background
    _, alocacao_ideal = optimize_portfolio(retornos_anuais, matriz_covariancia, num_simulacoes=5000)

    # 3. Formata a mensagem de alerta
    mensagem = "ALERTA DE REBALANCEAMENTO QUANTITATIVO\n\n"
    mensagem += "A alocação ideal (Máximo Sharpe) atualizada é:\n"
    
    # Ordena do maior peso para o menor
    ativos_ordenados = sorted(alocacao_ideal.items(), key=lambda x: x[1], reverse=True)
    for ativo, peso in ativos_ordenados:
        mensagem += f"{ativo}: {peso * 100:.2f}%\n"

    # 4. Disparo do Alerta
    print("\n" + mensagem) # Imprime no terminal local para debug
    
    if webhook_n8n:
        try:
            payload = {"text": mensagem}
            resposta = requests.post(webhook_n8n, json=payload)
            resposta.raise_for_status()
            print("Alerta disparado com sucesso para o n8n!")
        except Exception as e:
            print(f"Erro ao enviar webhook para o n8n: {e}")
    else:
        print("Variável N8N_WEBHOOK_URL não encontrada. O alerta foi gerado apenas no terminal.")

if __name__ == "__main__":
    executar_rotina_alerta()