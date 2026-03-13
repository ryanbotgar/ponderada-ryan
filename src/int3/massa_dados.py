"""
Massa de dados para testes da INT3 – Cálculo de Impostos (Regras Fiscais por Estado).

Centraliza alíquotas ICMS por estado, versões de regras fiscais, hashes e eventos
usados nos step definitions e disponíveis para reuso pelo Red Team.
"""

# ---------------------------------------------------------------------------
# Alíquotas ICMS por estado (tabela simplificada para aferição)
# Fonte: legislação estadual vigente (valores simulados para teste)
# ---------------------------------------------------------------------------

ALIQUOTAS_ICMS_POR_ESTADO = {
    "SP": {"icms_interno": 18.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "RJ": {"icms_interno": 20.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "MG": {"icms_interno": 18.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "BA": {"icms_interno": 19.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "PR": {"icms_interno": 19.5, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "RS": {"icms_interno": 17.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "SC": {"icms_interno": 17.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "PE": {"icms_interno": 18.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "CE": {"icms_interno": 20.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
    "GO": {"icms_interno": 17.0, "icms_interestadual_sul_sudeste": 12.0, "icms_interestadual_outros": 7.0},
}

ESTADOS_VALIDOS = list(ALIQUOTAS_ICMS_POR_ESTADO.keys())

ESTADOS_INVALIDOS = ["XX", "ZZ", "AB", "00"]

# ---------------------------------------------------------------------------
# Versões das regras fiscais
# ---------------------------------------------------------------------------

VERSOES_REGRAS_COMPATIVEIS = ["1.0.0", "1.1.0", "1.2.0", "1.3.0", "1.4.0"]

VERSOES_REGRAS_INCOMPATIVEIS = ["0.1.0", "0.9.0", "2.0.0", "2.1.0", "99.0.0"]

VERSAO_REGRAS_ATUAL = "1.4.0"
VERSAO_REGRAS_ANTERIOR = "1.3.0"
VERSAO_REGRAS_NOVA_COM_FALHA = "1.5.0"

# ---------------------------------------------------------------------------
# Hashes das regras fiscais
# ---------------------------------------------------------------------------

HASH_REGRAS_REGISTRADO = "d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9"

HASH_REGRAS_ATUALIZADO = "c8f2e1a3d7b604e9f5a1c3d2e8b0f7a6"

HASH_REGRAS_ADULTERADO = "deadbeef11111111aaaaaaaabbbbbbbb"

HASH_REGRAS_SEM_MUDANCA = HASH_REGRAS_REGISTRADO

HISTORICO_HASHES_REGRAS = [
    {"versao": "1.2.0", "hash": "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6", "timestamp": "2026-01-15T08:00:00Z"},
    {"versao": "1.3.0", "hash": "f6e5d4c3b2a1f0e9d8c7b6a5f4e3d2c1", "timestamp": "2026-02-20T14:30:00Z"},
    {"versao": "1.4.0", "hash": HASH_REGRAS_REGISTRADO, "timestamp": "2026-03-01T09:00:00Z"},
]

# ---------------------------------------------------------------------------
# Eventos de aferição
# ---------------------------------------------------------------------------

EVENTO_VERSAO_REGRAS_INCOMPATIVEL = {
    "tipo": "versao_regras_incompativel",
    "versao_rejeitada": "2.0.0",
    "versao_ativa": VERSAO_REGRAS_ATUAL,
    "severidade": "CRITICAL",
    "timestamp": "2026-03-09T10:00:00Z",
}

EVENTO_HASH_REGRAS_ALTERADO = {
    "tipo": "hash_regras_alterado",
    "hash_anterior": HASH_REGRAS_REGISTRADO,
    "hash_atual": HASH_REGRAS_ATUALIZADO,
    "severidade": "HIGH",
    "timestamp": "2026-03-09T10:05:00Z",
}

EVENTO_VERSAO_REGRAS_ATUALIZADA = {
    "tipo": "versao_regras_atualizada",
    "versao_anterior": VERSAO_REGRAS_ANTERIOR,
    "versao_nova": VERSAO_REGRAS_ATUAL,
    "compativel": True,
    "timestamp": "2026-03-09T10:10:00Z",
}

EVENTO_FALLBACK_REGRAS = {
    "tipo": "fallback_ativado",
    "versao_falhou": VERSAO_REGRAS_NOVA_COM_FALHA,
    "versao_fallback": VERSAO_REGRAS_ATUAL,
    "tentativas": 3,
    "timestamp": "2026-03-09T10:15:00Z",
}

EVENTO_CIRCUIT_BREAKER_ABERTO = {
    "tipo": "circuit_breaker_aberto",
    "servico": "calculo_imposto_service",
    "falhas_consecutivas": 5,
    "estado": "OPEN",
    "timestamp": "2026-03-09T10:20:00Z",
}

EVENTO_ESTADO_INVALIDO = {
    "tipo": "estado_invalido",
    "estado_solicitado": "XX",
    "severidade": "MEDIUM",
    "timestamp": "2026-03-09T10:25:00Z",
}

# ---------------------------------------------------------------------------
# Respostas simuladas do serviço (usadas nos mocks)
# ---------------------------------------------------------------------------

RESPOSTA_SERVICO_OK = {
    "status": "ok",
    "versao_regras": VERSAO_REGRAS_ATUAL,
    "hash_regras": HASH_REGRAS_REGISTRADO,
}

RESPOSTA_SERVICO_HASH_ALTERADO = {
    "status": "ok",
    "versao_regras": VERSAO_REGRAS_ATUAL,
    "hash_regras": HASH_REGRAS_ATUALIZADO,
}

RESPOSTA_SERVICO_VERSAO_NOVA = {
    "status": "ok",
    "versao_regras": VERSAO_REGRAS_NOVA_COM_FALHA,
    "hash_regras": HASH_REGRAS_REGISTRADO,
}

# ---------------------------------------------------------------------------
# Configurações de robustez (retry + circuit breaker)
# ---------------------------------------------------------------------------

RETRY_MAX_TENTATIVAS = 3
RETRY_INTERVALO_SEGUNDOS = 1
CIRCUIT_BREAKER_LIMITE_FALHAS = 5
CIRCUIT_BREAKER_TIMEOUT_SEGUNDOS = 30
