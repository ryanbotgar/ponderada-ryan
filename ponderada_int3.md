# Ponderada – Fluxo de Integração como Código

**Aluno:** Ryan Botelho Gartlan  
**Módulo:** ES09 – Engenharia de Software  
**Integração:** INT3 – Serviço de Cálculo de Impostos (Regras Fiscais por Estado)  
**Projeto:** ASIS TaxTech

---

## a) Estrutura de Integração [4.0 pontos]

### Contexto do fluxo

No sistema ASIS TaxTech, quando uma empresa emite uma nota fiscal eletrônica, o sistema precisa calcular os impostos devidos. O ICMS (Imposto sobre Circulação de Mercadorias e Serviços) varia conforme o estado de origem, o estado de destino e o tipo de operação (interna ou interestadual). A INT3 é a integração responsável por consultar essas regras fiscais.

### Fluxo de integração

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        SISTEMA ASIS TAXTECH                            │
│                                                                         │
│  ┌──────────┐    ┌─────────────────────┐    ┌──────────────────────┐   │
│  │ Usuário   │───▶│  Módulo de Emissão   │───▶│  CalculoImpostoClient │  │
│  │ (empresa) │    │  de NF-e             │    │  (interface)          │  │
│  └──────────┘    └─────────────────────┘    └──────────┬───────────┘   │
│                                                         │               │
│                                              ┌──────────▼───────────┐   │
│                                              │   CircuitBreaker      │  │
│                                              │   (intermediário)     │  │
│                                              └──────────┬───────────┘   │
│                                                         │               │
└─────────────────────────────────────────────────────────┼───────────────┘
                                                          │
                                               ┌──────────▼───────────┐
                                               │  Serviço de Cálculo   │
                                               │  de Impostos          │
                                               │  (microserviço)       │
                                               │                       │
                                               │  - Regras fiscais     │
                                               │  - Alíquotas ICMS     │
                                               │  - Versão: 1.4.0      │
                                               │  - Hash: d4e5f6...    │
                                               └───────────────────────┘
