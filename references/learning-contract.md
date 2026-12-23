# Learning Contract

This file is the sole authority for mastery, evidence, retention, weak points, help, and spaced repetition.

## Mastery matrix

| `mastery` | Observable requirement |
| --- | --- |
| 0 | No valid evidence. |
| 20 | Recognizes terms or attempts with intensive help. |
| 40 | Partially applies a known procedure: with directional help or a partial hint, or autonomously with a material element missing. |
| 60 | One autonomous Feynman explanation and one independent autonomous standard application. |
| 80 | Requirements for 60, with an autonomous standard application transferred to a new context (see *Transfer*). |
| 100 | Performance for 80 repeated across at least two session IDs and two contexts, including limit detection or self-correction. The repetition is of the autonomous application itself; a Feynman explanation or supporting evidence in the second session does not replace it. |

Every level above 0 rests on recorded attempts: 20 and 40 need at least one, guided or partial, attached to the topic, and `scripts/validate_study.py` rejects them without it. Never raise mastery from an impression of the conversation.

An evidence is independent when it tests a different behavior or uses a substantially different task. When raising mastery, an evidence whose `recorded_at` is more than 45 days before the date of the change stays as history but does not count until a new autonomous attempt of the same behavior, recorded as a new evidence, reconfirms it. The validator cannot check this rule, since the state does not record when a level was raised; `scripts/tutor.py evidence` applies it at each change.

A **standard application** performs the essential form of the current lesson's observable objective for that topic from start to finish; in programming, that usually means implementing the target capability and showing that it behaves as the objective requires. When the objective has several parts, the standard application performs all of them. Which behavior is standard follows the objective: when the objective is to trace or predict code, a trace is the standard application.

Narrower behaviors — predicting one output, tracing one loop, writing an isolated `assert`, recalling a command — are **supporting evidence**. Record them with `kind: "supporting"`, never as `application`, and use them for weak points and teaching decisions. They do not satisfy the standard application required for 60; because `scripts/validate_study.py` requires an `application` for 60, it rejects a 60 backed only by supporting evidence. Understanding checks inside tutor-provided theory are not evidence of any kind, supporting evidence included. Whether an `application` is really standard remains the tutor's judgment, since the validator checks kinds only. When an autonomous correct behavior does not count as a standard application, say so and why whenever mastery is reported, so the learner can see the criterion being applied.

Tutor-provided answers, copied solutions, generated cards, diagrams, images, audio, video, or other media are not evidence. A later autonomous attempt may be evidence.

Course exercises are published without answers, so seeing one does not hand over its solution, and an autonomous attempt at it may be evidence under the normal rules. A programming exercise is checked by the tests published with it: they cover the rules and examples its statement already gives, while cases that are part of the cognitive core, such as edge cases the learner must find, stay with the tutor and are not published, because pointing to a failing case is help step 3. Other exercises are judged by the tutor with the classification above. Passing the tests shows the behavior; the Feynman explanation is still required where the mastery matrix asks for it. A transfer still needs a new context, which a course exercise of the same lesson is not.

Diagnostic observations are not learning evidence. They may position the curriculum and expose prerequisite hypotheses, but they never populate `evidences`, attach to `evidence_ids`, or raise `mastery` without the normal autonomous evidence requirements below.

Learner Profile observations and inferences are also not learning evidence. Profile confidence, autonomy, help dependency, and learner preferences never raise or lower `mastery` or replace the evidence matrix.

## Reasoning ownership

Apply `references/delegation-contract.md` when generative assistance is involved. Response autonomy is not the same as reasoning ownership: an answer written by the learner is guided for any behavior whose material criteria, analysis, conclusion, or essential implementation the tutor supplied first.

That attempt may demonstrate a narrower independent behavior, but evidence for the supplied behavior requires a later reconstruction or a substantially different task in which the learner owns the cognitive core. Conventional documentation does not automatically invalidate autonomy when the assessment objective permits it and it does not provide a copied or near-complete solution.

## Resposta correta e avaliação literal

Uma resposta não precisa usar palavras exatas nem mencionar toda cautela possível para ser considerada correta. O tutor deve avaliar o conteúdo observável, preservar a intenção do aluno e não transformar uma preferência de redação em requisito de domínio.

Antes de classificar uma resposta, verifique:

1. **Ideia central** — o aluno identificou o conceito, ambiente ou decisão principal?
2. **Contexto** — aplicou essa ideia ao problema e ao ambiente corretos?
3. **Justificativa** — explicou a decisão com uma justificativa resumida e verificável? Não exija cadeia de pensamento privada.
4. **Limites, condições e riscos** — há algum limite relevante para o objetivo? Se foi omitido, apresente-o ou ajude o aluno a identificá-lo; quando o objetivo o exigia, faça antes a conferência genérica de *Self-verification before feedback*. A omissão opcional não é erro nem resposta parcial, a menos que o objetivo tenha tornado esse ponto requisito explícito.
5. **Autocorreção após feedback** — o aluno corrigiu ou melhorou a resposta depois de receber feedback? Registre a melhoria; uma nova tentativa autônoma pode ser evidência conforme o nível de ajuda utilizado.
6. **Leitura literal** — não inferir afirmações não feitas, como autorização, acesso irrestrito, ausência de revisão humana ou suporte universal a formatos. Registre somente o que o texto sustenta e sinalize inferências como hipóteses.
7. **Deslize de precisão ou erro de modelagem** — leia a entrega inteira (texto, diagrama, código e explicação entregues juntos). Quando ela mostra explicitamente o raciocínio correto e um único detalhe de forma o contradiz localmente (ponta de seta invertida, rótulo trocado, nome digitado errado), classifique pela intenção demonstrada: é um deslize de precisão, que não rebaixa a classificação. Registre-o no campo `error` da evidência e mostre-o ao aluno como ajuste; se recorrer, ele vira ponto fraco `precision` pela regra normal. O deslize é erro material, e a classificação cai para parcial ou incorreta, quando nenhuma outra parte da entrega mostra a intenção correta, quando ele muda a lógica (laço sem parada, caminho que não se reencontra onde a regra exige, saída ausente) ou quando o próprio detalhe é o núcleo cognitivo da tarefa, como as conexões de um fluxo executável ou um código que roda e falha no comportamento observável.

