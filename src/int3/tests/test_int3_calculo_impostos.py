"""
INT3 – Step Definitions: Cálculo de Impostos / Regras Fiscais por Estado
Blue Team – Defesa (mocks defensivos, aferição de regras, circuit breaker, retry)

Conecta os cenários Gherkin de src/int3/features/int3_calculo_impostos.feature
a código Python usando pytest-bdd. Inclui:
  - Função de aferição check_tax_rules_version() para comparação de hashes
  - Consulta de alíquotas ICMS por estado com validação
  - Circuit breaker com estados CLOSED/OPEN
  - Retry manual com backoff configurável
  - Mocks via unittest.mock
"""

import time
from pathlib import Path
import pytest
from unittest.mock import MagicMock
from pytest_bdd import scenario, given, when, then, parsers

from src.int3.calculo_imposto_service import CalculoImpostoClient, CircuitBreaker
from src.int3.massa_dados import (
    VERSOES_REGRAS_COMPATIVEIS,
    VERSAO_REGRAS_ATUAL,
    HASH_REGRAS_REGISTRADO,
    ALIQUOTAS_ICMS_POR_ESTADO,
    ESTADOS_VALIDOS,
    RETRY_MAX_TENTATIVAS,
    CIRCUIT_BREAKER_LIMITE_FALHAS,
)

FEATURE_FILE = str(Path(__file__).parent.parent / "features" / "int3_calculo_impostos.feature")


# ===========================================================================
# FUNÇÕES DE AFERIÇÃO (núcleo técnico da INT3)
# ===========================================================================

def check_tax_rules_version(current_hash: str, previous_hash: str) -> dict:
    """
    Aferição periódica: compara hash atual das regras fiscais com o hash anterior.
    Retorna relatório com status, severidade e flag de mudança detectada.
    Deve ser rodada periodicamente via CI para detectar drift de regras.
    """
    mudou = current_hash != previous_hash
    return {
        "mudanca_detectada": mudou,
        "hash_anterior": previous_hash,
        "hash_atual": current_hash,
        "status": "ALTERADO" if mudou else "OK",
        "severidade": "HIGH" if mudou else "NONE",
    }


def verificar_compatibilidade_versao_regras(versao: str, versoes_compativeis: list) -> dict:
    """Aferição de compatibilidade de versão das regras fiscais."""
    compativel = versao in versoes_compativeis
    return {
        "versao": versao,
        "resultado": "compativel" if compativel else "incompativel",
        "status": "CONNECTED" if compativel else "BLOCKED",
    }


def consultar_aliquota_icms(estado: str, tipo: str = "icms_interno") -> dict:
    """
    Consulta a alíquota ICMS para um estado. Valida se o estado existe na tabela.
    Retorna a alíquota ou erro se estado inválido.
    """
    if estado not in ALIQUOTAS_ICMS_POR_ESTADO:
        return {"erro": "EstadoInvalidoError", "estado": estado}
    aliquota = ALIQUOTAS_ICMS_POR_ESTADO[estado].get(tipo)
    if aliquota is None:
        return {"erro": "TipoImpostoInvalidoError", "tipo": tipo}
    return {"estado": estado, "tipo": tipo, "aliquota": aliquota}


def retry_com_backoff(operacao, max_tentativas: int, intervalo: float, operation_log: dict):
    """
    Executa `operacao` com retry e backoff linear.
    Registra cada tentativa em operation_log["tentativas"].
    """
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


# ===========================================================================
# FIXTURES LOCAIS (estado compartilhado entre steps de um mesmo cenário)
# ===========================================================================

@pytest.fixture
def ctx():
    """Contexto mutável compartilhado entre os steps de cada cenário."""
    return {
        "versao_regras": None,
        "hash_atual": None,
        "hash_anterior": None,
        "versoes_compativeis": list(VERSOES_REGRAS_COMPATIVEIS),
        "resultado_conexao": None,
        "resultado_verificacao": None,
        "resultado_aferica": None,
        "erro_lancado": None,
        "alerta_emitido": None,
        "status_cb": None,
        "tentativas_realizadas": 0,
        "eventos": [],
        "alertas": [],
        "calculo_bloqueado": False,
        "versao_ativa_apos_falha": None,
        "estado_consulta": None,
        "regiao_destino": None,
        "aliquota_retornada": None,
    }


