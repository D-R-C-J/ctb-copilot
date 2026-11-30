# CTBCopilot — AI Traffic Infraction Assistant

[Leia em português do Brasil](README.pt-BR.md)

`RAG · Embeddings · Vector Search`

### It's an AI-powered assistant that helps Brazilian traffic agents identify possible traffic infractions based on the Código de Trânsito Brasileiro (CTB) and Manual Brasileiro de Fiscalização de Trânsito (MBFT)
---
## What it does:
- Accept a natural-language description of a traffic situation.
- Search relevant CTB articles and MBFT infraction records using RAG.
- Identify possible infractions, legal provisions, infraction codes.
- Explain the reasoning and cite the relevant legal sources.
- Ask clarifying questions when essential information is missing.
- Indicate uncertainty instead of inventing legal classifications.

Technical skills: Document processing, embeddings, in-memory vector search, semantic search, hybrid retrieval, LLM prompting, structured outputs, and source attribution.

## Quickstart

### Search the corpus locally

Install Git, Python 3.12 or newer, and `uv`. Clone the repository and run the search from the new directory.

```bash
git clone https://github.com/D-R-C-J/ctb-copilot.git
cd ctb-copilot
uv sync
uv run ctb-copilot search "passageiro sem capacete" --method lexical
```

The search prints ranked passages with their IDs and source locators. Once dependencies are installed, lexical search runs offline without a Gemini key or an embedding model.

### Get a cited assessment

Set `GEMINI_API_KEY` and `GEMINI_MODEL_NAME` in your environment or in a local `.env` file in the repository root. Use your Gemini API key and set the model name to `gemini-3.5-flash-lite` to match the project's local setup. The `ask` command calls the Gemini API. Its first semantic search may download the `intfloat/multilingual-e5-small` embedding model.

```bash
uv run ctb-copilot ask "A moto seguia pela avenida. Quem pilotava estava de capacete, mas a pessoa na garupa estava com a cabeça descoberta."
```

This development case is expected to return a proposed classification with citations to CTB Art. 244, II and MBFT ficha 704-81. Try the shorter observation to see how the assistant handles a missing fact:

```bash
uv run ctb-copilot ask "Pessoa sem capacete em uma moto passando pela rua."
```

The expected response asks whether the person without a helmet was the driver or the passenger.

## Demo

These excerpts are from a development evaluation run. The source locators are shown separately for readability.

### Passenger without a helmet

**Observação**

> A moto seguia pela avenida. Quem pilotava estava de capacete, mas a pessoa na garupa estava com a cabeça descoberta.

**Enquadramento sugerido**

> O condutor pilotava a motocicleta com capacete, mas a pessoa na garupa (passageiro) estava com a cabeça descoberta, o que se enquadra em levar passageiro sem o capacete exigido.

**Fontes citadas**

- CTB, Lei nº 9.503/1997, art. 244, inciso II (`ctb-244-ii`)
- MBFT, ficha 704-81, Tipificação Resumida e Amparo Legal (`mbft-704-81`)

### Unclear who was without a helmet

**Observação**

> Pessoa sem capacete em uma moto passando pela rua.

**Pergunta do assistente**

> A pessoa sem capacete na moto era o condutor ou o passageiro?

---
## Evaluation

The evaluator compares the retrieved evidence and Gemini's assessment with the answer key for fictional traffic scenarios. The `dev` split is for tuning. The `holdout` split is reserved for checking the chosen configuration on separate cases.

With the Gemini settings from the Quickstart, run the holdout evaluation from the repository root:

```bash
uv run python -m ctb_copilot.evaluate --split holdout
```

The evaluator uses semantic retrieval with a limit of 5. For a repeat run, the local setup uses `GEMINI_MODEL_NAME=gemini-3.5-flash-lite` and the [prompt in `gemini.py`](src/ctb_copilot/gemini.py), last changed in revision `bf2986a`. The saved holdout output did not log the model name or prompt revision.

| Metric | Dev | Holdout |
|---|---:|---:|
| Correct outcome | 4/4 | 4/4 |
| Both expected passages retrieved | 3/3 | 2/2 |
| Correct CTB provision | 3/3 | 2/2 |
| Correct MBFT ficha | 3/3 | 2/2 |

The last three rows count only cases with an expected classification. In the other two holdout cases, the assistant asked whether the motoneta was being driven or was parked, and explained that the corpus lacked evidence for the red-light scenario. Reviewing those responses checks whether the question targets the missing fact and whether the explanation identifies the gap in the corpus.

### Worked example

In `case-006`, a motorcycle taxi driver carried a passenger while a closed jacket completely covered the driver's safety vest. Retrieval placed `ctb-244-i` fourth and `mbft-703-03` fifth. The ficha excerpt describes a covered safety vest during paid transport, so Gemini connected that fact to the two passages and cited both. A limit of 3 would have left both passages out of the evidence for this case.

The holdout has four cases and covers a small corpus. One case, `case-005`, closely mirrors the helmet-on-the-elbow example in its MBFT passage, which limits what this run tells us about retrieval on unfamiliar phrasing.
---
## MVP scope

The assistant searches seven curated passages covering helmet use, safety vests in paid transport, and eye protection. Each proposed classification cites one CTB provision and one MBFT ficha. Enforcement decisions remain with the traffic agent.

The [development log](DEVELOPMENT_LOG.md) describes the retrieval experiments, debugging decisions, and lessons from the project.
---
## Future work:
- Add persistent vector storage.
- Identify applicable penalties and administrative measures.
- Add automatic version check for CTB and MBFT.
- Support multiple infractions in a single observation (infrações concorrentes e concomitantes).
- Use the CTB and MBFT to explain when classifications can coexist and when one takes precedence. Start with Art. 244, I and II, including a scenario where both the driver and passenger lack helmets.
