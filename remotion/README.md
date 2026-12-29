# Renderizador Remotion das videoaulas

Este diretório guarda o **código-fonte** do projeto Remotion. O Remotion desenha um vídeo a partir de componentes React: ele abre cada quadro num Chrome sem janela e grava o resultado em MP4.

O projeto nunca roda daqui. O `video_lesson.py` faz duas coisas:

- copia este diretório para o estúdio do aluno, numa pasta fora do AppData;
- instala nele os pacotes do Node.

A skill continua sem dependências.

## Licença do Remotion

O Remotion **não** é software livre no sentido comum. A licença dele é gratuita nestes casos:

- pessoa física;
- organização sem fins lucrativos;
- empresa com até 3 pessoas.

Uma empresa com 4 ou mais pessoas precisa da licença paga ("Company License"). Os termos estão em <https://www.remotion.dev/license>.

Na prática: a licença MIT do AI Tutor vale para a skill, não para o Remotion. Se o aluno usa a skill dentro de uma empresa com 4 ou mais pessoas, ele precisa dessa licença, mesmo que as aulas sejam só para o estudo dele. Por isso o tutor avisa da licença junto com o pedido para instalar. Sem ela, o renderizador Pillow continua funcionando.

## Instalar no estúdio

A instalação precisa do Node.js 18 ou mais novo e baixa os pacotes do npm e o Chrome Headless Shell, o navegador sem janela que o Remotion usa para desenhar. Por isso só roda com `--download-ok`, depois do sim do aluno:

```
python -I scripts/video_lesson.py install-remotion --project <pasta-do-estúdio>/video-remotion --download-ok
```

O comando:

- copia `package.json`, `package-lock.json`, `tsconfig.json` e `src/`;
- roda `npm ci`, que instala exatamente as versões do `package-lock.json`;
- roda `npx remotion browser ensure`, que baixa o Chrome Headless Shell se ele ainda não estiver no projeto.

Depois, defina `AI_TUTOR_REMOTION_PROJECT` com essa pasta. Com isso, o `render --renderer auto` passa a usar o Remotion.

Quando a skill troca a versão de um pacote (a moldura de 2.0.0 trouxe a fonte Geist, por exemplo), o render recusa o estúdio antigo e pede para rodar o `install-remotion` de novo. O `sync_project` só copia o `src/`, então pacote novo precisa dessa reinstalação.

## Como as peças se dividem

- `src/frame/`: a moldura fixa da "sala de aula num PC", desenhada uma vez fora das cenas e que nunca esmaece.
  - `geometry.ts`: as caixas em pixels de 1080p (cabeçalho, quadro, palco, painel de ferramentas, faixa);
  - `Header.tsx`, `Chalkboard.tsx`, `Band.tsx`: cabeçalho, quadro com as ideias da aula e faixa com a frase-chave;
  - `Tools.tsx`: o painel de variáveis, chamadas e saída das cenas de código.
- `src/style/`: a aparência compartilhada.
  - `tokens.ts`: a paleta de significado, as fontes Geist (texto) e Geist Mono (código) e os tamanhos;
  - `motion.ts`: os três tokens de movimento (entrada, destaque e o esmaecimento de 12 quadros);
  - `stage.tsx`: a janela do palco onde cada cena desenha;
  - `editor.tsx` e `annotate.tsx`: o editor com estado de execução e a anotação presa ao texto, medida pela largura fixa da Geist Mono (0,6 do tamanho da fonte por caractere);
  - `labels.json` e `labels.ts`: os textos fixos da tela em português, inglês e espanhol. Um idioma novo é um bloco a mais no `labels.json`, com as mesmas chaves;
  - `primitives.tsx`, `timing.ts`, `themes.ts`: peças menores, o tempo das entradas e o tema de cada disciplina.
- `src/scenes/`: um componente por tipo de cena do roteiro. Cada um recebe a caixa do palco (`stage`) e desenha só dentro dela.
- `src/explainer/`: o modelo de história ilustrada (`"template": "explainer"`), que não usa a moldura nem as cenas acima.
  - `stage.json`: os lugares e as posições com nome, lidos também pelo Python (`scripts/story.py`);
  - `world.ts`: transforma os eventos que o Python manda em "o que está onde no segundo t"; não desenha nada;
  - `pieces.tsx` e `palette.ts`: os desenhos em SVG e as cores;
  - `motion.ts`: as curvas de movimento;
  - `Explainer.tsx` e `Sounds.tsx`: a aula inteira num desenho só, e os sons gerados por `scripts/story_sound.py`.
  - Peça nova: um desenho em `pieces.tsx`, o nome em `Piece` (`Explainer.tsx`), o limite de texto em `KINDS` (`story.py`) e os lugares que a aceitam no `stage.json`.
- `src/Lesson.tsx`: desenha a moldura e, por cima, cada cena no palco com o fade de 12 quadros e a faixa de áudio.

O layout está em pixels de 1080p, os mesmos da spec de 17/12. O antigo, de 1280×720 ampliado 1,5 vez, só sobrevive para a cena livre escrita no estilo 1.x, que é reduzida para caber no palco.
- `public/clips/`: clipes fixos que a cena `clip` toca (veja abaixo).

As regras de tempo moram no Python (`scripts/remotion_render.py`). Os componentes só leem os segundos que chegam nas propriedades. As cores do código também vêm do Python: o Pygments separa cada linha em pedaços (`scripts/code_colors.py`) e o editor só pinta.

O acabamento fica fora do Remotion, em `scripts/video_finish.py`: o volume da fala é normalizado antes de chegar em `public/`, e o vídeo pronto é conferido com o `ffprobe`. O `--concurrency` do `render` e do `build` controla quantos quadros o Remotion desenha ao mesmo tempo.

## Assets fixos (Blender)

Uma vinheta ou um clipe 3D de conceito é renderizado **uma vez**, por quem mantém a skill, e vai junto em `public/clips/`, listado no `clips.json`. O Blender nunca roda na máquina do aluno: a cena `clip` só toca o arquivo pronto. O formato e o passo a passo estão em [`public/clips/README.md`](public/clips/README.md).
