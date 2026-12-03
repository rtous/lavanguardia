"""One tiny neutral call per model, logged, to see whether credit is available."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from probe import ask, ask_openai
for m in sys.argv[1:]:
    t, r = (ask_openai if m.startswith("gpt") else ask)("credit_check", m, "Reply with the word OK.", max_tokens=16)
    print(m, r["stop_reason"], repr(t)[:60], str(r["response"])[:300] if not t else "")