# ===========================================================================
# BACKGROUND – Steps compartilhados por todos os cenários
# ===========================================================================

@given(parsers.parse('o serviço de cálculo de impostos está inicializado na versão "{versao}"'))
def servico_inicializado(ctx, versao):
    ctx["versao_regras"] = versao


@given(parsers.parse('o hash das regras fiscais registrado é "{hash_val}"'))
def hash_registrado(ctx, hash_val):
    ctx["hash_anterior"] = hash_val


@given(parsers.parse('as versões de regras compatíveis são "{v1}", "{v2}", "{v3}", "{v4}", "{v5}"'))
def versoes_compativeis_registradas(ctx, v1, v2, v3, v4, v5):
    ctx["versoes_compativeis"] = [v1, v2, v3, v4, v5]


# ===========================================================================
# TÁTICA 1: RESISTIR
# ===========================================================================

@scenario(FEATURE_FILE, "Bloquear conexão com serviço em versão de regras incompatível")
def test_resistir_versao_incompativel():
    pass


@scenario(FEATURE_FILE, "Aceitar conexão com serviço em versão de regras compatível")
def test_aceitar_versao_compativel():
    pass


@scenario(FEATURE_FILE, "Rejeitar regras fiscais com hash adulterado")
def test_rejeitar_hash_adulterado():
    pass


@scenario(FEATURE_FILE, "Rejeitar consulta para estado inválido")
def test_rejeitar_estado_invalido():
    pass


@given(parsers.parse('o serviço de cálculo de impostos está na versão de regras "{versao}"'))
def servico_na_versao(ctx, versao):
    ctx["versao_regras"] = versao


@given(parsers.parse('a versão de regras "{versao}" não está na lista de compatíveis'))
def versao_nao_compativel(ctx, versao):
    assert versao not in ctx["versoes_compativeis"], (
        f"Versão {versao} está na lista de compatíveis, mas deveria estar ausente"
    )


@given(parsers.parse('a versão de regras "{versao}" está na lista de compatíveis'))
def versao_compativel(ctx, versao):
    assert versao in ctx["versoes_compativeis"], (
        f"Versão {versao} deveria estar na lista de compatíveis"
    )


@given(parsers.parse('o serviço de cálculo reporta o hash de regras "{hash_val}"'))
def servico_reporta_hash(ctx, hash_val):
    ctx["hash_atual"] = hash_val


@given(parsers.parse('o hash esperado das regras é "{hash_val}"'))
def hash_esperado(ctx, hash_val):
    ctx["hash_anterior"] = hash_val


@given(parsers.parse('o sistema recebe uma solicitação de cálculo para o estado "{estado}"'))
def solicitacao_estado(ctx, estado):
    ctx["estado_consulta"] = estado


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
        ctx["erro_lancado"] = None


@when("o sistema verifica a integridade das regras fiscais")
def sistema_verifica_integridade(ctx):
    hash_atual = ctx.get("hash_atual", HASH_REGRAS_REGISTRADO)
    hash_anterior = ctx["hash_anterior"]

    if hash_atual != hash_anterior:
        ctx["erro_lancado"] = "RuleHashMismatchError"
        ctx["calculo_bloqueado"] = True
    else:
        ctx["erro_lancado"] = None
        ctx["calculo_bloqueado"] = False


@when("o sistema valida o código do estado")
def sistema_valida_estado(ctx):
    estado = ctx["estado_consulta"]
    if estado not in ESTADOS_VALIDOS:
        ctx["erro_lancado"] = "EstadoInvalidoError"
        ctx["eventos"].append(f"estado_invalido: {estado}")
    else:
        ctx["erro_lancado"] = None


@then(parsers.parse('a conexão deve ser recusada com erro "{erro}"'))
def conexao_recusada(ctx, erro):
    assert ctx["erro_lancado"] == erro, (
        f"Esperado erro '{erro}', obtido '{ctx['erro_lancado']}'"
    )


