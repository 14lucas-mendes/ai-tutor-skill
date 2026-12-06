# Videoaula no estilo editorial, com Remotion: desenho

- **Data:** 2026-12-05
- **Situação:** aprovado pelo aluno em 2026-12-05
- **Onde vai morar:** `docs/superpowers/specs/2026-12-05-video-remotion-design.md` no repositório da skill (`14lucas-mendes/ai-tutor-skill`), na branch `feat/video-remotion`
- **Código afetado:** `scripts/video_lesson.py`, `tests/test_video_lesson.py`, uma pasta nova com o projeto Remotion da skill, `references/media-providers.md` (seção *Local video lessons*), `references/workflows/media.md`, `README.md` e `requirements-video.txt` (ou um arquivo irmão para as dependências de Node)
- **Referência visual aprovada:** o teste `aula19-parte1-trecho-remotion-v3.mp4` (78 s da lição 19, parte 1), em `media/lesson_19-python-intermediario/video/teste-remotion/` no estudo `python_automacoes-tutor`. O código descartável que o gerou está em `C:\Users\lucka\ai-tutor-estudio\remotion\src\` (`theme.tsx`, `Aula19.tsx`, `Board.tsx`). Ele serve de referência de estilo, não de base de código.

## 1. Intenção e porquê

O aluno estuda ADS pelo modo curso da skill e quer videoaulas que **não pareçam mecânicas**. Hoje o `video_lesson.py` desenha os quadros com o Pillow: slides escuros e corretos, mas duros. O aluno quer um vídeo adulto, dinâmico e ilustrativo, no tom das referências que trouxe: canais de tecnologia com fundo grafite, tipografia editorial, interfaces (terminal, IDE, chat) como personagens e metáforas desenhadas como objetos sobre um tabuleiro.

Caminhos já testados e descartados nesta conversa:

- **Vídeo e imagens gerados por IA realista** (Veo, Nano Banana): o aluno achou "muito ruim", e o custo passa do teto.
- **Banco de imagens** (Pexels): exige conta e chave nova, o que o aluno recusa.

O teste em Remotion foi aprovado na terceira versão, depois de três pedidos do aluno:

1. **Blocos 3D legíveis.** Fichas deitadas num plano inclinado não se liam. Viraram blocos isométricos em pé, com cartões de frente para a câmera.
2. **Nada flutuando.** Câmera que se move, painéis que balançam e zoom com desfoque "pixelam" e dificultam a leitura. Os elementos ficam parados no lugar onde aparecem.
3. **Uma fonte só**, moderna e de programação: **Geist Mono** em tudo. Antes havia uma serifada nos títulos e uma sem serifa no corpo.

O aluno também pediu 1080p.

O papel do Opus (o tutor, na assinatura do aluno) é de **diretor**. Ele escreve o roteiro, escolhe as cenas, escreve uma cena sob medida quando o catálogo não tem a metáfora certa, confere quadros e fala e corrige.

## 2. Objetivos

1. **Um renderizador novo, em Remotion, para o mesmo roteiro.**
   - O roteiro de hoje (`schema_version: 1`, cenas com `steps`, cada passo com `say`) continua sendo a fonte.
   - O Python continua cuidando da voz e da linha do tempo. A duração de cada fala dá o tempo de cada passo, como já acontece.
   - O Remotion só desenha.
2. **O catálogo de cenas no estilo aprovado.**
   - Os sete tipos atuais (`title`, `list`, `flow`, `code`, `compare`, `ide`, `questions`) são redesenhados no estilo novo, com os mesmos campos.
   - Entram tipos novos, tirados do teste:
     - um **cartão de estrutura de dados**: as linhas chave/valor de um dicionário ou de um objeto aparecem uma a uma, e uma linha pode ser marcada como erro;
     - um **terminal** sozinho, com prompt, comando digitado e saída;
     - um **tabuleiro isométrico** com blocos e cartões em pé, ligados por traços. Exemplo: a classe como molde e os objetos saindo dela;
     - um **número em destaque**, o grande número com legenda.
   - Os nomes e os campos exatos ficam para o construtor (seção 10).
3. **A cena livre (o "híbrido").**
   - Quando a aula pede uma metáfora que o catálogo não tem, o roteiro usa uma cena de tipo livre.
   - Ela aponta para um componente escrito pelo Opus só para aquela cena. O arquivo é guardado junto do roteiro, para poder renderizar de novo.
   - A cena livre usa as mesmas peças de estilo do catálogo e as mesmas regras da seção 6.
4. **Tema por disciplina.**
   - Um campo no topo do roteiro escolhe o tema: cor de destaque, ícone do caminho no topo e rótulos.
   - A primeira versão traz o tema de programação (o do teste). O mecanismo deixa acrescentar outros quando outra disciplina do ADS chegar.
   - A fonte, o fundo e o comportamento são os mesmos em todos os temas.
5. **1920×1080, 30 quadros por segundo**, com a legenda `.srt` numa faixa separada, como hoje.
6. **O desenhista em Pillow fica como reserva.** O renderizador é escolhido por opção. Sem Node ou sem o projeto Remotion instalado, o `render` continua funcionando com o Pillow.
7. **Conferência pelo diretor.**
   - Um comando tira quadros soltos de uma cena ou de um passo, sem renderizar o vídeo inteiro.
   - Outro comando monta uma folha de quadros (contact sheet) do vídeo pronto.
   - O Opus usa os dois para conferir, antes e depois.

## 3. Fora do escopo

- Vídeo ou imagem gerados por IA, e apresentador em cena.
- **Movimento de câmera, flutuação, zoom e desfoque.** Foram pedidos e depois rejeitados pelo aluno.
- Contas novas, chaves de API novas ou qualquer serviço pago além da voz que já existe.
- Rodar o código da aula durante a renderização. As saídas continuam escritas no roteiro e conferidas antes, como hoje.
- Mudar o áudio de revisão (`audio_review.py`) e a voz (`cloud_voice.py`).
- Gravar a legenda na imagem (princípio da redundância).
- Refazer agora as videoaulas já entregues. Isso é pedido à parte, aula por aula.

## 4. Seria um fracasso, mesmo funcionando

- Algum elemento se move depois de aparecer, ou a imagem perde nitidez em movimento.
- Aparece uma segunda fonte, ou texto pequeno demais para ler num celular, ou texto cortado ou sobreposto.
- Os blocos 3D não se leem: o nome e os campos têm de estar num cartão de frente para quem assiste.
- A tela perde a sincronia com a fala: algo aparece depois de a narração ter passado, ou o código continua a ser digitado na fala seguinte.
- As aulas ficam com cara de modelo repetido, sempre as mesmas três cenas, sem a metáfora da aula. É para evitar isso que existe a cena livre.
- **Uma cena livre quebra o vídeo inteiro.** Uma cena livre com erro deve falhar sozinha e avisar qual é, antes do render longo.
- A renderização fica lenta demais. Meta: uma parte de 10 minutos renderiza em até 20 minutos nesta máquina (Ryzen com 24 threads e Radeon RX 550, sem placa para IA).
  - **Medição:** o teste v3 (78 s em 1920×1080, com a concorrência padrão do Remotion) levou 124 s, contando a montagem do pacote. Isso projeta cerca de 15 minutos para 10 minutos de vídeo, dentro da meta.
  - Passar da meta gera aviso, não bloqueia. A qualidade (1080p, nitidez) não é trocada por velocidade.
- Um roteiro válido hoje deixa de validar, ou deixa de renderizar com o Pillow.

## 5. Restrições

- **Custo por vídeo de no máximo US$ 2.** Desenhar é local e de graça. O único custo é a voz pela nuvem (OpenRouter, `google/gemini-2.5-pro-tts`, voz `Charon`), com o consentimento a cada render e o cache que já existem.
- **Nada da aula sai do computador para desenhar.** O render funciona sem internet.
  - As fontes ficam guardadas no projeto, em vez de baixadas do Google Fonts na hora. Isso porque o `@remotion/google-fonts` usado no teste busca as fontes na rede.
  - Os pacotes do Node são instalados uma vez, com o consentimento do aluno, como foi feito no teste.
- **O estúdio continua fora do estudo e fora do `AppData`**, em `C:\Users\lucka\ai-tutor-estudio`. O projeto Remotion instalado mora lá, com `node_modules` (cerca de 310 MB). O estudo só recebe o MP4 (fora do Git), o `.srt`, o roteiro e as cenas livres.
- **Versões fixas.**
  - Remotion 4.0.548, React 19 e Node 18 ou mais novo. A máquina tem o Node v24.15.0.
  - As versões ficam travadas num `package.json` e num `package-lock.json` guardados na skill.
  - O Remotion é gratuito para uso individual. A licença fica citada na documentação.
- **O `.env` do estúdio nunca é aberto nem impresso.** A chave continua sendo lida só pelo lançador (`estudio.cmd`).
- **Mudança por branch e PR na skill**, com o CI verde (Windows, Linux e macOS, `validate_skill` e `compileall`).
  - Os testes de Python que não precisam de Node continuam rodando sem ele: validação do roteiro e geração dos dados que o Remotion recebe.
  - Se a checagem de tipos do TypeScript vai para o CI é decisão do construtor.
- **Formato do roteiro.**
  - Um roteiro antigo continua válido, sem mudança.
  - Tipos novos e campos novos são acréscimos. Só sobe o `schema_version` se algo deixar de ser compatível.

## 6. Regras de estilo (do teste aprovado)

Valem para o catálogo e para a cena livre.

- **Quadro:**
  - fundo grafite (`#17181b`) com grade sutil de 48 px;
  - duas manchas de cor suaves e paradas (roxo e verde-azulado);
  - vinheta nas bordas;
  - nada de partículas.
