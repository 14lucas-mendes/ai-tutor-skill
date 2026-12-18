# Clipes fixos

Aqui ficam os vídeos prontos que a cena `clip` toca: uma vinheta de abertura, um clipe 3D de um conceito. Hoje a pasta está vazia de propósito. Ela é o encaixe para quando um clipe existir.

## A regra

- O clipe é feito **uma vez**, por quem mantém a skill (no Blender, por exemplo), e vem junto com a skill.
- **Nunca** se roda Blender na máquina do aluno. O render da aula só toca o arquivo pronto.
- Só entra clipe listado no `clips.json`. Um roteiro não consegue apontar para um arquivo de fora desta pasta.

## Formato

- MP4, H.264, 1920×1080, 30 quadros por segundo, sem som (a cena toca mudo; a voz é a da aula).
- Nome simples, sem espaço: letras, números, `.`, `_` e `-`, terminando em `.mp4`.
- Fundo escuro, na paleta da aula, para a troca de cena não piscar.

## Como acrescentar um clipe

1. Copie o arquivo para esta pasta, por exemplo `vinheta.mp4`.
2. Meça a duração: `ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 vinheta.mp4`.
3. Liste no `clips.json`:

```json
{
  "clips": [
    { "file": "vinheta.mp4", "seconds": 4.0 }
  ]
}
```

No roteiro, a cena fica assim:

```json
{ "type": "clip", "title": "Abertura", "clip": "vinheta.mp4", "steps": [{ "say": "Bem-vindo à aula de hoje." }] }
```

O clipe começa junto com a cena. Se a fala for mais longa, ele segura o último quadro até a cena acabar.