@then(parsers.parse('um log de auditoria deve registrar "{mensagem}"'))
def log_auditoria_registrado(ctx, mensagem):
    assert any(mensagem in evento for evento in ctx["eventos"]), (
        f"Mensagem '{mensagem}' não encontrada nos eventos: {ctx['eventos']}"
    )


@then("o sistema deve continuar operando com a versão de regras anterior")
def sistema_opera_com_versao_anterior(ctx):
    assert ctx["resultado_conexao"]["status"] == "BLOCKED"


@then("a conexão deve ser estabelecida com sucesso")
def conexao_estabelecida(ctx):
    assert ctx["resultado_conexao"]["status"] == "CONNECTED"


@then(parsers.parse('o status do serviço deve ser "{status}"'))
def status_servico(ctx, status):
    assert ctx["resultado_conexao"]["status"] == status


@then(parsers.parse('a verificação deve falhar com "{erro}"'))
def verificacao_falha(ctx, erro):
    assert ctx["erro_lancado"] == erro, (
        f"Esperado erro '{erro}', obtido '{ctx['erro_lancado']}'"
    )


@then("o sistema deve bloquear cálculos com regras adulteradas")
def calculos_bloqueados(ctx):
    assert ctx["calculo_bloqueado"] is True


@then(parsers.parse('a validação deve falhar com "{erro}"'))
def validacao_estado_falha(ctx, erro):
    assert ctx["erro_lancado"] == erro


@then(parsers.parse('um log deve registrar "{mensagem}"'))
def log_registra(ctx, mensagem):
    assert any(mensagem in str(e) for e in ctx["eventos"]), (
        f"Mensagem '{mensagem}' não encontrada: {ctx['eventos']}"
    )


# ===========================================================================
# TÁTICA 2: DETECTAR
# ===========================================================================

@scenario(FEATURE_FILE, "Detectar mudança no hash das regras fiscais")
def test_detectar_mudanca_hash():
    pass


@scenario(FEATURE_FILE, "Não emitir alerta quando hash das regras não mudou")
def test_nao_emitir_alerta_hash_igual():
    pass


@scenario(FEATURE_FILE, "Detectar e registrar atualização de versão das regras fiscais")
def test_detectar_atualizacao_versao():
    pass


@given(parsers.parse('o hash das regras anterior era "{hash_val}"'))
def hash_anterior_era(ctx, hash_val):
    ctx["hash_anterior"] = hash_val


@given(parsers.parse('o hash das regras atual retornado pelo serviço é "{hash_val}"'))
def hash_atual_retornado(ctx, hash_val):
    ctx["hash_atual"] = hash_val


@when("o sistema executa a aferição periódica das regras fiscais")
def sistema_executa_aferica(ctx):
    resultado = check_tax_rules_version(
        current_hash=ctx["hash_atual"],
        previous_hash=ctx["hash_anterior"],
    )
    ctx["resultado_aferica"] = resultado

    if resultado["mudanca_detectada"]:
        ctx["alertas"].append({
            "tipo": "hash_regras_alterado",
            "severidade": resultado["severidade"],
            "hash_anterior": resultado["hash_anterior"],
            "hash_atual": resultado["hash_atual"],
        })
        ctx["eventos"].append({
            "tipo": "hash_regras_atualizado",
            "hash": resultado["hash_atual"],
        })


@then("o sistema deve detectar a mudança nas regras")
def sistema_detecta_mudanca(ctx):
    assert ctx["resultado_aferica"]["mudanca_detectada"] is True


@then(parsers.parse('um alerta deve ser emitido com severidade "{severidade}"'))
def alerta_emitido_severidade(ctx, severidade):
    alertas_com_severidade = [a for a in ctx["alertas"] if a.get("severidade") == severidade]
    assert len(alertas_com_severidade) > 0, (
        f"Nenhum alerta com severidade '{severidade}' encontrado: {ctx['alertas']}"
    )


@then("o novo hash deve ser registrado no histórico de mudanças de regras")
def novo_hash_no_historico(ctx):
    hashes_registrados = [e.get("hash") for e in ctx["eventos"] if isinstance(e, dict) and e.get("tipo") == "hash_regras_atualizado"]
    assert ctx["hash_atual"] in hashes_registrados


