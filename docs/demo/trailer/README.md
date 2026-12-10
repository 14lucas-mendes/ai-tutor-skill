# Trailer do AI Tutor

O vídeo de apresentação do README: 48 s, 1920×1080, sem narração. É uma composição Remotion própria. Não usa o roteiro de videoaula, e o estilo dela é outro: fundo claro, texto em movimento.

- `src/parts.tsx`: cores, fontes e peças (papel pontilhado, texto que entra desfocado, pílulas, estrelas, ícones).
- `src/Trailer.tsx`: as 10 cenas e quanto tempo cada uma dura.
- `public/aula.png`: um quadro de videoaula desenhado pelo estúdio, mostrado na cena "VIDEOAULA".

## Como renderizar

O trailer usa o mesmo Remotion do estúdio (`video_lesson.py install-remotion`). Numa pasta fora da skill:

1. copie o conteúdo desta pasta;
2. ligue a pasta `node_modules` à do estúdio (no Windows: `mklink /J node_modules <estúdio>\video-remotion\node_modules`);
3. rode `node_modules/.bin/remotion render src/index.ts Trailer ai-tutor-trailer.mp4`.

As fontes são Georgia, Segoe UI e Cascadia Mono, que já vêm com o Windows. Em outro sistema, o navegador do Remotion troca por fontes parecidas.

O `.mp4` não entra no Git. Para o README, ele é enviado ao GitHub arrastando o arquivo para um comentário de PR, e o link gerado vai para o topo do README.
