# CTBCopilot — Assistente de IA para infrações de trânsito

[Read in English](README.md)

> **Nota de tradução.** Esta versão em português do Brasil foi traduzida do original em inglês com auxílio de IA.

`RAG · Embeddings · Busca vetorial`

Assistente de IA que ajuda agentes de trânsito brasileiros a identificar possíveis infrações com base no Código de Trânsito Brasileiro (CTB) e no Manual Brasileiro de Fiscalização de Trânsito (MBFT).

## O que faz

- Recebe uma descrição de uma situação de trânsito em linguagem natural.
- Busca artigos do CTB e fichas do MBFT por meio de RAG (geração aumentada por recuperação).
- Identifica possíveis infrações, dispositivos legais e códigos de enquadramento.
- Explica o raciocínio e cita as fontes consultadas.
- Pede esclarecimentos quando falta uma informação essencial.
- Sinaliza quando as informações disponíveis são insuficientes para sugerir um enquadramento.

O projeto usa processamento de documentos, embeddings, busca vetorial em memória, busca semântica, busca híbrida, elaboração de prompts para modelos de linguagem, respostas estruturadas e citação de fontes.

## Início rápido

### Buscar no corpus local

Instale o Git, o Python 3.12 ou superior e o `uv`. Clone o repositório e execute a busca a partir da pasta criada.

```bash
git clone https://github.com/D-R-C-J/ctb-copilot.git
cd ctb-copilot
uv sync
uv run ctb-copilot search "passageiro sem capacete" --method lexical
```

A busca exibe os trechos em ordem de relevância, com seus identificadores e as referências para encontrá-los nas fontes. Depois de instalar as dependências, a busca lexical funciona offline e dispensa uma chave do Gemini e um modelo de embeddings.

### Obter uma avaliação com citações

Defina `GEMINI_API_KEY` e `GEMINI_MODEL_NAME` no ambiente ou em um arquivo `.env` na raiz do repositório. Use sua chave de API do Gemini e configure o modelo como `gemini-3.5-flash-lite` para usar a mesma configuração local do projeto. O comando `ask` chama a API do Gemini. A primeira busca semântica pode baixar o modelo de embeddings `intfloat/multilingual-e5-small`.

```bash
uv run ctb-copilot ask "A moto seguia pela avenida. Quem pilotava estava de capacete, mas a pessoa na garupa estava com a cabeça descoberta."
```

O resultado esperado para esse caso de desenvolvimento é um enquadramento sugerido com citações ao art. 244, inciso II, do CTB e à ficha 704-81 do MBFT. Experimente a observação mais curta para ver como o assistente lida com uma informação ausente.

```bash
uv run ctb-copilot ask "Pessoa sem capacete em uma moto passando pela rua."
```

A resposta esperada pergunta se a pessoa sem capacete era quem conduzia a moto ou estava na garupa.

## Demonstração

Estes trechos vieram de uma execução da avaliação com o conjunto de desenvolvimento. As referências aparecem em uma lista para facilitar a leitura.

### Passageiro sem capacete

**Observação**

> A moto seguia pela avenida. Quem pilotava estava de capacete, mas a pessoa na garupa estava com a cabeça descoberta.

**Enquadramento sugerido**

> O condutor pilotava a motocicleta com capacete, mas a pessoa na garupa (passageiro) estava com a cabeça descoberta, o que se enquadra em levar passageiro sem o capacete exigido.

**Fontes citadas**

- CTB, Lei nº 9.503/1997, art. 244, inciso II (`ctb-244-ii`)
- MBFT, ficha 704-81, Tipificação Resumida e Amparo Legal (`mbft-704-81`)

### Dúvida sobre quem estava sem capacete

**Observação**

> Pessoa sem capacete em uma moto passando pela rua.

**Pergunta do assistente**

> A pessoa sem capacete na moto era o condutor ou o passageiro?

## Avaliação

O avaliador compara os trechos recuperados e a resposta do Gemini com o gabarito de cenários fictícios de trânsito. O conjunto `dev` serve para ajustar o sistema. O conjunto `holdout` fica reservado para verificar a configuração escolhida em outros casos.

Com o Gemini configurado conforme a seção de início rápido, execute a avaliação do conjunto `holdout` na raiz do repositório.

```bash
uv run python -m ctb_copilot.evaluate --split holdout
```

O avaliador usa busca semântica com limite de cinco trechos. Para repetir a avaliação, a configuração local usa `GEMINI_MODEL_NAME=gemini-3.5-flash-lite` e o [prompt em `gemini.py`](src/ctb_copilot/gemini.py), cuja última alteração foi na revisão `bf2986a`. O resultado salvo da avaliação do `holdout` não registrou o nome do modelo nem a revisão do prompt.

| Métrica | Dev | Holdout |
|---|---:|---:|
| Tipo de resposta correto | 4/4 | 4/4 |
| Recuperação dos dois trechos esperados | 3/3 | 2/2 |
| Dispositivo correto do CTB | 3/3 | 2/2 |
| Ficha correta do MBFT | 3/3 | 2/2 |

As três últimas linhas contam apenas os casos com enquadramento esperado. Nos outros dois casos do `holdout`, o assistente perguntou se a motoneta estava em circulação ou estacionada e explicou que o corpus não tinha trechos que tratassem do avanço de sinal vermelho. A revisão dessas respostas permite conferir se a pergunta busca o fato que falta e se a explicação aponta a lacuna no corpus.

### Exemplo comentado

No `case-006`, um mototaxista levava um passageiro enquanto uma jaqueta fechada cobria completamente seu colete de segurança. A busca colocou `ctb-244-i` em quarto lugar e `mbft-703-03` em quinto. O trecho da ficha trata do colete de segurança encoberto durante o transporte remunerado. O Gemini relacionou esse fato aos dois trechos e citou ambos. Com um limite de três resultados, os dois trechos teriam ficado fora do material enviado ao modelo.

O conjunto `holdout` tem quatro casos e usa um corpus pequeno. Um deles, `case-005`, é muito parecido com o exemplo do capacete no cotovelo que já consta no trecho do MBFT. Isso limita o que a avaliação revela sobre a busca com descrições formuladas de outras maneiras.

## Escopo do MVP

O assistente busca em sete trechos selecionados que tratam de uso de capacete, colete de segurança no transporte remunerado e proteção ocular. Cada enquadramento sugerido cita um dispositivo do CTB e uma ficha do MBFT. A decisão sobre a autuação cabe ao agente de trânsito.

O [diário de desenvolvimento](DEVELOPMENT_LOG.pt-BR.md) descreve os experimentos de busca, as decisões tomadas durante a depuração e os aprendizados do projeto.

## Trabalhos futuros

- Adicionar armazenamento persistente de vetores.
- Identificar as penalidades e medidas administrativas aplicáveis.
- Verificar automaticamente se há novas versões do CTB e do MBFT.
- Tratar múltiplas infrações em uma única observação (infrações concorrentes e concomitantes).
- Usar o CTB e o MBFT para explicar quando os enquadramentos podem coexistir e quando um prevalece sobre o outro. Começar pelos incisos I e II do art. 244, incluindo um cenário em que tanto o condutor quanto o passageiro estejam sem capacete.
