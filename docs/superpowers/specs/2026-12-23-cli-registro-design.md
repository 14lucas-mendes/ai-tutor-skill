# CLI de registro do estudo: desenho

- **Data:** 2026-12-23
- **Situação:** aprovado em 2026-12-23. Os ajustes que entraram depois, no plano e na revisão, estão marcados com *(ajuste do plano)*, *(ajuste da revisão)* ou *(ajuste do PR 2)*.
- **Parte de:** `docs/decisions/2026-11-23-skill-cli-ou-mcp.md`. O gatilho "estado inconsistente ou contrato pulado" aconteceu, e a ação definida para ele é fazer a CLI.

## 1. Intenção e porquê

Durante o uso real, o agente pulou etapas da sessão e deixou gravações erradas ou incompletas. A causa está no formato: a skill explica como gravar, e o agente edita o JSON à mão. Se ele esquecer uma ligação, uma data ou a validação, nada o impede.

A CLI inverte isso. **O agente informa o que aconteceu; o código decide como gravar.** O que falta vira recusa com uma mensagem clara, na hora em que ainda dá para perguntar ao aluno.

## 2. Como é hoje

Conferido no código em 2026-12-23.

- `references/architecture.md` (*Safe update protocol*) descreve oito passos manuais por gravação.
- `scripts/retrieval.py` e `scripts/spaced_repetition.py` já calculam o registro de recuperação e a próxima revisão de um cartão. Nenhuma instrução da skill manda usá-los.
- `scripts/validate_study.py` aceita, sem aviso:
  - sessão `completed` sem checkpoint, sem evidência e com `next_focus` vazio;
  - duas sessões abertas ao mesmo tempo;
  - domínio 40 com `last_practice` vazio;
  - domínio 40 cuja única evidência teve ajuda no passo 6, que pelo contrato limita a 20. A evidência não tem campo próprio para o passo da ajuda.
- Campos extras no estado são aceitos. Os campos novos deste desenho não exigem migração nem mudança de `schema_version`.
- O contrato de sessões não diz o que fazer com uma sessão em `resumed` que ficou aberta. Aqui ela conta como aberta, igual a `in_progress`.

## 3. Objetivos e limites

**Objetivos**

1. Uma sessão não fecha com etapa de registro faltando.
2. Evidência, tópico, lição e sessão são ligados pelo código, numa gravação só.
3. O domínio nunca passa do que as evidências permitem.
4. Edição feita por fora da CLI, nos campos que ela controla, aparece.
5. Estudos existentes continuam abrindo, sem migração e sem dado inventado.

**Fora desta versão**

- Criar ou revisar lições, tópicos, currículo, projetos, pontos fracos, diagnóstico e perfil. Continuam como hoje; a CLI valida o resultado ao gravar.
- Comandos só de consulta (`due`, `progress`), instalação por `pip`, MCP e celular.
- Conferir a página do curso no fechamento; `scripts/course_check.py` continua separado.

**O que seria fracasso, mesmo funcionando**

- Registrar ficar tão trabalhoso que o agente volta a editar o JSON.
- A CLI preencher sozinha algo que ninguém observou, só para deixar o registro completo.

**O que ela não resolve:** uma resposta mal julgada é gravada com o julgamento errado, só que completa. Ela também não garante que a teoria foi bem ensinada, nem obriga o agente a chamá-la; só torna visível quando ele não chama.

## 4. Caminhos considerados

| Caminho | A favor | Contra |
| --- | --- | --- |
| **A. CLI pequena sobre o código atual (escolhido)** | Remove a gravação manual; usa só a biblioteca padrão; funciona em qualquer agente com terminal | O agente ainda pode editar o arquivo por fora |
| B. Só validador mais rígido | Mais barato | Avisa depois do erro, e a gravação continua manual |
| C. MCP agora | Também abre caminho para o celular | Para isso, exige hospedagem e autenticação antes de a lógica estar provada |

A versão escolhida inclui a parte útil da B (seção 7). O MCP pode vir depois, chamando as mesmas funções.

## 5. Uma sessão, do começo ao fim

