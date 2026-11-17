# Prompt para evolução do TCC — Scanner de Vulnerabilidades Java

> Documento de instruções para o agente de IA (Claude Fable 5.2) que vai trabalhar nas melhorias do projeto.
> Preencha os campos entre `[colchetes]` antes de usar.

---

## Contexto

Sou aluno de graduação e estou desenvolvendo meu TCC: um **scanner estático de vulnerabilidades para código Java**.

Como funciona hoje:
- Recebe um arquivo `.java` como entrada.
- Analisa o código em busca de vulnerabilidades do **OWASP Top 10** e de **SQL Injection**.
- Devolve o resultado em **JSON**.
- Usa a **API do Gemini** para explicar cada problema encontrado e sugerir a correção no código. Essa escolha foi uma orientação do meu professor e deve ser mantida como provedor padrão.

Stack: [versão do Java, build tool (Maven/Gradle), framework se houver, como a análise é feita (regex, AST com JavaParser, etc.)]
Versão do OWASP Top 10 usada hoje: [2021 / 2025 / não sei]
Prazo de entrega: [data]

---

## Objetivo

Quero evoluir o projeto para que ele tenha **mais valor acadêmico e prático**, sempre com foco **defensivo**: detectar, explicar e corrigir vulnerabilidades. Não quero que o projeto gere exploits ou payloads de ataque.

---

## Regra principal: evoluir o projeto existente, NÃO recomeçar do zero

O projeto já funciona e já foi apresentado ao meu orientador. Toda melhoria deve ser feita **sobre o código atual**.

- **Antes de qualquer proposta**, leia o repositório inteiro: estrutura de pastas, classes principais, como a análise é feita, como o Gemini é chamado e o formato do JSON de saída. Entenda o que já existe antes de sugerir algo.
- **Reaproveite** as classes, os nomes, os padrões e a lógica de detecção atuais. Estenda e refatore aos poucos; não substitua.
- **Não crie um projeto novo**, não troque a linguagem, o build tool nem as bibliotecas principais, e não reescreva módulos inteiros sem a minha aprovação explícita.
- Se achar que alguma parte precisa ser reescrita, **pare e me explique o motivo**: o problema do código atual, o que você propõe e o impacto. Só siga depois que eu aprovar.
- **Mantenha a compatibilidade**: o scanner deve continuar aceitando as mesmas entradas e o JSON atual deve continuar válido. Campos novos são adicionados sem remover nem renomear os existentes.
- Depois de cada mudança, as funcionalidades que já existiam devem continuar funcionando. Se ainda não houver testes, crie primeiro testes que **registrem o comportamento atual** e só depois altere o código.
- No diagnóstico inicial, liste explicitamente **o que vai ser mantido**, **o que vai ser estendido** e **o que (se algo) precisaria ser alterado**, com o motivo de cada item.

---

## Regra de documentação: sempre registrar docs e issues

O projeto já mantém documentação e issues bem detalhadas. **Toda mudança deve seguir esse mesmo padrão.**

- **Antes de começar**, leia a documentação e as issues existentes para entender o formato usado: estrutura das páginas, nível de detalhe, seções, nomes, labels, idioma e tom. **Siga exatamente esse padrão**; não invente um formato novo.
- **Cada melhoria ou fase deve ter uma issue registrada** antes da implementação, contendo:
  - contexto e problema;
  - solução proposta;
  - critérios de aceite;
  - arquivos/módulos afetados;
  - riscos e limitações.
- **Ao concluir**, atualize a issue com o que foi feito, decisões tomadas, alternativas descartadas e como testar. Referencie a issue nos commits.
- **Atualize a documentação** (`docs/`, `README.md` ou onde ela estiver hoje) sempre que mudar comportamento, arquitetura, configuração, formato do JSON ou modo de uso. Documentação desatualizada conta como tarefa não concluída.
- Registre também **bugs, dúvidas e limitações** encontrados durante o trabalho como issues, mesmo que não sejam resolvidos agora.
- Se não conseguir criar issues diretamente (sem acesso ao GitHub/GitLab), escreva o conteúdo completo de cada issue em Markdown, pronto para eu copiar.

---

## Melhorias desejadas (em ordem de prioridade)

1. **Ciclo corrigir → verificar:** o LLM gera a correção como um diff; o sistema aplica o diff numa cópia, compila com `javac` e roda o scanner de novo para confirmar que a vulnerabilidade sumiu. Registrar o resultado (compilou? eliminou a falha?).
2. **Camada de abstração de provedor de LLM:** criar uma interface `LlmProvider` com `GeminiProvider` como padrão e espaço para outros provedores (Claude, modelo local), configuráveis por arquivo ou variável de ambiente.
3. **Saída estruturada e mais rica:** definir um JSON Schema para os achados, com arquivo, linha, CWE, categoria OWASP, severidade, confiança, explicação e correção sugerida. Usar saída estruturada da API para garantir JSON válido. Adicionar exportação em **SARIF 2.1.0**.
4. **Triagem de falsos positivos:** enviar ao LLM cada achado com o contexto ao redor (origem da variável, sanitização) e pedir uma classificação ("provável real" / "provável falso positivo") com justificativa.
5. **Avaliação com o OWASP Benchmark for Java:** criar um script que rode o scanner no benchmark e calcule verdadeiros positivos, falsos positivos, precisão e recall por categoria.
6. **Análise de múltiplos arquivos:** aceitar um diretório e rastrear o fluxo de dados entre classes (ex.: Controller → Service → DAO).

---

## Como quero que você trabalhe

1. **Primeiro, leia o código, a documentação e as issues** e me devolva um diagnóstico curto: arquitetura atual, pontos fracos e o que precisa mudar para cada melhoria acima. **Não altere nada nesta etapa.**
2. Proponha um **plano em fases**, com estimativa de esforço e quais melhorias cabem no meu prazo. Espere minha aprovação.
3. Para cada fase: **registre a issue → implemente → teste → atualize a documentação → atualize a issue.**
4. Implemente **uma fase por vez**, com commits pequenos, mensagens claras e referência à issue.
5. Para cada fase, escreva **testes** (JUnit) com exemplos de código vulnerável e corrigido.
6. Não exponha chaves de API no código: use variáveis de ambiente.
7. Ao fim de cada fase, me explique o que mudou de um jeito que eu consiga **defender na banca**: decisões tomadas, alternativas descartadas e limitações.

---

## Entregáveis extras para o texto do TCC

- Um parágrafo sobre **privacidade**: riscos de enviar código para APIs externas e como o projeto lida com isso (ex.: opção de desligar o LLM).
- Uma tabela comparando o desempenho do scanner **com e sem** a triagem por LLM.
- Sugestões de figuras: diagrama de arquitetura e fluxo do ciclo corrigir → verificar.

---

Responda em português.
