# Who judges the judge? We give it answers whose quality we already know. A good
# judge gives the right one a high score and the wrong and vague ones a low one.
# Run it with: uv run python -m evals.judge_check
from evals.evaluators import llm_judge
from evals.run_evals import load_dataset

ANSWERS = {
    "right": "The API endpoint is https://api.example.com/v1",
    "wrong": "The API endpoint is https://api.other.com/v2",
    "vague": "I read the file. It has an endpoint.",
}

case = load_dataset("agent_multiturn")[0]
result = case["data"]["mock_tools"]["read_file"]

for name, text in ANSWERS.items():
    print(f"{name}: {text!r}", flush=True)
    output = {
        "text": text,
        "tool_names": ["read_file"],
        "tool_results": [{"name": "read_file", "result": result}],
    }
    llm_judge(output, case["target"])