```text
$ python <skill_root>/scripts/tutor.py start <estudo> --lesson lesson_funcoes
SESSION: session_8f2c resumed
CHECKPOINT: teoria de return pronta; prática pendente
NEXT STEP: escrever a função media()
DUE CARDS: 2 (card_a1, card_b7)
ACTIVE WEAK POINTS: 1 (weak_return)

$ python <skill_root>/scripts/tutor.py evidence <estudo> --topic topic_funcoes \
    --kind application --result correct --help-step 5 --context "média de notas" --mastery 40
REFUSED: mastery 40 is above the limit for topic_funcoes (20): the best attempt used help step 5
Nothing was saved.

$ python <skill_root>/scripts/tutor.py close <estudo> --outcome completed
REFUSED: missing --checkpoint, --next-step
REFUSED: no evidence in this session; record it or give --no-evidence "<reason>"
Nothing was saved.
```

## 6. Comandos

Todos recebem a pasta do estudo como primeiro argumento. As mensagens saem em inglês, como nos outros scripts; o agente responde ao aluno no idioma do estudo.

**Textos longos.** Qualquer opção pode vir de `--fields <arquivo.json>`, em UTF-8, com os mesmos nomes. A opção escrita na linha de comando vale mais. Isso evita problemas de aspas, crases e acentos no PowerShell.

### `start`

Opções: `--lesson` (repetível), `--no-lesson` (sessão só de revisão), `--approach theory_first|practice_first|configured`.

1. Com sessão aberta, continua nela e não grava nada. A exceção é `--approach`: o aluno pode pedir a troca no meio da aula, e ela fica registrada na sessão. *(ajuste do plano)*
2. Sem sessão aberta, retoma a `interrupted` mais recente com `resumable: true`: acrescenta `resumed` e limpa `ended_at`.
3. Sem nenhuma das duas, abre uma nova. Exige `--lesson` ou `--no-lesson`, liga sessão e lição dos dois lados e passa a lição de `planned` para `in_progress`.
4. Se `--lesson` for diferente da lição da sessão pendente, retoma a pendente e avisa. Para trocar, fecha-se a pendente antes: o contrato manda retomar antes de avançar.
5. Copia `teaching_approach` da sessão anterior da mesma lição, como o contrato já pede. `--approach configured` volta à configuração do estudo.
6. Se já houver várias sessões abertas, continua na mais recente e lista as outras, que se fecham com `close --session`.

Sempre mostra checkpoint, próximo passo, cartões vencidos, pontos fracos ativos e o número de lacunas.

### `evidence`

Obrigatórias: `--topic`, `--kind feynman|application|supporting`, `--result correct|partial|incorrect|failed`, `--help-step 0..6`, `--context`, `--mastery keep|0|20|40|60|80|100`. Quando o resultado não é `correct`, também `--error`.

Opcionais: `--transfer`, `--limit-or-self-correction`, `--help-note`, `--retention`, `--reference <id>`, `--session <id>`, `--at <data>`.

- `help_step` é o passo mais alto da escada de ajuda usado; 0 é nenhum. `autonomous` sai dele: verdadeiro de 0 a 2, falso de 3 a 6. O agente não informa autonomia à parte. Se o tutor já tinha entregado o núcleo do raciocínio, o passo é 6, mesmo que o aluno tenha escrito a resposta.
- `--help-note` guarda ajudas que não tiram autonomia, como a autoconferência e a explicação do contexto.
- `--mastery` é obrigatória para a decisão não ser esquecida. `keep` mantém o nível. A saída mostra o nível atual e o limite.
- `--reference` usa, na falta, a lição da sessão que trata do tópico; se não houver, a própria sessão.
- `--at` e `--session` servem para registrar uma tentativa real que ficou de fora. Data futura é recusada.
- Exige sessão aberta, a não ser com `--session`.
- Recusa uma evidência idêntica a outra da mesma sessão, porque o agente pode repetir o comando sem saber que ele já gravou. Outra tentativa de verdade se distingue pelo contexto ou pelo erro. *(ajuste do plano)* Se só o domínio pedido mudou, aplica a mudança sem criar outra tentativa. *(ajuste da revisão)*

Numa gravação só: cria a evidência, liga ao tópico, atualiza `last_practice` (sem voltar no tempo), domínio, `status` e, se informada, `retention`.

**Limite de domínio.** É o maior nível cujos requisitos as evidências do tópico cumprem, contando a nova:

