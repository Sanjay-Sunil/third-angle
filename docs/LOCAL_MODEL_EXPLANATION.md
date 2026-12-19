# Why the open-weight model fails: behaviour + layers

Model: Qwen3.5-4B, 4-bit, run in-process from Hugging Face weights (same weights as the layer traces).

## Stages 1 and 3: blank gate and causal fix

| Family | Real image | Blank image | Picture used? (gate, 5-pt drop) | True intermediate as text, no image |
| --- | --- | --- | --- | --- |
| boltcircle | 0/20 | 0/20 | no | 10/10 |
| impossible | 12/20 | 12/20 | no | - |
| routing | 0/20 | 2/20 | no | - |
| scale | 3/20 | 5/20 | no | 10/10 |
| spot | 12/20 | 10/20 | yes | - |

## Stage 2: which step breaks (decompose, graded against the generator's own values)

- **boltcircle** (10 items): perception:q1+q2+q3+q4 6, unparsed 4
- **scale** (10 items): perception:ratio 6, unparsed 2, correct 2

## Stage 4: layer evidence (32 layers, logit lens)

| Family | Items | Right | Wrong where the right token was on top at some layer | Median lock-in layer of wrong answers |
| --- | --- | --- | --- | --- |
| boltcircle | 20 | 0 | 0 of 20 | 32 |
| impossible | 20 | 10 | 9 of 10 | 28 |
| scale | 20 | 3 | 4 of 17 | 30 |
| spot | 20 | 9 | 2 of 11 | 27 |
