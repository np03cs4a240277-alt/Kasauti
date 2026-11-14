import sys

sys.path.insert(0, "src")   # so Python can find the kasauti package

from kasauti.config import load_config
from kasauti.llm_client import ask_llm

config = load_config()
answer = ask_llm("Reply with one short sentence: what is a bug in software?", config)
print(answer)