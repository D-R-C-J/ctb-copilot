# CTBCopilot — AI Traffic Infraction Assistant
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
Technical skills: Document processing, embeddings, vector databases, semantic search, hybrid retrieval, LLM prompting, structured outputs, and source attribution.
---
## Evaluation

The evaluator compares the retrieved evidence and Gemini's assessment with the answer key for fictional traffic scenarios. The `dev` split is for tuning. The `holdout` split is reserved for checking the chosen configuration on separate cases.

From the repository root, set `GEMINI_API_KEY` and `GEMINI_MODEL_NAME` in your environment or in a local `.env`, then run:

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

The last three rows count only cases with an expected classification. In the other two holdout cases, the assistant correctly asked clarification question regarding who was driving and explained that the corpus lacked evidence for the red-light scenario. Reviewing those responses checks whether the question targets the missing fact and whether the explanation identifies the gap in the corpus.

### Worked example

In `case-006`, a motorcycle taxi driver carried a passenger while a closed jacket completely covered the driver's safety vest. Retrieval placed `ctb-244-i` fourth and `mbft-703-03` fifth. The ficha excerpt describes a covered safety vest during paid transport, so Gemini connected that fact to the two passages and cited both. A limit of 3 would have left both passages out of the evidence for this case.

The holdout has four cases and covers a small corpus. One case, `case-005`, closely mirrors the helmet-on-the-elbow example in its MBFT passage, which limits what this run tells us about retrieval on unfamiliar phrasing.
---
## MVP:
- Use a limited collection of verified infractions rather than the entire CTB and MBFT. It should remain a decision-support tool, not an automated enforcement authority.
---
## Future work:
- Identify applicable penalties and administrative measures.
