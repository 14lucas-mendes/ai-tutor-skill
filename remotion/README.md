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

A instalação precisa do Node.js 18 ou mais novo e baixa os pacotes do npm. Por isso só roda com `--download-ok`, depois do sim do aluno:

```
python -I scripts/video_lesson.py install-remotion --project <pasta-do-estúdio>/video-remotion --download-ok
```

O comando:

- copia `package.json`, `package-lock.json`, `tsconfig.json` e `src/`;
- roda `npm ci`, que instala exatamente as versões do `package-lock.json`.

Depois, defina `AI_TUTOR_REMOTION_PROJECT` com essa pasta. Com isso, o `render --renderer auto` passa a usar o Remotion.

## Como as peças se dividem

- `src/style/`: a aparência fixa.
  - `tokens.ts`: cores, fonte Geist Mono, grade e escala;
  - `primitives.tsx`: peças como painel, título e chip;
  - `timing.ts`: o tempo das entradas;
  - `themes.ts`: o tema de cada disciplina.
- `src/scenes/`: um componente por tipo de cena do roteiro.
- `src/Lesson.tsx`: junta as cenas com o fade de 12 quadros e a faixa de áudio.
- `public/clips/`: clipes fixos que a cena `clip` toca (veja abaixo).

As regras de tempo moram no Python (`scripts/remotion_render.py`). Os componentes só leem os segundos que chegam nas propriedades.

O acabamento fica fora do Remotion, em `scripts/video_finish.py`: o volume da fala é normalizado antes de chegar em `public/`, e o vídeo pronto é conferido com o `ffprobe`. O `--concurrency` do `render` e do `build` controla quantos quadros o Remotion desenha ao mesmo tempo.

## Assets fixos (Blender)

Uma vinheta ou um clipe 3D de conceito é renderizado **uma vez**, por quem mantém a skill, e vai junto em `public/clips/`, listado no `clips.json`. O Blender nunca roda na máquina do aluno: a cena `clip` só toca o arquivo pronto. O formato e o passo a passo estão em [`public/clips/README.md`](public/clips/README.md).
