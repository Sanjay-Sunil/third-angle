# Local open-weight models: is the picture used? (matched blank control)

20 random v4 items per family, same prompt, real picture vs a white picture, greedy decoding, 4-bit weights, run in-process from Hugging Face weights.
Cell = correct/answered, real picture | blank picture. A family counts as 'picture used' only if real beats blank by at least 5 points (the project's blank gate).

| Family | Qwen3.5-4B | Qwen3.5-2B |
| --- | --- | --- |
| boltcircle | 0/20 │ 0/20 | 0/20 │ 0/20 |
| impossible | 12/20 │ 12/20 | 12/20 │ 12/20 |
| routing | 0/20 │ 2/20 | 0/20 │ 1/20 |
| scale | 3/20 │ 5/20 | 3/20 │ 3/20 |
| spot | 12/20 │ 10/20 **used** | 9/20 │ 9/20 |

Picture used on: Qwen3.5-4B: spot; Qwen3.5-2B: none

Errored calls: Qwen3.5-4B 0, Qwen3.5-2B 0

Caveats: 20 items per family means each cell moves 5 points per item; a 'most common answer' guess already scores well on impossible and spot, so compare against that baseline before reading a score as skill.

Gemma-4-E2B was not run: its 4.4 GiB per-layer embedding table does not fit beside the model on the 6 GB laptop GPU, and offloading it to the CPU failed with a device-placement error. The 9B and Gemma are candidates for a Kaggle (16 GB) run.
