"""Modelos Pydantic do relatório técnico (contrato de dados do projeto)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Achado(Modelo):
    id: str  # "F-0001"; atribuído pelo scanner
    regra: str
    cwe: int
    metodo: str
    linhas: list[int]
    fonte: str
    destino: str
    percurso: list[str]
    evidencia: str
    motivo: str


class Limitacao(Modelo):
    regra: str | None = None
    metodo: str
    linha: int
    motivo: str


class ResultadoRegra(Modelo):
    """O que uma regra devolve para um método."""

    achados: list[Achado] = []
    limitacoes: list[Limitacao] = []


class RelatorioArquivo(Modelo):
    """Resultado do scanner para um único arquivo."""

    arquivo: str
    hash_arquivo: str  # "sha256:..."
    # concluido | parcial | erro_parsing | nao_suportado
    estado: str
    regras_executadas: list[str]
    achados: list[Achado] = []
    limitacoes: list[Limitacao] = []
    erro: str | None = None


class Cobertura(Modelo):
    total: int
    concluido: int = 0
    parcial: int = 0
    erro_parsing: int = 0
    nao_suportado: int = 0
    erro_interno: int = 0


class RelatorioExecucao(Modelo):
    """Relatório técnico de uma execução (os "logs" que a IA interpreta)."""

    execucao_id: str
    iniciado_em: str
    versao_scanner: str
    versoes_regras: list[str]
    entrada: str
    arquivos: list[RelatorioArquivo]
    cobertura: Cobertura
    limitacoes_gerais: list[str] = [
        "Análise estática própria, limitada a fluxo linear dentro de um método.",
        "Estado 'parcial' ou ausência de achados NÃO significa código seguro.",
    ]


class Explicacao(Modelo):
    id_achado: str
    explicacao: str
    correcao_sugerida: str | None = None


class RespostaIA(Modelo):
    """Formato exigido da resposta da IA."""

    explicacoes: list[Explicacao]


class Interpretacao(Modelo):
    """Resultado da interpretação; o relatório original nunca é alterado."""

    status: str  # "ok" | "parcial" | "falha"
    modelo: str
    explicacoes: list[Explicacao] = []
    rejeitadas: list[str] = []  # motivos (IDs inventados/duplicados)
    erro: str | None = None
    tempo_s: float = 0.0
    tentativas: int = 0
    prompt: str = ""
    saida_bruta: str = ""