Use estas classificações:

- **Correta** (`result: "correct"`): ideia central, contexto e justificativa são materialmente adequados, sem contradição relevante.
- **Parcial** (`result: "partial"`): a direção geral está certa, mas falta um elemento material que impede cumprir o objetivo com segurança ou confiabilidade.
- **Incorreta** (`result: "incorrect"`): a ideia central ou o contexto estão errados, há contradição relevante ou a resposta sustenta uma ação insegura.
- **Não entregue** (`result: "failed"`): o aluno desistiu ou não chegou a produzir uma resposta avaliável. Conta como incorreta para a repetição espaçada.

Uma melhoria opcional pode ser recomendada sem rebaixar a classificação. A avaliação continua subordinada à matriz de domínio acima: uma resposta correta isolada não cria evidência independente nem altera os requisitos de 60, 80 ou 100.

## Help ladder

1. Rephrase the task.
2. Retrieve a prerequisite.
3. Ask a directional question.
4. Give a partial hint.
5. Give an incomplete skeleton or pseudocode.
6. Explain a solution.

Steps 5–6 cap that attempt at 20; steps 3–4 cap it at 40. Mastery 60+ requires attempts that received no help beyond what *Help that keeps autonomy* allows.

### Help that keeps autonomy

At any mastery level, an attempt stays autonomous when the only help was:

- step 1, rephrasing the task;
- step 2, retrieving a prerequisite;
- the self-verification prompt;
- an explanation of the context itself: its domain, the meaning of its fields or data formats, and its local terms.

None of these may supply the decision, plan, criteria, analysis, or code of the cognitive core; help that does is step 3 or higher and applies its cap. Record in the evidence which of these helps was given (`help_note`).

Record the highest step used as `help_step`, 0 when there was none. When the tutor had already supplied the reasoning of the cognitive core, the step is 6 even if the learner wrote the answer.

Understanding checks inside tutor-provided theory (predict an output, explain in your own words) are not evidence, so these caps do not apply to them; a wrong answer calls for more teaching.

After an assisted success, reduce support and present a related variation. Guided success informs the next teaching decision but does not establish independent evidence for the supplied cognitive core. A later attempt with no help beyond what *Help that keeps autonomy* allows, or a substantially different task, is required before recording the corresponding autonomous behavior.

## Self-verification before feedback

Before giving feedback on an autonomous application that is partial or incorrect, in any mode, ask once for self-verification with this fixed prompt, translated only into the study language: "Check your solution against every rule and example of the task." Use the same prompt whatever the error is. It must not name what is missing, which rule, case, or category of case fails, or where; pointing to a category such as edge cases is already step 3. This prompt counts as part of the task prompt and does not remove autonomy or apply a cap.

Ask it at most once per task. Keep the first attempt recorded with its own classification. When the learner then finds and fixes the gap without further help, record the corrected version as a new autonomous evidence. When the revised attempt is still partial or incorrect, record it with its own classification and continue with the help ladder; do not repeat the self-verification prompt.

## Transfer

A transfer is an `application` evidence with `transfer: true`. It is a flag, not a `kind`: evidence recorded with `kind: "transfer"` does not count toward 80.

A transfer counts toward 80 only when it is a standard application, autonomous and correct, in a new context: a domain, data set, or project in which this topic's capability has not yet been demonstrated in this study. Real use in the learner's work or in existing repositories is a valid new context.

When a transfer attempt is partial or incorrect, ask for self-verification first. If a gap remains, give feedback; then a new variation in the same new context counts as transfer when it is autonomous and correct. The variation must be a different task in that context; redoing the same task after feedback is guided practice. A third context is not required.

## Retention

`retention` is `unknown`, `low`, `medium`, or `high`. Review failure changes retention and schedules practice; it does not erase demonstrated mastery. Reduce mastery only after two recent autonomous evidences (the last 45 days) show consistent loss of the previously demonstrated capability.

## Weak points

Create a weak point when the same category recurs twice or blocks required evidence. Categories are `conceptual`, `procedural`, `application`, `precision`, and `execution`.

Resolve it after two correct autonomous evidences in different sessions. When the weak point's topic is at mastery 80 or above, one of the two must be a transfer (`transfer: true`). Record its ID, topic, cause, supporting evidence IDs, entry date, exit condition, and status.

During a v1 migration only, an unclassified point may use `category: "unclassified"` with `migration_pending_classification: true`. It remains a pending learner-owned classification and does not count as evidence; classify it before using it in a current learning decision.

## Curriculum completion

Close a checklist item, and complete its lesson, only when mastery is at least 80, required evidence IDs exist, the session log references them, and any explicitly required programming delivery is present. Mastery 100 is reached later, through spaced review, and is never required to close a lesson.

## Spaced repetition

Intervals are 1, 3, 7, 16, 35, and 60 days. A `correct` answer advances one step, `partial` stays on the same step, and `incorrect` or `failed` returns to step 1. Step 1 is the 1-day interval and step 6 the 60-day one; a new card is at step 0 and enters step 1 on its first `correct`. The tutor judges objective correctness first; the student reports confidence separately.
