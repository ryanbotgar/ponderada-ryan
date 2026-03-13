"""
Fixtures compartilhadas para INT3 – Cálculo de Impostos (Regras Fiscais por Estado).

Disponíveis automaticamente para test_int3_calculo_impostos.py (Blue Team) e
para testes de ataque do Red Team que importem este conftest.
"""

import pytest

from src.int3.calculo_imposto_service import CalculoImpostoClient, CircuitBreaker
from src.int3.massa_dados import (
    VERSAO_REGRAS_ATUAL,
    VERSOES_REGRAS_COMPATIVEIS,
    HASH_REGRAS_REGISTRADO,
    ALIQUOTAS_ICMS_POR_ESTADO,
    RETRY_MAX_TENTATIVAS,
    RETRY_INTERVALO_SEGUNDOS,
    CIRCUIT_BREAKER_LIMITE_FALHAS,
)


@pytest.fixture
def calculo_imposto_client():
    """Cliente do serviço de cálculo de impostos com versão e hash padrão."""
    return CalculoImpostoClient(
        versao_regras=VERSAO_REGRAS_ATUAL,
        hash_regras=HASH_REGRAS_REGISTRADO,
    )


@pytest.fixture
def regras_hash_store():
    """Simula persistência do hash das regras fiscais."""
    return {
        "atual": HASH_REGRAS_REGISTRADO,
        "anterior": None,
        "historico": [],
    }


@pytest.fixture
def version_registry():
    """Registro de versões compatíveis das regras fiscais."""
    return {
        "compativeis": list(VERSOES_REGRAS_COMPATIVEIS),
        "ativa": VERSAO_REGRAS_ATUAL,
    }


@pytest.fixture
def aliquotas_referencia():
    """Tabela de alíquotas ICMS de referência por estado."""
    return dict(ALIQUOTAS_ICMS_POR_ESTADO)


@pytest.fixture
def circuit_breaker():
    """Circuit breaker zerado (estado CLOSED) para uso nos testes."""
    return CircuitBreaker()


@pytest.fixture
def circuit_breaker_aberto():
    """Circuit breaker já no estado OPEN (5 falhas simuladas)."""
    cb = CircuitBreaker()
    for _ in range(CIRCUIT_BREAKER_LIMITE_FALHAS):
        cb.registrar_falha()
    return cb


@pytest.fixture
def retry_config():
    """Configurações de retry usadas nos testes de recuperação."""
    return {
        "max_tentativas": RETRY_MAX_TENTATIVAS,
        "intervalo_segundos": RETRY_INTERVALO_SEGUNDOS,
    }


@pytest.fixture
def audit_event_log():
    """Lista que acumula eventos de auditoria durante um cenário de teste."""
    return []


@pytest.fixture
def operation_log():
    """Log de operações (tentativas, alertas, mudanças)."""
    return {
        "tentativas": 0,
        "alertas": [],
        "mudancas_detectadas": [],
        "eventos": [],
    }