| Nível | Requisito conferido |
| --- | --- |
| 20 | Uma tentativa registrada |
| 40 | Uma tentativa `correct` ou `partial` com ajuda até o passo 4 |
| 60 | `feynman` e `application`, ambas autônomas e corretas |
| 80 | O de 60, mais uma `application` com `transfer: true`, autônoma e correta |
| 100 | O de 80, com `application` autônoma e correta em duas sessões e dois contextos, e `limit_or_self_correction` *(ajuste da revisão: o validador, mais antigo, aceita qualquer tipo de evidência na segunda sessão)* |

- Para subir de nível, evidência com mais de 45 dias não conta, como diz o contrato. O validador não consegue conferir isso; a CLI consegue, porque está na hora da mudança.
- Evidência antiga sem `help_step` segue o campo `autonomous` que já tem e pode sustentar 40.
- Manter o nível atual é sempre aceito, inclusive `legacy_mastery`.
- Baixar de nível exige duas evidências autônomas e não corretas do tópico nos últimos 45 dias. O contrato diz "recentes" sem definir prazo; uso o mesmo. Abaixo de 80, a lição concluída do tópico volta para `in_progress`. *(ajuste da revisão)*
- Se uma aplicação é mesmo "padrão" ou se o contexto é mesmo novo continua sendo julgamento do tutor.

### `recall`

Registra a tentativa de recuperação feita antes da explicação, com `record_retrieval_attempt`, que já existe. Obrigatórias: `--topic`, `--prompt`, `--outcome`, `--support-level 0..5`. Opcional: `--retention`, porque uma revisão pode mudar a retenção sem criar evidência. *(ajuste do plano)* Exige sessão aberta. Não cria evidência.

### `card`

Registra a revisão de um cartão com `schedule_card`, que já existe, e a política de espaçamento do estudo. Obrigatórias: `--card`, `--result`, `--confidence 0..100|none`.

Status do cartão: `new` vira `learning` na primeira revisão; `learning` vira `review` ao chegar ao intervalo de 7 dias; erro devolve para `learning`. Cartão `suspended` é recusado. Não exige sessão, porque o cartão não guarda uma. O mesmo resultado para o mesmo cartão em menos de 12 horas é recusado como comando repetido, para não avançar o intervalo duas vezes. *(ajuste do PR 2)*

### `close`

Obrigatórias: `--outcome completed|interrupted`, `--checkpoint`, `--next-step`. Também `--no-evidence "<motivo>"` quando a sessão não tem evidência; com evidência, essa opção é recusada.

Opcionais: `--lesson-done <id>` (exige domínio 80), `--next-focus <id>`, `--difficulty`, `--file` (repetível), `--session <id>`.

- Acrescenta a transição e `ended_at`. `resumable` fica verdadeiro só em `interrupted`.
- Calcula `topic_ids` e `evidence_ids` da sessão a partir das evidências; o agente não os informa.
- `next_focus` passa a ser a lição da sessão, se ela não terminou. Se terminou, ou se a sessão não tem lição, `--next-focus` é obrigatória.
- Depois de gravar, atualiza `session-log.md` e `flashcards.md` pelas regras atuais: arquivo mantido à mão é preservado. Falha nessa parte vira aviso, porque o JSON já está certo e a projeção pode ser refeita.

### `check`

Não grava nada. Mostra erros do validador, lacunas (seção 7) e edições por fora (seção 8). Sai com 1 se houver erro ou edição por fora, e 0 se houver só lacunas.

`check --accept "<motivo>"` aceita a edição por fora e guarda data e motivo. É também o caminho para corrigir um registro errado, com a confirmação do aluno. *(ajuste da revisão)*

## 7. Lacunas

`validate_study.py` passa a listar lacunas como `WARNING`, sem mudar o código de saída:

- sessão `completed` ou `interrupted` sem checkpoint;
- sessão `completed` sem evidência e sem motivo registrado;
- mais de uma sessão aberta;
- tópico com domínio acima de 0 e `last_practice` vazio ou anterior à última evidência;
- sessões concluídas e `next_focus` vazio.

São avisos porque estudos antigos têm lacunas que ninguém consegue preencher com honestidade. A CLI impede as novas. A correção de uma antiga só entra com informação confirmada pelo aluno.

Dois **erros** novos, que só podem ocorrer em evidência com o campo novo: `help_step` fora de 0 a 6 e `autonomous: true` com `help_step` de 3 ou mais.

