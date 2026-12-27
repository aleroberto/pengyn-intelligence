# Pengyn Intelligence

MVP de conciliação de vendas e recebimentos a partir de arquivos CSV. A aplicação compara valores esperados com valores efetivamente recebidos, classifica divergências e apresenta um resumo pela linha de comando.

> **Status:** MVP local funcional em evolução. O escopo implementado é a conciliação por CSV; integrações bancárias, dashboards, persistência histórica, IA, RAG e agentes permanecem no roadmap.

## Problema tratado

Informações de vendas e recebimentos podem estar em arquivos ou sistemas diferentes. A conciliação procura responder:

- Quais vendas têm recebimento correspondente?
- Quais vendas ainda não aparecem nos recebimentos?
- Quais recebimentos não possuem venda correspondente?
- Quais valores divergem?
- Qual é o valor financeiro agregado das divergências?

## Fluxo implementado

```mermaid
flowchart LR
    A[vendas.csv] --> C[Leitura e validação]
    B[recebimentos.csv] --> C
    C --> D[Normalização de IDs e valores]
    D --> E[Conciliação por external_id]
    E --> F[Classificação]
    F --> G[Resumo na CLI]
```

## Formato de entrada

Vendas:

```csv
external_id,expected_net
PED-1001,100.00
PED-1002,250.00
```

Recebimentos:

```csv
external_id,amount
PED-1001,100.00
PED-1002,240.00
```

Os valores são convertidos para centavos usando `Decimal`, evitando comparação monetária baseada em ponto flutuante.

## Regras atuais

| Situação | Classificação |
|---|---|
| Venda e recebimento com o mesmo valor | Conciliado |
| Venda sem recebimento | `sales_without_receipt` |
| Recebimento sem venda | `receipts_without_sale` |
| Venda e recebimento com valores diferentes | `amount_mismatch` |

**IDs duplicados:** a política atual considera a última ocorrência do ID no arquivo. A quantidade de duplicidades é exibida no resumo para que a substituição não aconteça silenciosamente.

**IDs vazios:** linhas sem `external_id` são ignoradas. Valores monetários ausentes, inválidos ou não finitos interrompem a conciliação com indicação do arquivo e da linha. Colunas adicionais são ignoradas.

O valor total das divergências soma a diferença absoluta dos pares divergentes e o valor integral das vendas ou recebimentos sem correspondência. É um indicador de exposição identificada, não uma estimativa de perda contábil confirmada.

## Executar localmente

Requer Python 3.12 ou superior.

```bash
git clone https://github.com/aleroberto/pengyn-intelligence.git
cd pengyn-intelligence

python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

pip install -e ".[dev]"
python -m pengyn_intelligence reconcile tests/fixtures/vendas.csv tests/fixtures/recebimentos.csv
```

## Saída

O resumo informa totais de vendas e recebimentos, quantidade conciliada, itens sem correspondência, divergências de valor, IDs duplicados em cada fonte e valor agregado das divergências.

Para entradas inválidas, a CLI retorna código de saída `2` e escreve uma mensagem diagnóstica em stderr.

## Testes

```bash
python -m pytest
```

A suíte cobre conciliação, valores monetários, duplicidades, IDs vazios, arquivos sem registros, fixtures e comportamento da CLI.

## Estrutura

```text
.
├── docs/product/vision.md
├── src/pengyn_intelligence/
│   ├── cli.py
│   └── reconcile.py
├── tests/
│   ├── fixtures/
│   ├── test_cli.py
│   └── test_reconcile.py
├── .gitignore
└── pyproject.toml
```

## Próximas evoluções

1. Definir regras de negócio para estornos, chargebacks, taxas e conciliação parcial.
2. Gerar arquivo detalhado de ocorrências, além do resumo agregado.
3. Persistir histórico de execuções e permitir comparação entre períodos.
4. Adicionar contratos de dados e validações por origem.
5. Criar uma interface de investigação somente depois de estabilizar o modelo de ocorrências.

A visão de produto em `docs/product/vision.md` descreve possibilidades futuras e não deve ser interpretada como funcionalidades já entregues.