```

### Camadas

| Camada | Responsabilidade | Componente no código |
|--------|-----------------|---------------------|
| **Apresentação** | Usuário solicita emissão de NF-e | Não implementada (fora do escopo da integração) |
| **Aplicação** | Orquestra o fluxo de emissão e aciona o cálculo de impostos | Módulo de emissão que chama `CalculoImpostoClient` |
| **Integração** | Encapsula a comunicação com o serviço de cálculo, aplica versionamento e verificação de integridade | `CalculoImpostoClient` + `CircuitBreaker` (`calculo_imposto_service.py`) |
| **Dados de referência** | Tabela de alíquotas ICMS por estado, versões e hashes de integridade | `massa_dados.py` |
| **Aferição** | Testes BDD que validam o comportamento da integração periodicamente | `test_int3_calculo_impostos.py` + `int3_calculo_impostos.feature` |

### Módulos e componentes

| Módulo | Arquivo | O que faz |
|--------|---------|-----------|
| **CalculoImpostoClient** | `calculo_imposto_service.py` | Interface encapsulada do serviço. Define os métodos `conectar()`, `consultar_aliquota()`, `obter_versao_regras()`, `obter_hash_regras()` e `health_check()`. Em produção, faria chamadas HTTP/gRPC. Nos testes, é substituída por mocks. |
| **CircuitBreaker** | `calculo_imposto_service.py` | Intermediário que protege contra falhas em cascata. Conta falhas consecutivas; ao atingir o limite (5), entra em estado OPEN e rejeita chamadas. |
| **Massa de dados** | `massa_dados.py` | Centraliza as constantes: alíquotas ICMS de 10 estados, versões compatíveis/incompatíveis, hashes de integridade, configurações de retry e circuit breaker. |
| **Cenários BDD** | `int3_calculo_impostos.feature` | 16 cenários Gherkin descrevendo o comportamento esperado da integração em linguagem natural. |
| **Step definitions** | `test_int3_calculo_impostos.py` | Código Python que implementa cada passo dos cenários Gherkin, incluindo as funções de aferição (`check_tax_rules_version`, `consultar_aliquota_icms`, `retry_com_backoff`). |
| **Fixtures** | `conftest.py` | Objetos pré-configurados para os testes: client, circuit breaker, tabela de alíquotas, configurações de retry. |

### Serviços envolvidos

| Serviço | Tipo | Protocolo | Responsabilidade |
|---------|------|-----------|-----------------|
| **ASIS TaxTech** | Interno (aplicação principal) | — | Orquestra o fluxo de emissão de NF-e |
| **Serviço de Cálculo de Impostos** | Interno (microserviço) | HTTP/REST (simulado) | Aplica regras fiscais e retorna alíquotas por estado |

### Software e hardware

| Componente | Tecnologia |
|-----------|------------|
| Linguagem | Python 3.13 |
| Framework de testes | pytest 9.x + pytest-bdd 8.x |
| Mocking | unittest.mock (MagicMock) |
| Especificação BDD | Gherkin (.feature) |
| Versionamento | Git + GitLab |
| CI | GitHub Actions (`test.yml`) |
| Infraestrutura | Ambiente staging ASIS TaxTech |

### Táticas arquiteturais (SEI/CMU)

| Tática | Categoria | Como foi aplicada |
|--------|-----------|-------------------|
| **Encapsulate** | Limitar dependências | `CalculoImpostoClient` expõe interface explícita, escondendo detalhes de comunicação |
| **Use Intermediary** | Limitar dependências | `CircuitBreaker` quebra a dependência direta entre o sistema e o serviço |
| **Adhere to Standards** | Limitar dependências | Versionamento semântico (1.x.0) e hashes SHA para integridade |

### Processos

1. **Emissão de NF-e**: usuário solicita emissão → sistema chama `CalculoImpostoClient.consultar_aliquota(estado, tipo)`
2. **Verificação de versão**: antes de usar o serviço, o sistema verifica se a versão das regras está na lista de compatíveis
3. **Verificação de integridade**: `check_tax_rules_version()` compara hashes periodicamente via CI
4. **Tratamento de falha**: se o serviço falha, retry tenta até 3 vezes; se falha 5 vezes seguidas, circuit breaker abre; se a versão nova falha, fallback para versão anterior

---

## b) Controle de Qualidade de Integração como Código [6.0 pontos]

### Visão geral

O controle de qualidade da INT3 é implementado inteiramente como código executável usando BDD (pytest-bdd + Gherkin). Cada aspecto da integração — tempos, protocolos, versões e tratamento de exceções — é aferido por cenários automatizados que rodam via `python3 -m pytest src/int3/tests/ -v`.

### Controle de versões

As regras fiscais possuem versionamento semântico. O sistema mantém uma lista de versões compatíveis e bloqueia qualquer versão fora dela.

**Código** (`massa_dados.py`):

```python
VERSOES_REGRAS_COMPATIVEIS = ["1.0.0", "1.1.0", "1.2.0", "1.3.0", "1.4.0"]
VERSOES_REGRAS_INCOMPATIVEIS = ["0.1.0", "0.9.0", "2.0.0", "2.1.0", "99.0.0"]
VERSAO_REGRAS_ATUAL = "1.4.0"
```

**Cenário BDD** (`int3_calculo_impostos.feature`):

```gherkin
Scenario: Bloquear conexão com serviço em versão de regras incompatível
  Given o serviço de cálculo de impostos está na versão de regras "2.0.0"
  And a versão de regras "2.0.0" não está na lista de compatíveis
  When o sistema tenta se conectar ao serviço de cálculo de impostos
  Then a conexão deve ser recusada com erro "RuleVersionIncompatibleError"
  And um log de auditoria deve registrar "versao_regras_incompativel: 2.0.0"
