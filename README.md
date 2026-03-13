# Ponderada – Fluxo de Integração como Código

**Aluno:** Ryan Botelho Gartlan  
**Módulo:** ES09 – Engenharia de Software | Inteli  
**Integração:** INT3 – Serviço de Cálculo de Impostos (Regras Fiscais por Estado)  
**Projeto:** ASIS TaxTech

---

## O que é

Implementação de um fluxo de integração como código usando BDD (pytest-bdd + Gherkin). A INT3 afere a integração entre o sistema ASIS TaxTech e o serviço de cálculo de impostos, validando alíquotas ICMS por estado, controle de versões, integridade de regras e resiliência a falhas.

**34 testes passando** cobrindo táticas de Resistir, Detectar e Recuperar.

## Como executar

```bash
pip install -r requirements.txt
python3 -m pytest src/int3/tests/ -v
```

## Estrutura

```
├── ponderada_int3.md                         # Documento completo da ponderada
├── requirements.txt
├── pytest.ini
└── src/int3/
    ├── calculo_imposto_service.py            # Interface do serviço + CircuitBreaker
    ├── massa_dados.py                        # Alíquotas ICMS, versões, hashes
    ├── features/
    │   └── int3_calculo_impostos.feature     # 16 cenários BDD (3 Scenario Outlines)
    └── tests/
        ├── conftest.py                       # Fixtures
        └── test_int3_calculo_impostos.py     # Step definitions + funções de aferição
```

## Documento da ponderada

O relatório completo com a descrição da estrutura de integração (item a) e o controle de qualidade como código (item b) está em [ponderada_int3.md](ponderada_int3.md).