- **Tipografia:**
  - **Geist Mono em tudo**, de 400 a 700;
  - títulos de cena em peso 600 com espaçamento levemente fechado;
  - acima do título, um "kicker" em caixa alta espaçada, como `01 · O PROBLEMA`;
  - legenda de duas linhas no canto inferior direito;
  - caminho no topo, como `ai-tutor / Python intermediário`.
- **Peças:**
  - painéis escuros com cantos de 14 px, janela com três bolinhas e título;
  - chips coloridos para rótulos;
  - realce de sintaxe;
  - cursor de bloco que pisca.
- **Paleta:** a do teste (`theme.tsx`): roxo `#A78BFA`, azul `#7AA2F7`, verde `#9ECE6A`, vermelho `#F7768E`, âmbar `#E0AF68`, verde-azulado `#5EBABE`, texto `#ECEDEF`, apagado `#8D919B`.
- **Movimento:**
  - cada elemento **entra**: surge com um deslizar curto, é digitado ou é desenhado;
  - depois fica **parado**;
  - a troca de cena é só por esmaecimento (fade);
  - animações de conteúdo são permitidas quando ensinam algo, como o molde que cai e os objetos que saltam até o lugar, mas terminam paradas;
  - sem câmera virtual, sem balanço e sem desfoque.
