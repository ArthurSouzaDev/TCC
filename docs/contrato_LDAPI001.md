# Contrato da regra LDAPI001 (CWE 90)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/ldapi.py`; testes em `tests/test_ldapi.py`. Regra de **fluxo** sobre o motor existente, com a propagação e as limitações da SQLI001 e o critério de limitação por construção da CMDI001 (só é limitação a construção não analisada que esconde um destino). Base: Javadoc de `javax.naming.directory.DirContext#search`, CWE-90 e OWASP LDAP Injection Prevention. Nada foi derivado do OWASP Benchmark.

## Regra

Sinalizar **possível** injeção LDAP quando, dentro de um método, um valor de fonte externa alcança o **nome base** ou o **filtro** de uma busca LDAP.

## Fontes

As mesmas da SQLI001.

## Destinos

`X.search(nome, filtro, ...)` com **ao menos dois argumentos**: são verificados o **1º** (nome/DN base: injeção em DN) e o **2º** (filtro). Cobre `search(String, String, SearchControls)` e `search(String, String, Object[], SearchControls)`. Na forma com `Object[]` (filtro parametrizado `{0}`), o valor externo no 3º argumento **não** é verificado: é o caminho correto da API. Sem análise de tipos: qualquer `search` com 2+ argumentos é tratado como destino.

## Resultado em cada destino

| Estado dos argumentos verificados | Resultado |
|---|---|
| algum externo | **achado** LDAPI001 |
| nenhum externo, algum desconhecido | **limitação** |
| todos conhecidos | nada |

## Não sinaliza

Filtro e DN constantes; valor externo só no vetor de argumentos do filtro parametrizado.

## Limitações

- As da SQLI001 (linear, um método; chamada a método desconhecido, campo ou parâmetro = desconhecido).
- Escape LDAP (`Rdn.escapeValue`, `Encoder.encodeForLDAP`) não é modelado: o valor passa a desconhecido (limitação), não "seguro".
- `search` de outras bibliotecas (Spring LDAP `LdapTemplate`, UnboundID) com assinatura parecida pode ser sinalizado ou ignorado conforme os argumentos; não há suporte específico.
