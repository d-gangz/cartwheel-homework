"""EXPLORATORY (not the submitted judge): run the frozen v1 prompt with gpt-6-luna on dev and test.

Works on a temporary copy of the HW5 state, so analysis/state_hw5 is never changed. Before a run:
    mkdir -p /tmp/hw5_luna && cp -R analysis/state_hw5 /tmp/hw5_luna/
Then (paid, about $0.08 reported by DocETL; 80 traces):
    uv run python notes/hw5/run_luna_exploratory.py
gpt-6-luna rejects tool calls on /v1/chat/completions here, so the LiteLLM id routes it through
the Responses API: openai/responses/gpt-6-luna. Result: /tmp/hw5_luna/result.json; the saved copy
is notes/hw5/exploratory_gpt-6-luna_v1.json.
"""
import os, json, sys
from pathlib import Path
REPO = Path("/Users/gang/courses/cartwheel-homework")
STATE = Path("/tmp/hw5_luna/state_hw5")
os.environ["CARTWHEEL_ANALYSIS_STATE"] = str(STATE)
os.environ["CARTWHEEL_JUDGE_TRACE_SOURCE"] = str(STATE / "hw5_trace_inputs.json")
sys.path.insert(0, str(REPO))
from dotenv import load_dotenv
load_dotenv(REPO / ".env")
from analysis.helpers import register_judge, run_judge, judge_alignment, freeze_judge
prompt = (REPO / "analysis/prompts/uninformative_response-v1.txt").read_text(encoding="utf-8")
jid = register_judge(mode="uninformative_response", prompt_text=prompt, judge_model="openai/responses/gpt-6-luna")["judge_id"]
print("judge", jid, flush=True)
out = {"judge_id": jid, "judge_model": "gpt-6-luna", "prompt": "analysis/prompts/uninformative_response-v1.txt"}
run_judge(jid, split="dev", batch_size=10)
out["dev"] = judge_alignment(jid, split="dev")
freeze_judge(jid)  # in the temp copy only
run_judge(jid, split="test", batch_size=10)
out["test"] = judge_alignment(jid, split="test")
Path("/tmp/hw5_luna/result.json").write_text(json.dumps(out, indent=2))
for s in ("dev", "test"):
    a = out[s]; print(s, {k: a[k] for k in ("tp","fn","fp","tn","tpr","tnr","tpr_interval","tnr_interval","agreement")})
