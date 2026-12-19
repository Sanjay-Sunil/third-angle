# Where to intervene: what layer inspection says about fixing bolt-circle counting

Model: Qwen3.5-4B (4-bit, laptop RTX 4050). Task: bolt circle level 1 (61-89 holes). 20 Dec 2026 draft; evidence, not proof.

## Bottom line
The count is not lost at the picture. Information about the count is present in the picture tokens from the first layer and is still
readable at the answer position in the last layer, but the model's own answer does not use it. The place to change is the
**readout in the later layers**, not the image resolution and (on this evidence) not the vision encoder.
This ranks where to try a fix first. It is not yet shown that editing those layers works: that is the Kaggle fine-tune (test 4).

## What we tested
| # | Test | Result | What it means |
| --- | --- | --- | --- |
| 1 | Higher image resolution (700 vs 1,200 image tokens, 20 bolt-circle items) | 0/20 both; average miss 38.5 vs 37.4 holes; most common answer still "48" | Resolution is not the bottleneck. Rules out the cheapest fix. |
| 2 | Linear probe: can the true count be read from hidden states? (300 train / 100 val drawings, seeds 5001/5002, no test items) | **Picture tokens, layer 0: average error 0.2 holes (94% exact).** **Answer position: error about 1.3 holes at every layer to the output** (R^2 0.95), vs 7.1 for guessing the mean | A count-like signal reaches the LLM and survives to the final layer. |
| 2c | Controls | Shuffled labels: error 7.1-7.6 (no better than guessing). **One number, total ink, predicts the count with error 0.16** | The probe is real, but see the caveat below. |
| 3 | Activation patching: swap one drawing's hidden states into another's run (24 pairs, 18 where the model's clean first digit differs) | Swapping the **picture-token** states makes the answer the other drawing's answer **94-100% at layers 1-9, 50% at layer 21, 33% at layer 29, 0% at layer 32**. Swapping the **answer position** does nothing before layer ~13 and only takes over at the end (89% at layer 32) | The picture steers the answer in the early and middle layers; the answer is assembled at the last position in the late layers. |
| 4 | LoRA fine-tune, then re-trace and compare weight change per layer | **Not run** (needs Kaggle) | The only test that shows a change works. |

Figures: `docs/results/layers/fig_probe.png`, `fig_patch.png`. Data: `runs/probe/`.

## Reading the results together
- Test 1 and the probe say the picture is not too blurry and the information gets in.
- Test 3 says the model does react to the picture: the first digit it picks changes when the picture's states are swapped. Its digit is
  still wrong every time (0/20 clean runs had the true tens digit; it only ever says "4" or "6").
- The probe says a count-like signal is still sitting in the answer-position state at layer 32 (error 1.3 holes) while the model's own
  answer misses by about 38. So the signal is there and the output does not read it.

## Candidate changes, in the order to try them
1. **Fine-tune the later layers (roughly 20-32) with count-supervised data**, then re-run these traces. Strongest candidate:
   the signal is present and the late layers are where the answer is assembled. Compare against LoRA on all layers.
2. **Train a small readout on the answer-position state** (a linear head). The probe is a proof of concept: it already recovers the count
   to about 1.3 holes (25-33% exact). A head trained for exact digits would test whether the readout is the only missing piece.
3. Vision-encoder changes: lowest priority. Nothing here points at it.
Not tested: activation steering, attention-head edits.

## Limits (say these out loud)
- **Confound:** in level 1 every hole is the same size, so the count is proportional to total ink. One ink number predicts it with error 0.16.
  The picture-token probe therefore shows the amount of "hole ink" arrives, not that the model counts holes one by one.
  Fix: probe on drawings where hole size varies, and on levels 2-4.
- One model (4B), one level, 4-bit weights, 24 patching pairs, 300/100 probe drawings. The probe is not the model's own behaviour.
- The probe and patching show correlation and sufficiency in a pair swap, not that these layers are the only place to edit.
- Earlier result still stands: the answer is the same with a blank picture on 4 of 5 families. Test 3 adds that the picture does change *which wrong answer* it picks.
