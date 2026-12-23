# AI Tutor: registrar o estudo por comandos

- **Data:** 23/12/2026
- **Status:** decidido. A skill continua; a gravação do histórico passa para uma CLI dentro dela.
- **Parte de:** [decisão de 23/11/2026](2026-11-23-skill-cli-ou-mcp.md)
- **Desenho:** `docs/superpowers/specs/2026-12-23-cli-registro-design.md`

## O que aconteceu

A "Dor 1" da decisão anterior ficou real no uso: o agente pulou etapas e deixou gravações incorretas. Era um dos sinais definidos para fazer a CLI.

## Decisão

- Sessões, evidências, recuperações, domínio e retenção são gravados só por `scripts/tutor.py`: `start`, `recall`, `evidence`, `close` e `check`.
- O agente informa o que aconteceu. O código liga, calcula, valida e grava, ou recusa e diz o que falta.
- Mudança feita por fora nesses registros trava a gravação até o aluno aceitar.
- `card` registra a revisão de um cartão e agenda a próxima, sem exigir sessão.
- O ensino continua nas instruções da skill.

## Por que um script da skill, e não um pacote instalado

A decisão anterior imaginava um `pyproject.toml`. Um comando instalado à parte poderia ficar numa versão diferente da skill, e o agente seguiria instruções que o comando não entende. Como script, os dois mudam juntos.

## O que ela não resolve

- Um julgamento errado do tutor é gravado do mesmo jeito, só que completo.
- O agente ainda pode editar o arquivo. Isso aparece, mas não é impedido.
- Estudar pelo celular continua fora. Se isso pesar, o MCP usa as mesmas funções de `scripts/study_record.py`.

## O que falta

- Pontos fracos, lições e currículo continuam gravados à mão.

## Como saber se funcionou

Três sessões reais seguidas em que `check` termina sem erro, sem mudança por fora e sem lacuna nova. Se o agente continuar editando o arquivo, o próximo passo é rever as instruções ou o MCP, não acrescentar mais regras de validação.