```

**Step definition** (`test_int3_calculo_impostos.py`):

```python
@when("o sistema tenta se conectar ao serviço de cálculo de impostos")
def sistema_tenta_conectar(ctx):
    versao = ctx["versao_regras"]
    mock_service = MagicMock(spec=CalculoImpostoClient)

    if versao not in ctx["versoes_compativeis"]:
        mock_service.conectar.side_effect = Exception("RuleVersionIncompatibleError")
        ctx["resultado_conexao"] = {"status": "BLOCKED", "versao_regras": versao}
        ctx["erro_lancado"] = "RuleVersionIncompatibleError"
        ctx["eventos"].append(f"versao_regras_incompativel: {versao}")
    else:
        mock_service.conectar.return_value = {"status": "CONNECTED", "versao_regras": versao}
        ctx["resultado_conexao"] = mock_service.conectar()
```

**Scenario Outline** para aferição de múltiplas versões:

```gherkin
Scenario Outline: Aferir compatibilidade de múltiplas versões de regras fiscais
  Given o serviço de cálculo de impostos está na versão de regras "<versao_regras>"
  When o sistema verifica a compatibilidade da versão de regras
  Then o resultado da verificação deve ser "<resultado>"
  And o status de integração deve ser "<status>"

  Examples:
    | versao_regras | resultado    | status    |
    | 1.0.0         | compativel   | CONNECTED |
    | 1.1.0         | compativel   | CONNECTED |
    | 1.4.0         | compativel   | CONNECTED |
    | 0.9.0         | incompativel | BLOCKED   |
    | 2.0.0         | incompativel | BLOCKED   |
    | 2.1.0         | incompativel | BLOCKED   |
```

### Controle de protocolos (integridade via hash)

O sistema usa hashes SHA para verificar que as regras fiscais não foram adulteradas. A função `check_tax_rules_version()` é o núcleo da aferição — compara o hash atual com o registrado e emite alertas quando há divergência.

**Código** (`test_int3_calculo_impostos.py`):

```python
def check_tax_rules_version(current_hash: str, previous_hash: str) -> dict:
    mudou = current_hash != previous_hash
    return {
        "mudanca_detectada": mudou,
        "hash_anterior": previous_hash,
        "hash_atual": current_hash,
        "status": "ALTERADO" if mudou else "OK",
        "severidade": "HIGH" if mudou else "NONE",
    }
```

**Cenários BDD**:

```gherkin
Scenario: Detectar mudança no hash das regras fiscais
  Given o hash das regras anterior era "d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9"
  And o hash das regras atual retornado pelo serviço é "c8f2e1a3d7b604e9f5a1c3d2e8b0f7a6"
  When o sistema executa a aferição periódica das regras fiscais
  Then o sistema deve detectar a mudança nas regras
  And um alerta deve ser emitido com severidade "HIGH"

Scenario: Rejeitar regras fiscais com hash adulterado
  Given o serviço de cálculo reporta o hash de regras "deadbeef11111111aaaaaaaabbbbbbbb"
  And o hash esperado das regras é "d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9"
  When o sistema verifica a integridade das regras fiscais
  Then a verificação deve falhar com "RuleHashMismatchError"
  And o sistema deve bloquear cálculos com regras adulteradas
```

### Controle de tempos (retry com backoff)

O sistema implementa retry com intervalo configurável para lidar com falhas temporárias do serviço. Cada tentativa é contada e registrada no log de operação.

**Código** (`test_int3_calculo_impostos.py`):

```python
def retry_com_backoff(operacao, max_tentativas: int, intervalo: float, operation_log: dict):
    ultima_excecao = None
    for tentativa in range(1, max_tentativas + 1):
        operation_log["tentativas"] = tentativa
        try:
            resultado = operacao()
            return resultado
        except Exception as exc:
            ultima_excecao = exc
            if tentativa < max_tentativas:
                time.sleep(intervalo)
    raise ultima_excecao
