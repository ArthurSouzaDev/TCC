# Decisão: Docker no TCC 1

20/10/2026 · Arthur Souza

O Docker não será adotado no TCC 1. A reprodutibilidade fica garantida por ambiente virtual (`.venv`) e dependências com versões fixadas. O código, porém, será escrito de forma a permitir um Dockerfile depois com pouco esforço.

## Por que não usar agora

- **O projeto é simples de reproduzir sem Docker.** É só Python, sem banco de dados, sem servidor externo e sem outros serviços. Um `.venv` com `requirements.txt` de versões fixadas já cobre a reprodutibilidade, que é a principal promessa do Docker.
- **O prazo está apertado.** No Windows, Docker exige Docker Desktop com WSL2, e aprender Dockerfile, volumes e portas do Streamlit leva algumas horas. Esse tempo faria falta no M2 e no M3, que formam o núcleo avaliável.
- **Ele não melhora a avaliação.** Precisão, recall e a qualidade das explicações da IA não mudam por estar em um container.

## Quando passa a fazer sentido

- **Se o parser tiver dependência nativa.** O `tree-sitter`, por exemplo, pode exigir compilador em algumas máquinas. Se isso der problema no M7 (instalação limpa), um Dockerfile resolve.
- **Como reforço de reprodutibilidade no TCC.** Uma banca ou outro pesquisador roda `docker run` e obtém o mesmo resultado, com versão de Python e de sistema congeladas. É um bom argumento para a seção de metodologia.
- **Em uma versão futura com interface web e upload de código.** Se o scanner virar um serviço usado por outras pessoas, Docker passa a ser praticamente obrigatório para implantar, isolar e escalar. Isso fica para o TCC 2 ou depois.

## O que fazer desde já

Quatro escolhas de código, de custo quase zero, deixam o Docker como um passo de cerca de uma hora em vez de uma refatoração:

- **Caminhos relativos com `pathlib`.** Nenhum caminho como `C:\Users\Arthur\...` no código.
- **Configuração por variáveis de ambiente.** A chave da API e as pastas de entrada e saída vêm do `.env`.
- **`requirements.txt` sempre com versões fixadas.**
- **Scanner executável por linha de comando, independente da interface:** `python -m src.scanner pasta/`.

## Registro e próximos passos

Texto sugerido para `docs/decisoes.md`, para deixar claro ao orientador que foi uma escolha consciente:

> Docker não adotado no TCC 1; reprodutibilidade garantida por venv e dependências fixadas. Dockerfile opcional no M7 se houver folga ou problema de instalação do parser; obrigatório em uma eventual versão web.

- [ ] Registrar a decisão em `docs/decisoes.md`
- [ ] Acrescentar "Dockerfile opcional" ao M7 do Plano de Marcos
- [ ] Citar Docker na seção "Visão futura" do README