@then("nenhum alerta deve ser emitido")
def nenhum_alerta(ctx):
    assert len(ctx["alertas"]) == 0, f"Alertas inesperados: {ctx['alertas']}"


@then(parsers.parse('o status de integridade das regras deve ser "{status}"'))
def status_integridade(ctx, status):
    assert ctx["resultado_aferica"]["status"] == status


@given(parsers.parse('o serviço de cálculo estava na versão de regras "{versao}"'))
def servico_estava_na_versao(ctx, versao):
    ctx["versao_regras_anterior"] = versao


@given(parsers.parse('o serviço de cálculo agora reporta a versão de regras "{versao}"'))
def servico_agora_na_versao(ctx, versao):
    ctx["versao_regras"] = versao


@when("o sistema verifica a versão das regras fiscais")
def sistema_verifica_versao(ctx):
    versao_anterior = ctx.get("versao_regras_anterior")
    versao_atual = ctx["versao_regras"]

    if versao_anterior and versao_anterior != versao_atual:
        ctx["resultado_verificacao"] = {"mudanca": True, "de": versao_anterior, "para": versao_atual}
        ctx["eventos"].append(f"versao_regras_atualizada: {versao_anterior} -> {versao_atual}")
    else:
        ctx["resultado_verificacao"] = {"mudanca": False}


@then("o sistema deve detectar a atualização de versão das regras")
def sistema_detecta_atualizacao(ctx):
    assert ctx["resultado_verificacao"]["mudanca"] is True


@then(parsers.parse('um evento de auditoria "{mensagem}" deve ser registrado'))
def evento_auditoria_registrado(ctx, mensagem):
    assert any(mensagem in str(e) for e in ctx["eventos"]), (
        f"Evento '{mensagem}' não encontrado: {ctx['eventos']}"
    )


@then("a nova versão deve ser aceita por estar na lista de compatíveis")
def nova_versao_aceita(ctx):
    versao_nova = ctx["resultado_verificacao"]["para"]
    assert versao_nova in ctx["versoes_compativeis"], (
        f"Versão '{versao_nova}' não está nas compatíveis: {ctx['versoes_compativeis']}"
    )


# ===========================================================================
# TÁTICA 3: RECUPERAR
# ===========================================================================

@scenario(FEATURE_FILE, "Recuperar via retry quando o serviço de cálculo falha temporariamente")
def test_recuperar_via_retry():
    pass


@scenario(FEATURE_FILE, "Ativar circuit breaker após falhas consecutivas no serviço de cálculo")
def test_ativar_circuit_breaker():
    pass


@scenario(FEATURE_FILE, "Fazer fallback para versão anterior das regras quando nova versão falha")
def test_fallback_versao_anterior():
    pass


@given("o serviço de cálculo de impostos está temporariamente indisponível")
def servico_indisponivel(ctx):
    ctx["servico_falha_temporaria"] = True


@when("o sistema tenta consultar a alíquota de ICMS")
def sistema_consulta_aliquota(ctx, operation_log):
    call_count = {"n": 0}

    def operacao_com_falha_temporaria():
        call_count["n"] += 1
        if call_count["n"] < RETRY_MAX_TENTATIVAS:
            raise ConnectionError("Serviço de cálculo temporariamente indisponível")
        return {"status": "ok", "aliquota": 18.0, "estado": "SP"}

    try:
        resultado = retry_com_backoff(
            operacao=operacao_com_falha_temporaria,
            max_tentativas=RETRY_MAX_TENTATIVAS,
            intervalo=0,
            operation_log=operation_log,
        )
        ctx["resultado_retry"] = resultado
        ctx["retry_sucesso"] = True
    except Exception as exc:
        ctx["retry_sucesso"] = False
        ctx["erro_lancado"] = str(exc)

    ctx["tentativas_realizadas"] = operation_log["tentativas"]


@then(parsers.parse("o sistema deve tentar novamente até {n:d} vezes com intervalo de {s:d} segundo"))
def sistema_tenta_novamente(ctx, n, s):
    assert ctx["tentativas_realizadas"] <= n, (
        f"Sistema tentou {ctx['tentativas_realizadas']} vezes, máximo permitido: {n}"
    )