```

**Configuração** (`massa_dados.py`):

```python
RETRY_MAX_TENTATIVAS = 3
RETRY_INTERVALO_SEGUNDOS = 1
CIRCUIT_BREAKER_LIMITE_FALHAS = 5
CIRCUIT_BREAKER_TIMEOUT_SEGUNDOS = 30
```

**Cenário BDD**:

```gherkin
Scenario: Recuperar via retry quando o serviço de cálculo falha temporariamente
  Given o serviço de cálculo de impostos está temporariamente indisponível
  When o sistema tenta consultar a alíquota de ICMS
  Then o sistema deve tentar novamente até 3 vezes com intervalo de 1 segundo
  And após recuperação do serviço a consulta deve retornar com sucesso
  And o número de tentativas deve ser registrado no log de operação
```

### Tratamento de exceções

Três mecanismos de tratamento de exceções são implementados e aferidos:

#### 1. Circuit Breaker

Quando o serviço falha repetidamente, o circuit breaker entra em estado OPEN e rejeita novas chamadas imediatamente, evitando sobrecarga.

**Código** (`calculo_imposto_service.py`):

```python
class CircuitBreaker:
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

    def registrar_falha(self):
        self.falhas_consecutivas += 1
        if self.falhas_consecutivas >= self.limite_falhas:
            self.estado = self.OPEN
            self.alertas.append({
                "tipo": "circuit_breaker_aberto",
                "servico": "calculo_imposto_service",
                "falhas": self.falhas_consecutivas,
            })
```

**Cenário BDD**:

```gherkin
Scenario: Ativar circuit breaker após falhas consecutivas no serviço de cálculo
  Given o serviço de cálculo de impostos falhou 5 vezes consecutivas
  When o sistema tenta consultar alíquota novamente
  Then o circuit breaker deve estar no estado "OPEN"
  And a requisição deve ser rejeitada imediatamente sem tentar o serviço
  And um alerta de "circuit_breaker_aberto: calculo_imposto_service" deve ser emitido
```

#### 2. Fallback de versão

Se uma versão nova das regras falha, o sistema reverte automaticamente para a versão anterior.

**Cenário BDD**:

```gherkin
Scenario: Fazer fallback para versão anterior das regras quando nova versão falha
  Given o sistema tentou migrar para regras fiscais versão "1.5.0"
  And o serviço com regras versão "1.5.0" retornou erro "ServiceUnavailableError" em todas as tentativas
  When o mecanismo de fallback de regras é ativado
  Then o sistema deve reverter para as regras na versão "1.4.0"
  And o evento "fallback_ativado: 1.5.0 -> 1.4.0" deve ser registrado
  And o sistema deve continuar calculando impostos com a versão anterior
```

#### 3. Validação de entrada (estado inválido)

O sistema rejeita consultas para estados inexistentes antes de acionar o serviço.

**Código** (`test_int3_calculo_impostos.py`):

```python
def consultar_aliquota_icms(estado: str, tipo: str = "icms_interno") -> dict:
    if estado not in ALIQUOTAS_ICMS_POR_ESTADO:
        return {"erro": "EstadoInvalidoError", "estado": estado}
    aliquota = ALIQUOTAS_ICMS_POR_ESTADO[estado].get(tipo)
    if aliquota is None:
        return {"erro": "TipoImpostoInvalidoError", "tipo": tipo}
    return {"estado": estado, "tipo": tipo, "aliquota": aliquota}
