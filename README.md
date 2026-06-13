# 📈 Fundo Pessoal: Engenharia de Software Aplicada à Análise de Risco Quantitativo

Este projeto consiste no desenvolvimento de um sistema automatizado em Python para a gestão e análise estatística de risco de um portfólio pessoal de investimentos multimercado.

O objetivo principal é mitigar o risco de cauda e otimizar a alocação de capital utilizando modelos de finanças quantitativas aplicados a ativos da B3 (Ações e Fundos Imobiliários) e Renda Fixa.

---

## 🏗️ Arquitetura do Sistema e Pipeline de Dados

O projeto é estruturado de forma modular, dividindo-se em três camadas:

1. **Camada de Extração (ETL):** Scripts em Python que consomem APIs financeiras, tratam inconsistências de séries temporais e normalizam fusos horários.
2. **Camada de Armazenamento:** Banco de dados relacional (PostgreSQL) para persistência de dados históricos e metadados dos ativos.
3. **Motor Quantitativo:** Módulo estatístico para cálculo de matrizes matemáticas, métricas de risco e otimização de portfólio.

---

## 🎯 Escopo do MVP (Fase 1 - Concluída)

Nesta primeira fase, o foco foi estabelecer a robustez da ingestão de dados e o cálculo das métricas de volatilidade e correlação base.

### Ativos Escolhidos para o Teste (Fase Inicial):

- **Ações:** `VALE3` (Commodities/Câmbio), `ITUB4` (Setor Financeiro/Ciclo Interno), `EGIE3` (Setor Defensivo/Energia).
- **Fundos Imobiliários:** `HGLG11` (Tijolo/Logística), `KNRI11` (Tijolo/Híbrido), `KNCR11` (Papel/Crédito indexado ao CDI).

### Janela Temporal:

- Histórico de **3 anos de cotações diárias** (~750 observações por ativo), garantindo convergência estatística e captura de ciclos completos de política monetária (Selic).

### Métricas Calculadas pelo Motor Core:

- **Retorno Diário Logarítmico:** Base aditiva temporal para modelos quantitativos.
- **Volatilidade Histórica Anualizada:** Mensuração do desvio padrão dos retornos escalada por $\sqrt{252}$.
- **Matriz de Covariância & Correlação de Pearson:** Identificação de descorrelação real entre as classes de ativos.

---

## 🛠️ Tecnologias Utilizadas

- **Linguagem:** Python 3.11+
- **Manipulação de Dados:** Pandas, NumPy
- **Provedor de Dados:** Yahoo Finance API (`yfinance`)
- **Banco de Dados (Próximo Passo):** PostgreSQL / Supabase
- **Linter / Formatação:** Pylance / Black

---