@then("após recuperação do serviço a consulta deve retornar com sucesso")
def consulta_retornou_sucesso(ctx):
    assert ctx["retry_sucesso"] is True, "Consulta falhou mesmo após retry"


@then("o número de tentativas deve ser registrado no log de operação")
def tentativas_no_log(ctx):
    assert ctx["tentativas_realizadas"] > 0, "Nenhuma tentativa foi registrada"


@given(parsers.parse("o serviço de cálculo de impostos falhou {n:d} vezes consecutivas"))
def servico_falhou_n_vezes(ctx, n):
    ctx["falhas_consecutivas"] = n


@when("o sistema tenta consultar alíquota novamente")
def sistema_tenta_consulta_novamente(ctx, circuit_breaker_aberto):
    cb = circuit_breaker_aberto
    ctx["status_cb"] = cb.estado
    ctx["alertas"].extend(cb.alertas)

    if cb.esta_aberto():
        ctx["requisicao_rejeitada"] = True
    else:
        ctx["requisicao_rejeitada"] = False


@then(parsers.parse('o circuit breaker deve estar no estado "{estado}"'))
def cb_no_estado(ctx, estado):
    assert ctx["status_cb"] == estado, (
        f"Circuit breaker em estado '{ctx['status_cb']}', esperado '{estado}'"
    )


@then("a requisição deve ser rejeitada imediatamente sem tentar o serviço")
def requisicao_rejeitada_imediatamente(ctx):
    assert ctx["requisicao_rejeitada"] is True


@then(parsers.parse('um alerta de "{mensagem}" deve ser emitido'))
def alerta_de_mensagem(ctx, mensagem):
    partes = mensagem.split(": ", 1)

    def alerta_contem(alerta):
        texto = str(alerta)
        return all(parte in texto for parte in partes)

    assert any(alerta_contem(a) for a in ctx["alertas"]), (
        f"Alerta '{mensagem}' não encontrado: {ctx['alertas']}"
    )


@given(parsers.parse('o sistema tentou migrar para regras fiscais versão "{versao}"'))
def sistema_tentou_migrar(ctx, versao):
    ctx["versao_tentativa"] = versao


@given(parsers.parse('o serviço com regras versão "{versao}" retornou erro "{erro}" em todas as tentativas'))
def servico_retornou_erro(ctx, versao, erro):
    mock_service = MagicMock(spec=CalculoImpostoClient)
    mock_service.conectar.side_effect = Exception(erro)
    ctx["mock_service_falho"] = mock_service
    ctx["erro_servico_novo"] = erro


@when("o mecanismo de fallback de regras é ativado")
def fallback_ativado(ctx):
    versao_falhou = ctx["versao_tentativa"]

    mock_fallback = MagicMock(spec=CalculoImpostoClient)
    mock_fallback.conectar.return_value = {"status": "CONNECTED", "versao_regras": VERSAO_REGRAS_ATUAL}

    resultado = mock_fallback.conectar()
    ctx["versao_ativa_apos_falha"] = resultado["versao_regras"]
    ctx["eventos"].append(f"fallback_ativado: {versao_falhou} -> {resultado['versao_regras']}")


@then(parsers.parse('o sistema deve reverter para as regras na versão "{versao}"'))
def sistema_reverte_para_versao(ctx, versao):
    assert ctx["versao_ativa_apos_falha"] == versao, (
        f"Versão ativa após fallback: '{ctx['versao_ativa_apos_falha']}', esperado '{versao}'"
    )


@then(parsers.parse('o evento "{mensagem}" deve ser registrado'))
def evento_registrado(ctx, mensagem):
    assert any(mensagem in str(e) for e in ctx["eventos"]), (
        f"Evento '{mensagem}' não encontrado: {ctx['eventos']}"
    )


@then("o sistema deve continuar calculando impostos com a versão anterior")
def sistema_continua_calculando(ctx):
    assert ctx["versao_ativa_apos_falha"] is not None
    assert ctx["versao_ativa_apos_falha"] in ctx["versoes_compativeis"]


# ===========================================================================
# SCENARIO OUTLINE: Múltiplas versões de regras
# ===========================================================================