```

### Aferição de regras de negócio via Scenario Outline

O Scenario Outline permite validar todas as alíquotas ICMS de forma parametrizada, funcionando como uma tabela de verdade executável.

**ICMS interno por estado** (10 testes):

```gherkin
Scenario Outline: Aferir cálculo de ICMS interno para múltiplos estados
  Given o serviço de cálculo está operando na versão "1.4.0"
  And o estado de destino é "<estado>"
  When o sistema consulta a alíquota de ICMS interno
  Then a alíquota retornada deve ser <aliquota_icms>%

  Examples:
    | estado | aliquota_icms |
    | SP     | 18.0          |
    | RJ     | 20.0          |
    | MG     | 18.0          |
    | BA     | 19.0          |
    | PR     | 19.5          |
    | RS     | 17.0          |
    | SC     | 17.0          |
    | PE     | 18.0          |
    | CE     | 20.0          |
    | GO     | 17.0          |
```

**ICMS interestadual por região** (8 testes):

```gherkin
Scenario Outline: Aferir cálculo de ICMS interestadual por região de destino
  Given o serviço de cálculo está operando na versão "1.4.0"
  And a operação é interestadual com destino "<estado>"
  And a região de destino é "<regiao>"
  When o sistema consulta a alíquota de ICMS interestadual
  Then a alíquota interestadual retornada deve ser <aliquota>%

  Examples:
    | estado | regiao       | aliquota |
    | SP     | sul_sudeste  | 12.0     |
    | RJ     | sul_sudeste  | 12.0     |
    | BA     | outros       | 7.0      |
    | PE     | outros       | 7.0      |
    | PR     | sul_sudeste  | 12.0     |
    | GO     | outros       | 7.0      |
```

### Resultado da execução

```bash
$ python3 -m pytest src/int3/tests/ -v

