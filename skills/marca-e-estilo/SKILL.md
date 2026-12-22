---
name: marca-e-estilo
description: Cria e mantém o perfil persistente de marca do usuário (cores, fontes, tom de voz, logo, regras visuais e palavras proibidas) num arquivo marca.md reutilizado por todas as outras skills de vídeo. Use na primeira vez que produzir para uma marca, quando o usuário disser "minha marca é...", ou sempre que um vídeo precisar seguir identidade visual consistente.
---

# Marca e Estilo

Consistência é o que faz o público reconhecer um vídeo em 1 segundo, sem ver o nome.
Esta skill guarda a identidade num arquivo só e obriga as outras skills a obedecer.

## Arquivo de perfil: `marca.md`

Na raiz do projeto (ou em `~/.claude/marca.md` se for a marca pessoal do usuário),
mantenha:

```markdown
# Marca: <nome>
- Handle: @...
- Segmento: ...
- Público: idade, cidade/região, interesses
## Visual
- Cor primária: #......  (uso: fundo/destaque)
- Cor secundária: #......
- Cor de texto: #......  Cor de destaque na legenda: #......
- Fonte de título: ...   Fonte de legenda: ...
- Logo: caminho do arquivo, versão clara/escura, área de respiro
- Estilo de imagem: ex. fundo escuro, luz lateral quente, grão leve
- Nunca: ex. gradiente roxo, emoji na capa, fonte manuscrita
## Voz
- Tom: ex. direto, bem-humorado, sem juridiquês
- Como chama o público: ex. "irmão", "galera", pelo nome
- Palavras que usa / palavras proibidas
- CTA padrão: ex. "segue pra acompanhar o drop"
## Fatos confirmados (só o que o dono confirmou)
- Produto, preço, data, cidade — com data da confirmação
```

## Como preencher
1. Se `marca.md` já existe, leia e obedeça. Não repergunte o que está lá.
2. Se não existe, pergunte no máximo 5 coisas: nome/handle, 2 cores (ou peça
   uma foto/logo para extrair), fonte que gosta, tom de voz em 3 palavras e
   uma referência visual ("parecido com quem?").
3. Extraia cores de logo/foto com ffmpeg ou análise da imagem quando houver arquivo.
4. Salve o arquivo e mostre o resumo para o usuário corrigir.

## Como aplicar
- Toda skill visual (filme-epico, reels-motion, produto-3d, legendas-animadas)
  lê `marca.md` antes de escolher cor, fonte e texto.
- Legenda: cor de destaque = palavra-chave, nunca a frase inteira.
- Capa: mesma fonte e mesma posição de título em todos os vídeos da série.
- Roteiro: tom de voz do perfil; se o texto soar como outra pessoa, reescreva.

## Regras
- Fato não confirmado não entra no perfil nem no vídeo (preço, data, gramatura,
  resultado). Marque como "a confirmar" e pergunte.
- Mudou a marca? Atualize o `marca.md` com data, em vez de criar outro arquivo.
- Não copie identidade de outra marca a pedido de "quero igual ao X":
  traduza para direção de estilo (escuro, minimalista, tipografia grande).
