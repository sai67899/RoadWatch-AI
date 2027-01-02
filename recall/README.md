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

Use a unique clip name for each replay or parameter set. Summaries cover reacquisitions and IDs missing on resumption after exact skips. No boxes or images are indexed. Repeating the same import skips identical summaries within the first 10,000 records. Use a fresh --db directory to isolate an experiment. Run one command at a time.

Mem0 stores plain text and Qdrant vectors under ~/.roadwatch-recall by default. This small offline demo uses hashed word features and disables LLM extraction. Use exact labels like person. Synonyms may be missed. Optional spaCy and BM25 warnings are expected. No API key is needed.

## Compare a past gap with a new replay

Follow the [matched replay commands and frame evidence](../BLUR.md). The example IDs below refer to the [Intel source clip](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) starting at frame zero.

| Historical clip ID | Recorded evidence | Candidate |
|---|---|---|
| example | [Person missing at 30, back at 31](../example/events.jsonl#L30-L32) | [Mirror restores 30](../MIRROR.md) |
| blur | [Simulated blur, missing 30–31, back at 32](../BLUR.md) | [Person crops restore 31](../media/blur-after.jpg) |

Previously a bicycle query matched a person solely through shared words and numbers. Search now scans up to 10,000 local Mem0 summaries for all query words. Numeric terms must fall inside the missing interval. Track numbers and return frames do not count. Use `--clip` for an exact historical ID. Both regular and motion-based reacquisitions are indexed. Keep IDs anonymous and use letters, digits, hyphens or underscores.

With `--compare FILE`, supply the historical clip ID and a candidate log from the same source with identical frame numbering. Without input fingerprints the tool warns that alignment is unverified. It lists same-class tracks and scores, distinguishing absent detections from unavailable frames. Track IDs can differ across runs. No new log or database is committed. Recall never feeds the tracker.

### Check that the replay inputs match

See [bridge, source frame 30](../BRIDGE.md) for a matched run and an intentional mismatch. Use `--fingerprint` in both RoadWatch runs. Each log row records a cumulative SHA-256 digest of dimensions, reported frame rate and decoded BGR pixels from frame zero, before image corrections and annotations. Mem0 stores the return-frame digest in the local gap summary. Comparing a fingerprinted gap requires a matching digest on that frame. A missing or different digest stops the comparison. Use a fresh clip ID when upgrading old logs.

This check assumes intact logs. It cannot verify later frames, individual timestamps or object identity. Decoder or frame-rate differences can reject otherwise similar clips. The new field is optional and adds CPU work. Keep the logs and database local.

### Did one track span the gap?

[Check a weak continuation against a mirror retry](../STRENGTH.md). The comparison names each `continued_low` frame backing a continuous candidate ID. Scores alone cannot tell which tracker rule accepted the match.

Add `--context` to `--compare` for a [matched shadow example with source frames](../SHADOW.md). The report examines one frame before and after the historical gap as well as every frame inside. One detection of the requested class with the same candidate ID throughout is continuous. Missing detections or ID changes interrupt it, multiple detections make it ambiguous and missing log rows leave it unavailable. The same number across different runs does not establish identity. Even a continuous ID can switch people.

### Which gaps contained repeated images?

Use [held, source frames 30–32](../HELD.md) to reproduce a skipped observation search. With `--skip-exact-repeats`, reacquisition summaries list the skipped frame numbers inside each gap. Query `person skipped 31` to require frame 31 itself to have been skipped. Use `person missing 31` for any gap including that frame. Use `person unlinked 31` to find a prior ID missing when observations resume, or `person reacquired 31` for returning IDs. [Compare two holds across restarts](../LONG_HOLD.md). Older logs lack unlinked events.

When a comparison window includes a repeat or a stale warning, `--context` reports that fresh continuity is unverified even if the ID stays constant. A skipped observation is distinct from an empty detector result. Old logs without repeat fields cannot support this check.

## Review a visible track when only the clock changes

[Replay the frame 30 example](../CLOCK_HOLD.md). Use exact `--repeat-ignore X Y W H` with `--fingerprint` in the tracker. Add `--include-overlay` when indexing to store one review record per detection on frames where only the rectangle changed. Query `person overlay 30` to retrieve that frame. These records require the word `overlay` and stay out of ordinary gap searches. Use a separate database for long clips to stay within the 10,000-record search limit.
