# Contribuindo

Obrigado pelo interesse! O Matokit é gratuito, sob MIT com Commons Clause (sem revenda).
Ao enviar uma contribuição, você concorda em licenciá-la nos mesmos termos.

## Como contribuir
1. Abra uma issue descrevendo a skill/receita/asset que quer melhorar.
2. Fork + branch (`feat/nome-curto`), mudanças pequenas e focadas.
3. Skills vivem em `skills/<nome>/SKILL.md` (frontmatter `name` = pasta,
   `description` com gatilhos de uso) + `references/` opcional.
4. Scripts em `scripts/` devem rodar com Python 3 stdlib + ffmpeg/ffprobe
   quando possível, ter `--help` e falhar com mensagem clara.
5. Assets novos precisam ser gerados por código ou CC0 comprovável —
   inclua a fonte/licença no PR e atualize `NOTICE.md` se for de terceiro.
   Nada de material de packs pagos ou samples sem licença.
6. Rode os testes descritos em `TESTES.md` e cole o resultado no PR.

## Estilo
- Documentação em pt-BR, direta e prática (prompts prontos para copiar).
- Toda skill: workflow, storyboard/aprovação por frames antes de render
  longo, specs de saída e QC com números.
- Sem promessas de viralização/resultado; números só com prova.