- **3D:**
  - projeção isométrica desenhada em SVG (o teste usou SVG puro, sem 3D do CSS);
  - os blocos levam um rótulo curto numa face lateral;
  - a informação que se lê fica num cartão em pé, de frente, ligado ao bloco por um traço.
- **Legibilidade:** nada menor que cerca de 14 px na tela de 1280×720, o que dá 21 px em 1080p. Antes de liberar o render, cada cena é conferida em quadros soltos.
- **Sincronia:**
  - o que se move num passo termina até 75% da fala, como já vale para a cena `ide`;
  - cada passo mostra o que a fala daquele passo diz.

## 7. Caminhos considerados

| Caminho | O que é | Prós | Contras |
|---|---|---|---|
| A. Só catálogo | O Remotion desenha o roteiro com um catálogo fixo de cenas | Visual sempre igual ao aprovado; render barato; roteiro conferível antes da voz | Metáfora nova só existe depois que alguém cria a peça; risco de aula com cara de modelo |
| B. Código sob medida por vídeo | O Opus programa cada vídeo inteiro, como no teste | Liberdade total | Centenas de linhas por vídeo de 5 a 10 minutos; lento; gasta muito da assinatura; visual varia; erros novos a cada vídeo |
| **C. Híbrido (escolhido)** | Catálogo como base, mais uma cena livre por metáfora que o catálogo não cobre | Qualidade do catálogo com adaptação ao tema; o código sob medida fica pequeno e isolado | Mais coisa para montar agora; a cena livre precisa de regras e de conferência própria |

