from ctb_copilot import run_cli, load_passages
import pathlib
import json
import argparse

## Tells wheter Gemieni chose the right classification
def score_assessment(expected_case, actual_assessment):
    score_record ={
        "case_id": expected_case["id"],
        "outcome_match": expected_case["expected_outcome"] == actual_assessment["outcome"],
        "ctb_match": None,
        "mbft_match": None,
    }

    if expected_case["expected_outcome"] == "candidate":
        score_record["ctb_match"] = False
        score_record["mbft_match"] = False

        if actual_assessment["outcome"] == "candidate":
            expected_ids = expected_case["expected_passage_ids"]
            score_record["ctb_match"] = actual_assessment["ctb_passage_id"] == expected_ids[0]
            score_record["mbft_match"] = actual_assessment["mbft_passage_id"] == expected_ids[1]
    return score_record

## Uses expected case and passage IDs sent to Gemini
## Tells whether Gemini saw the right evidence
def score_retrieval(expected_case, retrieved_ids):
    if expected_case["expected_outcome"] != "candidate":
        return {
            "case_id": expected_case["id"],
            "ctb_retrieved": None,
            "mbft_retrieved": None,
            "both_retrieved": None
        }
    expected_ids = expected_case["expected_passage_ids"]
    retrieved_set = set(retrieved_ids)
    ctb_match = expected_ids[0] in retrieved_set
    mbft_match = expected_ids[1] in retrieved_set

    return {
        "case_id": expected_case["id"],
        "ctb_retrieved": ctb_match,
        "mbft_retrieved": mbft_match,
        "both_retrieved": ctb_match and mbft_match,
    }

# Takes the corpus and one case from dev.jsonl and returns a dict
## Runs both evaluations of the case returning case id, assessment, retrieval and assessment scores.
def evaluate_case(corpus: list[dict], case: dict) -> dict:
    assessment = run_cli(corpus, ["ask", case["observation"], "--method", "semantic", "--limit", "5"])
    sc_retrieval = score_retrieval(case, assessment["retrieved_ids"])
    sc_assessment = score_assessment(case, assessment)
    return {
        "id": case["id"],
        "actual_assessment": assessment,
        "score_retrieval": sc_retrieval,
        "score_assessment": sc_assessment,
    }

# Takes the list of case-result dictionaries from evaluate_case and return counts for each metric
## Returns one dict with a success count and a total for each metric.
def batch_summary(results: list[dict]) -> dict[str, dict]:
    ## small helper to reuse code - returns correct and total as tuple
    def scoring(outer:str, inner:str) -> tuple[int, int]:
        correct: int = 0
        total: int = 0
        for result in results:
            assessment = result[outer]
            score = assessment[inner]
            if score is None:
                continue
            total += 1
            if score is True:
                correct += 1
        return (correct, total)
    
    outcome_score = scoring("score_assessment", "outcome_match")
    outcome_match = {"correct": outcome_score[0], "total": outcome_score[1]}

    both_retrieved_score = scoring("score_retrieval", "both_retrieved")
    both_retrieved = {"correct": both_retrieved_score[0], "total": both_retrieved_score[1]}

    ctb_match_score = scoring("score_assessment", "ctb_match")
    ctb_match = {"correct": ctb_match_score[0], "total": ctb_match_score[1]}

    mbft_match_score = scoring("score_assessment", "mbft_match")
    mbft_match = {"correct": mbft_match_score[0], "total": mbft_match_score[1]}

    return {
        "outcome_match": outcome_match,
        "both_retrieved": both_retrieved,
        "ctb_match": ctb_match,
        "mbft_match": mbft_match,
    }

# Evaluator runner
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ctb-copilot-eval",
        description="Run batch evaluation on dev or holdout cases.",
    )
    parser.add_argument(
        "--split",
        type=str,
        choices=["dev", "holdout"],
        default="dev",
        help="Dataset split to evaluate: dev or holdout (default: dev).",
    )
    return parser.parse_args(argv)

def main(argv: list[str] | None = None):
    args = parse_args(argv)
    print("Running evaluate_case")

    base_dir = pathlib.Path(__file__).parent / "data" 

    path = base_dir / "passages.jsonl"
    passages = load_passages(path)

    cases_path = base_dir / "cases" / f"{args.split}.jsonl"
    cases: list[dict] = []
    with open(cases_path, "r", encoding="utf-8") as f:
        for line in f.readlines():
            json_line = json.loads(line)
            if json_line["id"] not in [p["id"] for p in cases]:
                cases.append(json_line)
            else:
                raise ValueError(f"Duplicate passage ID found: {json_line['id']}")

    eval_list = []
    for case in cases:
        run_eval = evaluate_case(passages, case)
        eval_list.append(run_eval)
        print("\n")
        print(run_eval)
        print("============================\n")
    summary = batch_summary(eval_list)
    print(f"Split: {args.split}")
    print(summary)


if __name__ == "__main__":
    main()