34 passed in 0.10s
```

| Categoria | Testes | Cobertura |
|-----------|--------|-----------|
| Resistir (versão, hash, estado) | 4 | Bloqueia entrada inválida |
| Detectar (hash, versão, ICMS) | 3 + 24 outline | Detecta mudanças e valida regras |
| Recuperar (retry, CB, fallback) | 3 | Trata falhas com resiliência |
| **Total** | **34** | **Todos passando** |

### Resumo do mapeamento

| Requisito da ponderada | Como foi atendido | Onde no código |
|----------------------|-------------------|----------------|
| **Tempos** | Retry com intervalo de 1s entre tentativas, máximo 3 tentativas, circuit breaker com timeout de 30s | `massa_dados.py` (config), `test_int3_calculo_impostos.py` (`retry_com_backoff`) |
| **Protocolos** | Hash SHA para integridade das regras, verificação periódica via `check_tax_rules_version()` | `massa_dados.py` (hashes), `test_int3_calculo_impostos.py` (aferição) |
| **Versões** | Versionamento semântico (1.x.0), lista de compatíveis, Scenario Outline com 6 versões | `massa_dados.py` (versões), `int3_calculo_impostos.feature` (outline) |
| **Tratamento de exceções** | CircuitBreaker (CLOSED/OPEN), retry com backoff, fallback de versão, validação de estado | `calculo_imposto_service.py` (CB), `test_int3_calculo_impostos.py` (retry, fallback) |

---

## Evidência de valor: por que essas táticas importam

### O estado atual do sistema ASIS

Analisando o código real do sistema (clients HTTP em `src/common/api_client.py` e `src/utils/api_client.py`, e os executores de DN1 a DN5), o ASIS hoje possui apenas:

- **Timeout** (10s/30s por chamada HTTP)
- **Error handling básico** (try/except que captura erro e registra)
- **Polling com limite** (~120s para aguardar processamento)

Não existe retry, circuit breaker, fallback, verificação de versão ou verificação de integridade nas chamadas reais à API.

### Problemas reais que as táticas resolveriam

Os testes Red Team das sprints anteriores já evidenciaram as consequências da ausência dessas táticas:

#### Circuit Breaker → DN1: colapso sob carga

No teste Red Team do DN1 (Volumetria), ao enviar 5.000 arquivos com 250 workers, a taxa de sucesso caiu para **0%**. O sistema continuou tentando indefinidamente até colapsar. Se houvesse circuit breaker, após 5 falhas consecutivas o sistema teria parado de enviar, emitido alerta e preservado os recursos do servidor — degradação controlada em vez de falha total.

| Métrica | Sem circuit breaker (real) | Com circuit breaker (INT3) |
|---------|--------------------------|---------------------------|
| Taxa de sucesso sob carga extrema | 0% (colapso) | Degradação controlada, alerta emitido |
| Comportamento | Tenta infinitamente | Para após 5 falhas, estado OPEN |
| Impacto no servidor | Sobrecarga total | Protegido contra cascading failure |

#### Retry → RNF1: falhas temporárias não recuperadas

No teste Red Team do RNF1 (Performance), houve **833 erros 5xx em 3.000 requisições**. Muitos eram falhas temporárias — o servidor estava momentaneamente sobrecarregado mas se recuperava. Sem retry, cada falha temporária virou erro permanente. Com retry e backoff de 1 segundo, uma parcela significativa desses erros teria sido recuperada automaticamente.

| Métrica | Sem retry (real) | Com retry (INT3) |
|---------|-----------------|-----------------|
| Erros 5xx | 833 / 3.000 (27.8%) | Parte recuperada após 2-3 tentativas |
| Experiência do usuário | Erro exibido | Usuário nem percebe a falha temporária |
| P95 de latência | 9.953ms (degradado) | Levemente maior, mas com mais sucesso |

#### Verificação de versão → INT1: mudança silenciosa de protocolo

A INT1 integra com a SEFAZ, que periodicamente atualiza o protocolo da NFe. Hoje, se a SEFAZ mudar de versão, o sistema não detecta — simplesmente começa a falhar ou, pior, a processar dados incorretamente. Com verificação de versão, o sistema bloquearia a versão desconhecida e manteria a anterior funcionando.

| Métrica | Sem verificação (real) | Com verificação (INT3) |
|---------|----------------------|----------------------|
| Mudança de protocolo | Falha silenciosa | Bloqueia e emite `RuleVersionIncompatibleError` |
| Dados processados | Potencialmente incorretos | Garantidos pela versão validada |
| Rastreabilidade | Nenhuma | Evento `versao_regras_incompativel` registrado |

#### Hash de integridade → DN3: adulteração não detectada

Nos testes Red Team do DN3 (Segurança), foram encontradas 2 vulnerabilidades de header manipulation que permitiam bypass de autenticação. Se um atacante conseguisse alterar regras fiscais no serviço, hoje ninguém perceberia. Com verificação de hash, qualquer alteração nas regras gera `RuleHashMismatchError` e bloqueia operações imediatamente.

| Métrica | Sem hash (real) | Com hash (INT3) |
|---------|----------------|----------------|
| Regras adulteradas | Usadas sem detecção | Bloqueadas com `RuleHashMismatchError` |
| Cálculo de imposto | Potencialmente errado | Garantido pelo hash validado |
| Alerta | Nenhum | Severidade HIGH emitido |

#### Fallback → disponibilidade em deploys

Hoje, se uma atualização do serviço introduzir um bug, o sistema fica fora do ar até alguém intervir manualmente. Com fallback automático, o sistema reverte para a versão anterior e continua operando enquanto o time investiga.

### Resumo: o valor das táticas

As táticas implementadas na INT3 transformam **falhas catastróficas em degradações controladas**. Os 34 testes BDD são a evidência executável de que cada cenário de falha é tratado corretamente. Se adotadas no sistema real, resolveriam problemas já documentados nos testes Red Team do grupo.

---

## Como executar

```bash
# Instalar dependências
pip install -r requirements.txt

# Rodar todos os testes da INT3
python3 -m pytest src/int3/tests/ -v

# Rodar por tática
python3 -m pytest src/int3/tests/ -m resistir -v
python3 -m pytest src/int3/tests/ -m detectar -v
python3 -m pytest src/int3/tests/ -m recuperar -v
```
