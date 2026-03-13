"""
Módulo de abstração do serviço de cálculo de impostos (regras fiscais por estado).

Contém:
  - CalculoImpostoClient: interface do cliente do serviço de cálculo de impostos
  - CircuitBreaker: mecanismo de proteção contra falhas consecutivas
"""

from src.int3.massa_dados import (
    RESPOSTA_SERVICO_OK,
    CIRCUIT_BREAKER_LIMITE_FALHAS,
    CIRCUIT_BREAKER_TIMEOUT_SEGUNDOS,
)


class CalculoImpostoClient:
    """
    Abstração do cliente do serviço de cálculo de impostos.
    Em produção seria uma chamada HTTP/gRPC ao microserviço de regras fiscais;
    aqui é a interface que os mocks substituem nos testes.
    """

    def __init__(self, versao_regras: str, hash_regras: str):
        self.versao_regras = versao_regras
        self.hash_regras = hash_regras
        self._status = "DISCONNECTED"

    def conectar(self) -> dict:
        return {
            "status": "CONNECTED",
            "versao_regras": self.versao_regras,
            "hash_regras": self.hash_regras,
        }

    def consultar_aliquota(self, estado: str, tipo_imposto: str) -> dict:
        """Consulta a alíquota de um imposto para determinado estado."""
        return {
            **RESPOSTA_SERVICO_OK,
            "estado": estado,
            "tipo_imposto": tipo_imposto,
        }

    def validar_regra_fiscal(self, estado: str, tipo_imposto: str, aliquota_esperada: float) -> dict:
        """Valida se a regra fiscal de um estado está de acordo com o esperado."""
        return {
            "valida": True,
            "estado": estado,
            "tipo_imposto": tipo_imposto,
            "aliquota": aliquota_esperada,
        }

    def obter_versao_regras(self) -> str:
        return self.versao_regras

    def obter_hash_regras(self) -> str:
        return self.hash_regras

    def health_check(self) -> bool:
        return True


class CircuitBreaker:
    """
    Implementação simples de Circuit Breaker para o serviço de cálculo de impostos.
    Estados: CLOSED (operando), OPEN (bloqueado), HALF_OPEN (testando recuperação).
    """

    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

    def __init__(self, limite_falhas: int = CIRCUIT_BREAKER_LIMITE_FALHAS,
                 timeout: int = CIRCUIT_BREAKER_TIMEOUT_SEGUNDOS):
        self.limite_falhas = limite_falhas
        self.timeout = timeout
        self.falhas_consecutivas = 0
        self.estado = self.CLOSED
        self.alertas: list = []

    def registrar_falha(self):
        self.falhas_consecutivas += 1
        if self.falhas_consecutivas >= self.limite_falhas:
            self.estado = self.OPEN
            self.alertas.append({
                "tipo": "circuit_breaker_aberto",
                "servico": "calculo_imposto_service",
                "falhas": self.falhas_consecutivas,
            })

    def registrar_sucesso(self):
        self.falhas_consecutivas = 0
        self.estado = self.CLOSED

    def esta_aberto(self) -> bool:
        return self.estado == self.OPEN

    def resetar(self):
        self.falhas_consecutivas = 0
        self.estado = self.CLOSED
        self.alertas.clear()