**Escolhido pelo aluno: C.** O tutor tinha recomendado A primeiro e C depois. O aluno preferiu já incluir a cena livre, para que o vídeo se adapte ao tema de cada aula e disciplina.

**Dentro do caminho C, chamadas do tutor (o aluno pode corrigir):**

- **O Pillow fica como reserva**, em vez de ser apagado.
- **O código das peças mora na skill, e o estúdio recebe uma cópia instalada.** Isso mantém a skill versionada e o estudo livre de binários.

## 8. Como funciona (o que foi decidido)

1. **O roteiro.** O Opus escreve o roteiro como hoje, com tema, cenas do catálogo e, se preciso, cenas livres. O `validate` confere tudo, inclusive se cada cena livre aponta para um arquivo existente.
2. **Conferir o código.** Todo código e toda saída do roteiro são rodados antes, como hoje.
3. **A voz.** O `speak` gera a fala de cada passo, com Piper ou com a nuvem mediante consentimento.
4. **Os quadros soltos.** Antes do render longo, o diretor tira quadros soltos das cenas novas ou livres e os confere.
5. **O render.**
   - O `render` escolhe o Remotion quando ele está instalado no estúdio (ou quando a opção pede).
   - Ele monta a linha do tempo pela duração das falas e entrega ao Remotion o roteiro, os tempos e o áudio.
   - O Remotion desenha 1920×1080 a 30 fps, e o `.srt` entra como faixa.
6. **A conferência.** O diretor monta a folha de quadros do vídeo pronto e roda o `check` da fala, como hoje.
7. **O registro.** O `media-index.json` recebe a entrada como hoje, anotando que o renderizador foi o Remotion.

**Cena livre:**

- é um componente pequeno, só daquela cena, guardado na pasta de mídia da aula, ao lado do roteiro;
- recebe o passo atual e o progresso do passo, para sincronizar com a fala;
- só usa as peças de estilo da skill;
- não acessa rede nem arquivos;
- se falhar ao montar ou desenhar, o comando diz qual cena falhou e para antes do render longo.

## 9. Chamadas do tutor depois da revisão

A leitura de um revisor levantou estes pontos. Nenhum muda o que o aluno pediu, então o tutor decidiu. O aluno pode corrigir qualquer um.

1. **Pillow com cenas novas.**
   - A reserva em Pillow desenha só os sete tipos antigos.
   - Um roteiro com tipo novo ou com cena livre é recusado pelo `render` com o Pillow, numa mensagem clara: "esta cena precisa do Remotion".
   - O `validate` não depende do renderizador.
2. **Sincronia dentro da fala.**
   - O passo continua sendo a unidade de tempo, com uma fala por passo e a pausa entre passos de hoje.
   - Para algo surgir no meio de uma frase, como no teste, uma cena pode marcar pontos dentro do passo. O tempo de cada ponto sai da posição do texto na fala, pela fração de caracteres, como a cena `ide` já faz com a digitação.
   - Alinhar por palavra com o reconhecedor de fala (`faster-whisper`) fica para depois, se a fração de caracteres não bastar.
3. **Validade da cena livre.**
   - A cena livre guarda a versão da skill em que foi escrita.
   - Ela tem garantia de renderizar com essa versão.
   - Depois de uma mudança nas peças de estilo, o `validate` avisa que a cena foi escrita para outra versão. As peças de estilo não viram uma interface pública com promessa de compatibilidade.

## 10. O que fica para o construtor

- Nomes, campos e validação dos tipos de cena novos, e da cena livre.
- Onde fica o projeto Remotion na skill e como ele chega ao estúdio (cópia a cada render, comando de instalação ou outro jeito). Requisito: o aluno não precisa mexer no Node à mão a cada aula.
- Como o Python entrega os dados e o áudio ao Remotion, e como a cena livre entra no pacote.
- Se o desenho trabalha nativo em 1920×1080 ou em 1280×720 ampliado 1,5 vez, como no teste. Requisito: texto e formas nítidos.
- Como guardar a fonte Geist Mono localmente.
- Como o `render` escolhe entre Remotion e Pillow (opção, detecção ou os dois).
- A estratégia de testes, inclusive se a checagem de tipos do TypeScript entra no CI.
- Ajustes de desempenho do render, como a concorrência.
