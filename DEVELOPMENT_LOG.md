# Personal Development Log

[Leia em português do Brasil](DEVELOPMENT_LOG.pt-BR.md)

## Intro

The idea to make this project came with the possibility of implementing it in my Memop project. I had to check some documentations and read about RAG and its utilities. Learned the approach of sizing down the corpus with a local model and then sending it to a Gemini model for UX responses.

To begin the whole project I had to start small, with one concrete question: If someone on a moving motorcycle has no helmet, what would you need to know before suggesting an infraction? That question was turned into a structured corpus and I compared four ways to retrieve evidence - lexical, semantic, hybrid and linked. Then I taught Gemini when to ask for more detail and built an evaluator that checks where the system succeeds or fails.

## Project Setup

- I've started the Python project using uv package manager.
- Gemini was chosen because of its free tier.
- Setup AGENTS.md to serve as a personal tutor to help me look things up and direct me to source informations.
- ROADMAP.md was also set so I don't go off trail.
- Chose the MBFT (Manual Brasileiro de Fiscalização de Trânsito - a Manual with guidelines for infractions) ficha and CTB (Código de Trânsito Brasileiro - the traffic law) provisions for the dev cases and saved as jsonl.
- Thought about adding automatic checking on new CTB and MBFT versions but ended up leaving to post-MVP.

## Data
- ```passages.jsonl``` is the main source of truth and was grown from two to seven passages: three CTB provisions and four MBFT fichas covering driver and passenger helmets, safety vests in paid transport and eye protection.
- ```dev.jsonl``` and ```holdout.jsonl``` had four fictional cases each. dev.jsonl is used for tuning and holdout for the trial by fire. These files contain observations and answer keys for the evaluator to use to grade it.
- ```corpus.py``` is used to load the passages, reading one JSON object per line, running quality checks. So the passages must adhere to required fields, document types, rejecting duplicate IDs and validating MBFT links to CTB.
- ```__init__.py``` loads the packaged corpus and call the CLI.

## The four retrieval experiments

Before adding Gemini I had to see for myself which retrieval method found the expected evidence most often:
- Lexical - Due to the nature of the project, dealing with law provisions, it ended up being very limited. It struggled when an observation and a relevant passage used different words.
- Semantic - Using intfloat/multilingual-e5-small to turn passages and queries into vectors. Stored passage vectors by ID in a python dict and ranked them.
- Linked - Links first semantic hit from CTB provision to exactly one ficha. Some CTB provision may have more than one ficha so it couldn't resolve every case.
- Hybrid - Combining lexical and semantic positions by adding 1 / positions to each passage's score.

On the three answerable dev cases, lexical, semantic and hybrid each retrieved the full expected result pair in 1/3 cases at a limit of 3. Linked reached 2/3 in top three. At a limit of 5, semantic reached 3/3 while lexical and hybrid reached 2/3. So semantic with a limit of 5 was the chosen method. Although the CLI still lets the user choose all four methods and the limit. Vector is still stored in memory.

I gotta say, at first I thought I’d ask Gemini to choose between lexical and semantic search. Once I could run both methods on the same cases, I realized I could make that decision using the results I measured. Semantic search with a limit of five gave Gemini both expected passages in all three answerable dev cases. That gave me a simple default. The search step chooses which passages Gemini sees, and Gemini uses those passages to explain a possible classification or ask for a missing fact.

## Adding Gemini
- ```gemini.py``` sends the observation, retrieved passage IDs and text to Gemini. Asks for a PTBR response and parses structured JSON. After some fine tuning in the prompt, the final run matched the expected outcome on all four dev cases and all four holdout cases. I also noticed the dev cases and holdout cases used between 750 and 970 total tokens per case.
- ```assessment.py``` has a validate_citations that checks whether the IDs Gemini cited were among the IDs it received. **I learned that an ID check can catch an invented or unsupplied reference.** A good way to limit AI wrong answers.
- Had to change the response schema until Gemini stopped asking follow-up questions while also returning CTB ID (as if it didn't need to ask for clarifications).

## Tests and the evaluator
- Added offline tests using pytest that covered all the modules. 
- ```evaluate.py``` 
    - score_retrieval - Did the expected evidence reach Gemini?
    - score_assessment - Did Gemini return the expected outcome and select the right article and ficha?
    - evaluate_case - runs ask once, then grades both parts using the same result. 
    - batch_summary - counts successes and eligible cases. 'None' means the metric doesn't apply.

## Results

| Metric | Dev | Holdout |
|---|---:|---:|
| Correct outcome | 4/4 | 4/4 |
| Both expected passages reached Gemini | 3/3 | 2/2 |
| Correct CTB provision | 3/3 | 2/2 |
| Correct MBFT ficha | 3/3 | 2/2 |

My holdout had four cases, and one closely matched the helmet-on-the-elbow example in the corpus, so I’d need more varied scenarios to see how well retrieval handles unfamiliar wording.

## What I learned about limiting AI errors
- **Give the model evidence and check what it cites** - I sent Gemini a short list of passages with stable IDs. When it proposed a classification, Python checked both cited IDs against that list. That catches a made-up ID or a citation to a passage Gemini never received. 
- **Give each outcome its own response shape** - Gemini once asked the right follow-up question and also returned a CTB ID. My CLI crashed because it expected the ID to be empty. I moved to three response shapes: a candidate with citations, a question asking for a missing fact, and an explanation of insufficient evidence. That made it clearer which fields the CLI should read for each outcome.
- **Distinguish a missing fact from missing evidence** - When the observation said a person on a motorcycle had no helmet, the useful question was whether that person was driving or riding as a passenger. In the red-light case, the observation was clear and my collection lacked a relevant passage. Those situations call for different responses. The first needs a question. The second needs an explanation of the coverage gap.
- **Check retrieval and generation separately** - The correct ficha ranked fifth in both answerable holdout cases. With a limit of three, Gemini would never have seen either ficha. When a result is wrong, my first debugging question is now “Did the model receive the right evidence?” If it did, I can look at how it used that evidence. If it didn’t, I can inspect the ranking before changing the prompt.
- **Write down what I still want to verify** - My citation check confirms that each ID was supplied. A future check could confirm that the selected ficha also points to the selected CTB provision. I’d still review whether the explanation follows from the observation and those sources. Even a correctly linked pair can be applied to the wrong facts.
