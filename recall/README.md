# Find a tracking gap from a previous replay

From the repository root, use a separate Python 3.12 environment. The tracker needs no changes.

```sh
python3 -m venv ~/.venvs/roadwatch-recall
source ~/.venvs/roadwatch-recall/bin/activate
python -m pip install -r recall/requirements.txt
python recall/gaps.py --index example/events.jsonl --clip example
python recall/gaps.py --query 'person missing 30'
python -m unittest discover -s recall
```

The example returns person track 1, missing at frame 30 and reacquired at 31. [Review the frame comparison](../MIRROR.md). A gap alone cannot establish why a detection disappeared.

Use a unique clip name for each replay or parameter set. Only reacquired tracks yield summaries. No boxes or images are indexed. Repeating the same import skips identical summaries within the first 10,000 records. Use a fresh --db directory to isolate an experiment. Run one command at a time.

Mem0 stores plain text and Qdrant vectors under ~/.roadwatch-recall by default. This small offline demo uses hashed word features and disables LLM extraction. Use exact labels like person. Synonyms may be missed. Optional spaCy and BM25 warnings are expected. No API key is needed.