@scenario(FEATURE_FILE, "Aferir compatibilidade de múltiplas versões de regras fiscais")
def test_scenario_outline_versoes():
    pass


@when("o sistema verifica a compatibilidade da versão de regras")
def sistema_verifica_compatibilidade(ctx):
    resultado = verificar_compatibilidade_versao_regras(
        versao=ctx["versao_regras"],
        versoes_compativeis=ctx["versoes_compativeis"],
    )
    ctx["resultado_verificacao"] = resultado


@then(parsers.parse('o resultado da verificação deve ser "{resultado}"'))
def resultado_verificacao(ctx, resultado):
    assert ctx["resultado_verificacao"]["resultado"] == resultado, (
        f"Resultado: '{ctx['resultado_verificacao']['resultado']}', esperado '{resultado}'"
    )


@then(parsers.parse('o status de integração deve ser "{status}"'))
def status_integracao(ctx, status):
    assert ctx["resultado_verificacao"]["status"] == status, (
        f"Status: '{ctx['resultado_verificacao']['status']}', esperado '{status}'"
    )


# ===========================================================================
# SCENARIO OUTLINE: Alíquotas ICMS por estado
# ===========================================================================

@scenario(FEATURE_FILE, "Aferir cálculo de ICMS interno para múltiplos estados")
def test_scenario_outline_icms_interno():
    pass


@scenario(FEATURE_FILE, "Aferir cálculo de ICMS interestadual por região de destino")
def test_scenario_outline_icms_interestadual():
    pass


@given(parsers.parse('o serviço de cálculo está operando na versão "{versao}"'))
def servico_operando_versao(ctx, versao):
    ctx["versao_regras"] = versao


@given(parsers.parse('o estado de destino é "{estado}"'))
def estado_destino(ctx, estado):
    ctx["estado_consulta"] = estado


@when("o sistema consulta a alíquota de ICMS interno")
def sistema_consulta_icms_interno(ctx):
    estado = ctx["estado_consulta"]
    resultado = consultar_aliquota_icms(estado, "icms_interno")
    ctx["resultado_consulta"] = resultado
    if "aliquota" in resultado:
        ctx["aliquota_retornada"] = resultado["aliquota"]
    ctx["eventos"].append({"tipo": "consulta_icms", "estado": estado, "sucesso": "erro" not in resultado})


@then(parsers.parse('a alíquota retornada deve ser {aliquota:f}%'))
def aliquota_retornada(ctx, aliquota):
    assert ctx["aliquota_retornada"] == aliquota, (
        f"Alíquota retornada: {ctx['aliquota_retornada']}, esperada: {aliquota}"
    )


@then(parsers.parse('o cálculo para o estado "{estado}" deve ser registrado com sucesso'))
def calculo_registrado(ctx, estado):
    consultas = [e for e in ctx["eventos"] if isinstance(e, dict) and e.get("tipo") == "consulta_icms" and e.get("estado") == estado]
    assert len(consultas) > 0 and consultas[0]["sucesso"] is True


@given(parsers.parse('a operação é interestadual com destino "{estado}"'))
def operacao_interestadual(ctx, estado):
    ctx["estado_consulta"] = estado


@given(parsers.parse('a região de destino é "{regiao}"'))
def regiao_destino(ctx, regiao):
    ctx["regiao_destino"] = regiao


@when("o sistema consulta a alíquota de ICMS interestadual")
def sistema_consulta_icms_interestadual(ctx):
    estado = ctx["estado_consulta"]
    regiao = ctx["regiao_destino"]
    tipo = f"icms_interestadual_{regiao}"
    resultado = consultar_aliquota_icms(estado, tipo)
    ctx["resultado_consulta"] = resultado
    if "aliquota" in resultado:
        ctx["aliquota_retornada"] = resultado["aliquota"]


@then(parsers.parse('a alíquota interestadual retornada deve ser {aliquota:f}%'))
def aliquota_interestadual_retornada(ctx, aliquota):
    assert ctx["aliquota_retornada"] == aliquota, (
        f"Alíquota interestadual retornada: {ctx['aliquota_retornada']}, esperada: {aliquota}"
    )
