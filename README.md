# 📈 Fundo Pessoal: Engenharia de Software Aplicada à Análise de Risco Quantitativo

Este projeto consiste no desenvolvimento de um sistema automatizado em Python para a gestão e análise estatística de risco de um portfólio pessoal de investimentos multimercado.

O objetivo principal é mitigar o risco de cauda e otimizar a alocação de capital utilizando modelos de finanças quantitativas aplicados a ativos da B3 (Ações e Fundos Imobiliários) e Renda Fixa.

---

## 🏗️ Arquitetura do Sistema e Pipeline de Dados

O projeto é estruturado de forma modular, dividindo-se em três camadas principais:

1. **Camada de Extração (ETL):** Scripts em Python que consomem APIs financeiras, tratam inconsistências de séries temporais e normalizam fusos horários.
2. **Camada de Armazenamento:** Banco de dados relacional em nuvem para persistência de dados históricos, utilizando restrições de unicidade e inserções idempotentes (Upsert).
3. **Motor Quantitativo (Em desenvolvimento):** Módulo estatístico para cálculo de matrizes matemáticas, métricas de risco e otimização de portfólio.

---

## 🎯 Escopo do Projeto e Fases

### Fase 1: Engenharia de Dados (Concluída)

Estabelecimento da fundação de dados, garantindo a ingestão robusta e armazenamento seguro.

- **Ativos Escolhidos:**
  - **Ações:** `VALE3` (Commodities/Câmbio), `ITUB4` (Setor Financeiro), `EGIE3` (Setor Defensivo).
  - **Fundos Imobiliários:** `HGLG11` (Logística), `KNRI11` (Híbrido), `KNCR11` (Crédito indexado ao CDI).
- **Janela Temporal:** Histórico de **3 anos de cotações diárias** (~750 observações por ativo).
- **Pipeline:** Extração via `yfinance`, mapeamento de chaves estrangeiras via Pandas e persistência idempotente no PostgreSQL utilizando `SQLAlchemy`.

### Fase 2: Motor Quantitativo (Próximo Passo)

Implementação do core matemático para análise quantitativa da carteira.

- **Retorno Diário Logarítmico:** Base aditiva temporal para modelos quantitativos.
- **Volatilidade Histórica Anualizada:** Mensuração do desvio padrão dos retornos escalada por $\sqrt{252}$.
- **Matriz de Covariância & Correlação de Pearson:** Identificação de descorrelação real entre as classes de ativos para mitigação de risco de cauda.

---

## 🛠️ Tecnologias Utilizadas

- **Linguagem:** Python 3.11+
- **Manipulação de Dados:** Pandas, NumPy
- **Provedor de Dados:** Yahoo Finance API (`yfinance` / `curl_cffi`)
- **Banco de Dados:** PostgreSQL (Hospedado no Supabase)
- **Integração / ORM:** SQLAlchemy, python-dotenv
- **Linter / Formatação:** Pylance / Black

---

## 🚀 Como Rodar o Projeto Localmente

### 1. Clonar o repositório e configurar o ambiente virtual

```bash
git clone [https://github.com/seu-usuario/seu-repositorio.git](https://github.com/seu-usuario/seu-repositorio.git)
cd seu-repositorio
python -m venv .venv
source .venv/bin/activate  # No Windows: .venv\Scripts\activate
```

### 2. Instalar as dependências

pip install -r requirements.txt

### 3. Configurar as credenciais

Crie um arquivo chamado .env na raiz do projeto e adicione a sua string de conexão direta do Supabase:

DATABASE_URL="postgresql://postgres:[SUA_SENHA]@aws-0-sa-east-1.pooler.supabase.com:5432/postgres"

### 4. Executar a extração e carga de dados (ETL)

python extract_data.py
