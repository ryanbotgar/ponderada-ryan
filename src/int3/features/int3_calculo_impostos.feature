# INT3: Integração com Serviço de Cálculo de Impostos (Regras Fiscais por Estado)
# RNF: Aferir sincronismo e integridade das regras fiscais estaduais
# Táticas: Resistir (bloquear versão incompatível), Detectar (alertar mudança de regras), Recuperar (retry + fallback)

@rnf_integracao
Feature: INT3 - Cálculo de impostos com regras fiscais por estado
  Como o sistema ASIS TaxTech
  Preciso garantir que o serviço de cálculo de impostos aplique as regras fiscais corretas por estado
  Para que mudanças em alíquotas ou versões de regras sejam detectadas, resistidas ou recuperadas

  Background:
    Given o serviço de cálculo de impostos está inicializado na versão "1.4.0"
    And o hash das regras fiscais registrado é "d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9"
    And as versões de regras compatíveis são "1.0.0", "1.1.0", "1.2.0", "1.3.0", "1.4.0"

  # =========================================================================
  # TÁTICA 1: RESISTIR – Bloquear versão de regras incompatível
  # =========================================================================

  @resistir
  Scenario: Bloquear conexão com serviço em versão de regras incompatível
    Given o serviço de cálculo de impostos está na versão de regras "2.0.0"
    And a versão de regras "2.0.0" não está na lista de compatíveis
    When o sistema tenta se conectar ao serviço de cálculo de impostos
    Then a conexão deve ser recusada com erro "RuleVersionIncompatibleError"
    And um log de auditoria deve registrar "versao_regras_incompativel: 2.0.0"
    And o sistema deve continuar operando com a versão de regras anterior

  @resistir
  Scenario: Aceitar conexão com serviço em versão de regras compatível
    Given o serviço de cálculo de impostos está na versão de regras "1.4.0"
    And a versão de regras "1.4.0" está na lista de compatíveis
    When o sistema tenta se conectar ao serviço de cálculo de impostos
    Then a conexão deve ser estabelecida com sucesso
    And o status do serviço deve ser "CONNECTED"

  @resistir
  Scenario: Rejeitar regras fiscais com hash adulterado
    Given o serviço de cálculo reporta o hash de regras "deadbeef11111111aaaaaaaabbbbbbbb"
    And o hash esperado das regras é "d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9"
    When o sistema verifica a integridade das regras fiscais
    Then a verificação deve falhar com "RuleHashMismatchError"
    And o sistema deve bloquear cálculos com regras adulteradas

  @resistir
  Scenario: Rejeitar consulta para estado inválido
    Given o sistema recebe uma solicitação de cálculo para o estado "XX"
    When o sistema valida o código do estado
    Then a validação deve falhar com "EstadoInvalidoError"
    And um log deve registrar "estado_invalido: XX"

  # =========================================================================
  # TÁTICA 2: DETECTAR – Alertar em mudança de regras/versão
  # =========================================================================

  @detectar
  Scenario: Detectar mudança no hash das regras fiscais
    Given o hash das regras anterior era "d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9"
    And o hash das regras atual retornado pelo serviço é "c8f2e1a3d7b604e9f5a1c3d2e8b0f7a6"
    When o sistema executa a aferição periódica das regras fiscais
    Then o sistema deve detectar a mudança nas regras
    And um alerta deve ser emitido com severidade "HIGH"
    And o novo hash deve ser registrado no histórico de mudanças de regras

  @detectar
  Scenario: Não emitir alerta quando hash das regras não mudou
    Given o hash das regras anterior era "d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9"
    And o hash das regras atual retornado pelo serviço é "d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9"
    When o sistema executa a aferição periódica das regras fiscais
    Then nenhum alerta deve ser emitido
    And o status de integridade das regras deve ser "OK"

  @detectar
  Scenario: Detectar e registrar atualização de versão das regras fiscais
    Given o serviço de cálculo estava na versão de regras "1.3.0"
    And o serviço de cálculo agora reporta a versão de regras "1.4.0"
    When o sistema verifica a versão das regras fiscais
    Then o sistema deve detectar a atualização de versão das regras
    And um evento de auditoria "versao_regras_atualizada: 1.3.0 -> 1.4.0" deve ser registrado
    And a nova versão deve ser aceita por estar na lista de compatíveis

  # =========================================================================
  # TÁTICA 3: RECUPERAR – Retry e fallback
  # =========================================================================

  @recuperar
  Scenario: Recuperar via retry quando o serviço de cálculo falha temporariamente
    Given o serviço de cálculo de impostos está temporariamente indisponível
    When o sistema tenta consultar a alíquota de ICMS
    Then o sistema deve tentar novamente até 3 vezes com intervalo de 1 segundo
    And após recuperação do serviço a consulta deve retornar com sucesso
    And o número de tentativas deve ser registrado no log de operação

  @recuperar
  Scenario: Ativar circuit breaker após falhas consecutivas no serviço de cálculo
    Given o serviço de cálculo de impostos falhou 5 vezes consecutivas
    When o sistema tenta consultar alíquota novamente
    Then o circuit breaker deve estar no estado "OPEN"
    And a requisição deve ser rejeitada imediatamente sem tentar o serviço
    And um alerta de "circuit_breaker_aberto: calculo_imposto_service" deve ser emitido

  @recuperar
  Scenario: Fazer fallback para versão anterior das regras quando nova versão falha
    Given o sistema tentou migrar para regras fiscais versão "1.5.0"
    And o serviço com regras versão "1.5.0" retornou erro "ServiceUnavailableError" em todas as tentativas
    When o mecanismo de fallback de regras é ativado
    Then o sistema deve reverter para as regras na versão "1.4.0"
    And o evento "fallback_ativado: 1.5.0 -> 1.4.0" deve ser registrado
    And o sistema deve continuar calculando impostos com a versão anterior

  # =========================================================================
  # SCENARIO OUTLINE: Aferição de alíquotas ICMS por estado
  # =========================================================================

  @resistir @detectar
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

  @detectar
  Scenario Outline: Aferir cálculo de ICMS interno para múltiplos estados
    Given o serviço de cálculo está operando na versão "1.4.0"
    And o estado de destino é "<estado>"
    When o sistema consulta a alíquota de ICMS interno
    Then a alíquota retornada deve ser <aliquota_icms>%
    And o cálculo para o estado "<estado>" deve ser registrado com sucesso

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

  @detectar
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
      | MG     | sul_sudeste  | 12.0     |
      | BA     | outros       | 7.0      |
      | PE     | outros       | 7.0      |
      | CE     | outros       | 7.0      |
      | PR     | sul_sudeste  | 12.0     |
      | GO     | outros       | 7.0      |
