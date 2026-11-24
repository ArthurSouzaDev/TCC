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


class ItemCorrecao(Modelo):
    """Um achado em forma de tarefa: onde está, o código atual, o que fazer e o código sugerido. Derivado dos
    achados, da orientação fixa da regra e da IA; só existe nos relatórios exportados."""

    id_achado: str
    vulnerabilidade: str
    arquivo: str
    linha: int
    codigo_atual: str
    por_que: str
    o_que_fazer: str  # resumo da IA ou, sem IA, a orientação fixa da regra
    codigo_corrigido: str | None = None  # sugestão da IA, NÃO verificada
    substitui_linhas: str | None = None  # "8 a 9"
    explicacao_ia: str | None = None
    orientacao_da_regra: str
    origem_da_sugestao: str  # "IA (<modelo>), não verificada" | "orientação fixa da regra"
    imports_necessarios: list[str] = []  # acrescentar no topo do arquivo junto com o codigo_corrigido


class RelatorioExecucao(Modelo):
    """Relatório técnico de uma execução (os "logs" que a IA interpreta)."""

    execucao_id: str
    iniciado_em: str
    versao_scanner: str
    versoes_regras: list[str]
    entrada: str
    # O que corrigir, um item por achado, logo no topo para leitura humana (19/11/2026). Só nos relatórios
    # exportados pela interface (com IA ou código); None nos demais. Nunca vai para a IA.
    plano_de_correcao: list[ItemCorrecao] | None = None
    arquivos: list[RelatorioArquivo]
    cobertura: Cobertura
    limitacoes_gerais: list[str] = [
        "Análise estática própria, limitada a fluxo linear dentro de um método.",
        "Estado 'parcial' ou ausência de achados NÃO significa código seguro.",
    ]
    # Explicação e correção da IA, quando pedidas (#55). Só preenchido na exportação: os achados acima nunca
    # são alterados pela IA. Ausente/None em relatórios antigos e em execuções sem IA.
    interpretacao_ia: Interpretacao | None = None
    # Código-fonte analisado ({arquivo: texto}), para reabrir o relatório com o trecho e o diff da correção da IA.
    # Só preenchido na exportação e na gravação automática (resultados/execucoes/); nunca vai para a IA.
    codigos_fonte: dict[str, str] | None = None


class Explicacao(Modelo):
    id_achado: str
    explicacao: str
    correcao_sugerida: str | None = None
    # Prompt v2 (#46): trecho reescrito que substitui as linhas linha_inicio..linha_fim do arquivo original.
    # Sugestão NÃO verificada (não compilada nem reanalisada); None quando a IA não propôs código.
    codigo_corrigido: str | None = None
    linha_inicio: int | None = None
    linha_fim: int | None = None
    # Prompt v3 (19/11/2026): classes fora de java.lang que o código novo usa, em nome completo
    # ("java.security.SecureRandom"). A interface acrescenta as que faltam no topo do arquivo, no diff.
    imports: list[str] = []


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
    # "v1": prompt original (SQL Injection, só explicação; usado na revisão da IA, #15).
    # "v2": 11 regras, com trecho do código e código corrigido (#46). Gravações antigas são v1.
    # "v3" (19/11/2026): v2 + exigências de compilação (JDK 17 puro, imports, null-safety) e diretriz por regra.
    versao_prompt: str = "v1"
    # Avisos sobre o código sugerido que não invalidam a resposta (ex.: depende de biblioteca fora do JDK). v3.
    avisos: list[str] = []
    # Modelo reserva (GEMINI_MODEL_RESERVA, 19/11/2026): quando o principal falha e a reserva responde, `modelo` é o
    # da reserva e aqui fica "<modelo principal>: <erro>". None quando o principal respondeu ou não há reserva.
    falha_modelo_principal: str | None = None


RelatorioExecucao.model_rebuild()  # resolve a referência a Interpretacao, definida depois
