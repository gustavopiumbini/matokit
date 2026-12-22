# Revisão por frames em 5 passadas (referência compartilhada)

Nenhum vídeo sai sem passar pelas cinco. Cada passada tem um olhar diferente;
misturar tudo numa olhada só é como erro passa.

## Passada 1 — Storyboard
Frames-chave (gancho, prova, virada, CTA) em contact sheet, antes do render.
Confira: história se entende só pelos frames? Gancho prende? CTA aparece?

## Passada 2 — Transições
Frames imediatamente antes/depois de cada corte ou morfismo.
Confira: corte cai na batida/palavra certa? Algum frame quebrado, texto cortado,
elemento piscando por 1 frame?

## Passada 3 — Tamanho de celular
Veja os frames reduzidos à largura real de um celular (~390 px).
Confira: legenda e texto principal legíveis? Rosto/produto reconhecível?
Nada importante sob botões, legenda do app ou barra de progresso (safe zones)?

## Passada 4 — Contact sheet do encode
Extraia frames do **arquivo final exportado** (não do projeto):
`python3 scripts/extract_frames.py final.mp4 --count 12 --sheet`
Confira: compressão não destruiu texto/grão? Cores iguais às aprovadas?
Nenhum trecho preto/parado inesperado?

## Passada 5 — Relatório
Rode `scripts/qc_video.py final.mp4` (e `qc_captions.py` se houver legenda) e
anexe o relatório markdown à entrega: resolução, fps, duração, loudness,
trechos parados e pendências. Entrega sem relatório é entrega sem conferência.
