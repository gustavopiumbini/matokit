---
name: beat-edit
description: Edição hype cortada na batida — mapa de batidas da trilha, cortes e zooms nos graves e no drop, palavra gigante com slam, flash/strobe controlado, grão de filme e versão slowed+reverb. Use quando o usuário pedir "edit na batida", "beat edit", "phonk edit", "hype", "corta no grave/drop", "palavra gigante batendo" ou vídeo de produto/moda/esporte com energia de clipe.
---

# Beat Edit

Vídeo hype não é "cortar rápido": é cada corte cair **em cima** de um evento
sonoro. Quem assiste sente sincronia antes de entender. Esta skill mede a
trilha, monta um mapa de batidas e só então edita.

## Entradas

- Trilha (wav/mp3) ou vídeo já com a música.
- Clipes/fotos na ordem de energia desejada (fraco → forte) ou liberdade p/ ordenar.
- Palavra/frase de impacto (opcional): nome da marca, do drop, do produto.
- Formato: padrão 9:16 1080×1920 30 fps; duração = trecho forte da música (8–20 s).

## Workflow

### 1. Mapa de batidas (medir, não chutar)

```bash
python3 scripts/bpm_key.py trilha.wav        # BPM + tom (librosa, se houver)
ffmpeg -i trilha.wav -af "lowpass=f=150,astats=metadata=1:reset=1" -f null - 2>&1 | head
```

Monte `batidas.json`: lista de tempos (s) de cada batida, marcando força
(fraca/forte/drop). Sem librosa, detecte onset de grave com numpy: energia
em banda <150 Hz por janela de 10 ms, pico local acima de limiar = batida.
Confira o dobro/metade do BPM ouvindo um clique gerado sobre a grade.

Regras de grade:
- Corte visual só em batida forte ou no drop; batida fraca ganha zoom/scale, não corte.
- Nunca dois cortes a menos de 4 frames um do outro (vira tremida, não ritmo).
- O drop é o clímax: guarde o melhor clipe e a palavra gigante para ele.

### 2. Storyboard por batida

Tabela antes de renderizar: tempo | batida | clipe | movimento | texto | som.
Mostre frames de aprovação nos 3 momentos-chave: abertura, pré-drop, drop.

### 3. Montagem

- Cada segmento entra com punch-in (scale 1.0→1.08 rápido) ou whip pan curto.
- **Palavra gigante slam:** texto ocupando 70–90% da largura, entra com scale
  1.6→1.0 em 4–6 frames + impacto sonoro no frame do pouso, sai no próximo grave.
  Uma palavra por batida forte; fonte pesada, caixa alta, contraste máximo.
- **Flash/strobe com segurança fotossensível (obrigatório):** no máximo
  3 flashes por segundo, nenhum flash de tela cheia acima de 80% de brilho
  alternando com preto, e nunca strobe contínuo por mais de 2 s. Prefira
  flash parcial (overlay branco a 25–40% por 2 frames) no drop. Se o usuário
  pedir "strobe pesado", explique o limite e entregue dentro dele.
- **Grão:** overlay de grão animado a 12–20% de opacidade + leve vinheta;
  grão parado parece sujeira no encode — anime trocando o frame do grão.
- Speed ramp: clipe a 0.5× antes do drop, 1×–1.5× depois, sempre pousando
  o movimento numa batida.

### 4. Som

- Grave da trilha manda; SFX só reforçam: impacto no slam, whoosh curto nas
  trocas, riser no pré-drop. Nada compete com o kick.
- **Slowed+reverb (versão alternativa):** `atempo` não serve (preserva pitch);
  use resample para baixar pitch junto: `aresample=48000,asetrate=48000*0.85,aresample=48000`
  + reverb por convolução ou `aecho` suave. Refaça o mapa de batidas da versão
  lenta — os tempos mudam, os cortes acompanham.
- Loudness final −14 LUFS, true peak ≤ −1 dBTP.

### 5. QC

- [ ] Cada corte a ≤1 frame de uma batida do mapa (confira com `detect_cuts.py` × `batidas.json`)
- [ ] Strobe dentro do limite (≤3/s, sem tela cheia alternando)
- [ ] Palavra gigante legível em tela de celular, fora das safe zones
- [ ] Versão slowed (se pedida) com mapa refeito, não só áudio trocado
- [ ] `scripts/qc_video.py` rodado e relatório anexado