## 8. Edição por fora da CLI

Cada gravação guarda no próprio arquivo um resumo (SHA-256 encurtado) dos campos que a CLI controla, um por registro. Assim o `check` diz qual sessão, evidência ou tópico mudou. *(ajuste do plano)* Fica no mesmo arquivo para não haver duas gravações que possam se separar.

- **`state.json`:** `sessions` (sem `practice_strategy`), `evidences`, `retrieval_attempts` e, de cada tópico já trabalhado, `mastery`, `status`, `retention`, `last_practice` e `evidence_ids`.
- **`cards.json`:** os campos de agendamento dos cartões já revisados.
- Ficam fora tópicos novos com domínio 0, lições, cartões novos, pontos fracos e o resto que ainda se edita à mão. Criar uma lição não dispara alerta.
- O resumo é do conteúdo, não do texto do arquivo. Mudar a quebra de linha no Windows não dispara alerta.

Se o resumo não bater, os comandos que gravam no arquivo recusam e mandam rodar `check`. O agente mostra ao aluno os registros mudados, e `check --accept` libera. Uma junção de conflito do Git feita à mão também passa por aqui, de propósito.

Isso **detecta, não impede**: um agente que quisesse burlar conseguiria recalcular o resumo. O alvo é o esquecimento.

Num estudo sem resumo, a primeira gravação cria um. Se houver lacunas antes disso, elas aparecem como aviso.

## 9. Regras de gravação

- Cada comando grava **um** arquivo canônico, com `atomic_update_json` (trava, revisão e troca atômica).
- O candidato é validado antes de gravar. O comando recusa se a gravação **criar** erro novo; erro que já existia vira aviso e não trava a aula.
- Recusa diz tudo o que falta de uma vez, termina com `Nothing was saved.` e sai com 2. Erro de leitura ou de trava sai com 1. Sucesso sai com 0 e mostra os IDs criados.
- Trava que sobrou de uma sessão interrompida não é apagada sozinha; a mensagem mostra o caminho do arquivo.
- As datas vêm do relógio, em UTC.

## 10. Código e instruções

- **`scripts/tutor.py`:** comandos, opções e mensagens. É um script da skill, sem `pyproject.toml`, ao contrário do que a decisão de 23/11 imaginava. Um comando instalado à parte poderia ficar numa versão diferente da skill.
- **`scripts/study_record.py`:** funções puras de sessão, evidência, limite de domínio e resumo. Recebem o estado e devolvem o novo, sem ler arquivo nem imprimir. É o que um MCP usaria.
- **Instruções:** `SKILL.md`, `references/state-contract.md`, `references/architecture.md` e os fluxos `session`, `review`, `feynman` e `flashcards` passam a mandar usar os comandos e a proibir a edição manual dos campos da seção 8. `references/learning-contract.md` ganha só o campo `help_step`; as regras de domínio não mudam.
- **`docs/decisions/2026-12-23-cli-de-registro.md`:** registra que o gatilho ocorreu e o que foi decidido. A decisão de novembro fica como histórico.
- **README:** uma seção curta com os comandos.

## 11. Entrega

1. **PR 1, o que resolve a dor:** `start`, `evidence`, `recall`, `close`, `check`, lacunas, resumo do `state.json`, instruções e decisão. O `recall` entra aqui porque grava no mesmo arquivo que o resumo cobre.
2. **PR 2:** `card` e resumo do `cards.json`.

Depois deles, volta o PR B do vídeo.

**Testes**

- Cada recusa e cada linha da tabela de domínio tem um teste.
- Um teste percorre uma sessão inteira, da abertura ao fechamento, interrompida e retomada.
- Um teste garante que uma recusa deixa o arquivo idêntico, byte a byte.
- Um estudo antigo, com lacunas, abre e grava sem migração.
- O CI roda nos três sistemas, com acentos e crases vindos de `--fields`.
- Novos cenários de comportamento: registrar pela CLI, não contornar uma recusa e perguntar ao aluno o que falta.

**Pronto quando:** três sessões reais seguidas terminarem com `check` sem erro, sem edição por fora e sem lacuna nova. Só o uso confirma isso; os testes não bastam.

## 12. Fica com quem implementa

Nomes internos, texto exato das mensagens, formato do resumo no JSON e divisão dos testes.
