import subprocess

R = "ArthurSouzaDev/TCC"


def gh(*a):
    p = subprocess.run(["gh", *a], capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        print("ERRO", a[:3], p.stderr.strip()[:200])
    return p.stdout.strip()


gh("issue", "close", "18", "--repo", R, "--comment", "Concluído: rótulos genéricos no `tools/analise_erros.py` e todos os `analise_erros.md` regenerados.")
gh("issue", "close", "23", "--repo", R, "--comment", "Concluído: as 5 avaliações de fluxo (CMDI, PATH, LDAPI, XPATH, TRUST) foram reexecutadas com mesma semente e exclusões; amostras e contagens idênticas (0 avaliados). Causa comum: argumento do destino indeterminado. Ver `docs/decisoes.md` (04/11).")
gh("issue", "comment", "15", "--repo", R, "--body", "Material preparado: `resultados/2026-11-04_revisao_ia/planilha_revisao.csv` (20 casos, colunas de avaliação em branco). **Só 8 de 20 explicações geradas** (9×429 de cota, 2×503, 1×timeout). Falta: (1) cota/billing e rodar `tools/revisao_ia.py` de novo (retoma só as falhas); (2) revisor **humano** preencher a planilha. Não deve ser preenchida por IA.")
gh("issue", "comment", "16", "--repo", R, "--body", "Instalação limpa **revalidada** na `main` por agente independente (116 testes, 11 regras, Streamlit sobe; interface não aberta em navegador). Falta cronometrar a demonstração com a pessoa apresentando.")
print(gh("issue", "create", "--repo", R, "--title", "Chave da API Gemini está na Free Tier (20 req/dia): ativar billing no projeto", "--label", "pendente",
         "--body", "O erro 429 diz `generate_content_free_tier_requests, limit: 20 ... per day ... on Free Tier` (modelo citado: `gemini-3.6-flash`, embora o `.env` use `gemini-3.5-flash`; motivo não apurado). A troca de conta resolveu o 403, mas a chave segue no free tier. Assinatura de consumidor (Google AI Pro) e billing da API costumam ser separados: conferir no console do projeto. Bloqueia 12 das 20 explicações da revisão (#15). O interpretador não repete mais em 429.\n\n_Branch: `ArthurSouzaDev/staghorn`._"))
print(gh("pr", "create", "--repo", R, "--base", "main", "--head", "ArthurSouzaDev/staghorn",
         "--title", "Revisão da IA preparada, relatório de avaliação, guia atualizado e correções",
         "--body", "- `tools/revisao_ia.py` + planilha de revisão humana (8/20 explicações; 12 falharam por cota Free Tier)\n- `tools/relatorio_avaliacao.py` e `docs/relatorio_avaliacao.md`\n- Interpretador não repete em 429 (teste novo); 117 testes\n- Reexecução independente das 5 avaliações de fluxo (idênticas)\n- `analise_erros` com rótulos genéricos; `como_executar.md` atualizado após revalidação da instalação limpa\n\nFecha #18 e #23. Comentários em #15 e #16.\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)"))
