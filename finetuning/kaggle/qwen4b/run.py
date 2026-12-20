"""Third Angle: LoRA fine-tune of Qwen3.5-4B on bolt-circle factory data, then layer study. ONE Kaggle script.

Stages (every line is "[HH:MM:SS][STAGE] message" so `kaggle kernels logs -f` is a live view):
  SETUP    packages, GPU, dataset hash check
  BASE     G0/G1/G2/G6: base model on T2, T4 blank, T1, T3 (chain prompt)
  TRAIN    LoRA (rank 16, alpha 32, lr 1e-4 cosine, effective batch 16), loss on target tokens only
  TUNED    G3: tuned model on T2, T4 blank, T1, T3 (chain), T1, T2 (direct)
  SCORE    G4/G5: success rule S1-S5, outcome label, perception share (diagnose logic)
  LAYERS   7.1 probes at P1..P4 and PT over all layers (base vs tuned, blank control) and 7.2 weight change per layer
Output: /kaggle/working/results/ (scores.json, per_item.jsonl, diagnose.json, probes.json, weight_delta.json, notes.md, *.png)

Frozen: seeds, test sets, target format, prompts, LoRA settings, the success rule (finetuning/success_rule.sha256).
Deviations are written to notes.md automatically (see DEVIATIONS below). Nothing here is run on a laptop.
"""
import glob, hashlib, json, math, os, random, re, shutil, subprocess, sys, time
from pathlib import Path

SMOKE = False          # smoke test: tiny sizes, exercises every stage in ~15 min. Set by the launcher (sed), not by hand.
TRAIN_N = 1000         # TIME BOX: the plan says 3000 (1 epoch). Smaller because there is no time; recorded in notes.md.
MAXNEW = 320           # reply budget for chain mode
WORK = Path("/kaggle/working") if Path("/kaggle/working").exists() else Path("/content")  # Kaggle or Colab
OUT = WORK / "results"; OUT.mkdir(parents=True, exist_ok=True)
T0 = time.time()
DEVIATIONS = []
# ---- RESUME: everything needed to continue lives in STATE (eval results per stage + training checkpoint). Copy it to a new
# session (any account) as /content/resume/state (Colab) or a dataset folder named "state" (Kaggle) and just run this script again.
STATE = WORK / ("state_smoke" if SMOKE else "state"); STATE.mkdir(parents=True, exist_ok=True)
RESUMED = []
for _src in glob.glob("/kaggle/input/**/state", recursive=True) + glob.glob("/content/resume/state"):
    for _f in Path(_src).glob("*"):
        if _f.is_file() and not (STATE / _f.name).exists():
            shutil.copy(_f, STATE / _f.name); RESUMED.append(_f.name)


def log(stage, msg):
    print(f"[{time.strftime('%H:%M:%S')}][{stage}] {msg}", flush=True)


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


# ----------------------------------------------------------------------------------------------- SETUP
log("SETUP", f"start. SMOKE={SMOKE} TRAIN_N={TRAIN_N} MAXNEW={MAXNEW}")
log("RESUME", f"state dir {STATE}; imported {len(RESUMED)} files from a previous session; already present: {sorted(p.name for p in STATE.glob('*'))}")
log("SETUP", "pip install (transformers peft accelerate matplotlib flash-linear-attention)")
print(sh("pip install -q -U transformers peft accelerate matplotlib 2>&1 | tail -2"), flush=True)
fla = sh("pip install -q flash-linear-attention 2>&1 | tail -1")
log("SETUP", f"fla install: {fla[:100] or 'ok'}")
import numpy as np, torch
from PIL import Image
import transformers, peft
log("SETUP", f"torch {torch.__version__} transformers {transformers.__version__} peft {peft.__version__} cuda {torch.cuda.is_available()}")
log("SETUP", sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"))
assert torch.cuda.is_available(), "no GPU"

ROOT = None
for base in ("/kaggle/input", "/content/ft"):
    for p in glob.glob(f"{base}/**/train/items.jsonl", recursive=True):
        ROOT = Path(p).parent.parent
assert ROOT, "dataset thirdangle-ft-v1 not found under /kaggle/input or /content/ft"
EXPECT = {"train": "803882c2bca95025e30a3ee8bf48cdd5e35c1459556377765bd915045a6920ef",
          "val": "1abbde447d08c47219eb917bec774ba7ae033b1d7d1d52f09dfc192d6fbea6dd",
          "t1": "03c9c5535d61238268a3e36fd4332ee5e400e530117751ec7938f39f39688cf1",
          "t2": "47482ddd7c9a17ea0ed89f79b1cdfb73e933e6f51856da8391d5d05c1be304d5",
          "t3": "0a7aef4bf7f3dd1e847611f349c9debde3d6ec179f55a753a69b12bb6c902846",
          "t4_blank": "383df5daf0ba48c2d4e75701d26d4f59f9034c9b0a0a49074581a5a799242149"}
bad = []
for k, v in EXPECT.items():
    h = hashlib.sha256((ROOT / k / "manifest.sha256").read_bytes()).hexdigest()
    if h != v:
        bad.append(k)
log("SETUP", f"dataset at {ROOT}; manifest hashes {'ALL MATCH' if not bad else 'MISMATCH ' + str(bad)}")
assert not bad, "dataset hashes differ from the frozen record"


def load(split):
    rows = [json.loads(l) for l in (ROOT / split / "items.jsonl").read_text().splitlines() if l.strip()]
    for r in rows:
        r["_img"] = str(ROOT / split / r["image"])
        r["_split"] = split
    return rows


train, val, t1, t2, t3, t4 = (load(s) for s in ("train", "val", "t1", "t2", "t3", "t4_blank"))
t1 = [r for r in t1 if r["family"] == "boltcircle"]
t3 = [r for r in t3 if r["family"] == "scale"]
if SMOKE:
    train, val, t1, t2, t3 = train[:32], val[:8], t1[:4], t2[:8], t3[:4]
    _t2ids = {"t2-" + r["id"] for r in t2}; t4 = [r for r in t4 if r["id"] in _t2ids]  # blank copies of exactly these T2 items
random.Random(42).shuffle(train)
train = train[:TRAIN_N] if not SMOKE else train
log("SETUP", f"items: train {len(train)} val {len(val)} T1 {len(t1)} T2 {len(t2)} T3 {len(t3)} T4blank {len(t4)}")
if TRAIN_N < 3000 and not SMOKE:
    DEVIATIONS.append(f"Trained on {TRAIN_N} of the 3000 TRAIN items (plan: 3000) because of the time limit. Everything else as frozen.")

# ----------------------------------------------------------------------------------------------- prompts / scoring (copied from thirdangle/eval)
FORMAT = ("\n\nThink it through, then end your reply with exactly one final line in this format:\n"
          "ANSWER: <your answer> | CONFIDENCE: <integer 0-100, your probability of being correct>")
DIRECT = ("\n\nDo not explain or reason step by step. Reply immediately with exactly one line:\n"
          "ANSWER: <your answer> | CONFIDENCE: <integer 0-100>")
DEC = {
    "boltcircle": ("\n\nFirst count one quarter at a time. Reading clockwise from the 3 o'clock position, state each "
                   "quarter's count on its own line, exactly like this:\n\n"
                   "QUADRANT 1 (3 o'clock to 6 o'clock): <integer>\n"
                   "QUADRANT 2 (6 o'clock to 9 o'clock): <integer>\n"
                   "QUADRANT 3 (9 o'clock to 12 o'clock): <integer>\n"
                   "QUADRANT 4 (12 o'clock to 3 o'clock): <integer>\n\n"
                   "Then add the four quadrant counts together for your final answer."),
    "scale": ("\n\nFirst state, on its own line, how many times as long the asked-for span is compared to the given "
              "span, exactly like this: RATIO: <number> times. Then multiply that ratio by the given length in mm to "
              "get the asked length, and pick the closest option."),
}
_ANS = re.compile(r"ANSWER\s*[:：]\s*\**\s*([^|\n*]+?)\s*\**\s*(?:\||\n|$)", re.I)
_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def _parse_int(raw):
    nums = {float(x) for x in _NUM.findall(re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", raw))}
    if len(nums) != 1:
        return None
    v = nums.pop()
    return str(int(v)) if v == int(v) else None


def parse(text, item):
    a = _ANS.findall(text or "")
    if not a:
        return None
    raw = re.split(r"CONFIDENCE", a[-1], maxsplit=1, flags=re.I)[0].strip().strip(".`'\"").strip()
    if item["answer_type"] == "int":
        return _parse_int(raw)
    m = re.findall(r"\b([A-D])\b", raw.upper())
    return m[0] if len(set(m)) == 1 else None


def prompt_of(item, mode):
    if mode == "direct":
        return item["question"] + DIRECT
    return item["question"] + DEC[item["family"]] + FORMAT


QRE = [re.compile(rf"QUADRANT {k}[^\n]*:\s*(-?\d+)") for k in (1, 2, 3, 4)]


def true_q(item):
    return [int(r.search(item["text_only"]).group(1)) for r in QRE]


def target_of(item):
    q = true_q(item)
    names = ["3 o'clock to 6 o'clock", "6 o'clock to 9 o'clock", "9 o'clock to 12 o'clock", "12 o'clock to 3 o'clock"]
    lines = [f"QUADRANT {k + 1} ({names[k]}): {q[k]}" for k in range(4)]
    return "\n".join(lines) + f"\nANSWER: {item['answer']}"


def bolt_model(n):  # model-side quadrant reader (same as thirdangle/eval/diagnose.py after the 19 Dec fix)
    head = rf"QUADRANT\s*{n}\b"
    lab = rf"{head}[^\n]*?:[* \t]*(\d+)(?![\d.]|\s*(?:o.?clock|to\b|-))"
    free = rf"{head}[^\n]*\n(?:(?!\W*quadrant\s*\d)[^\n]*\n){{0,6}}?[^\n]*?(?<!o.clock: )\b(\d+)\s+(?:holes?|teeth|tooth|bolts?|positions?)"
    return re.compile(rf"(?:{lab})|(?:{free})", re.I)


MQ = [bolt_model(k) for k in (1, 2, 3, 4)]


def model_q(text):
    out = []
    for r in MQ:
        last = None
        for m in r.finditer(text or ""):
            g = next((x for x in m.groups() if x is not None), None)
            if g is not None:
                last = int(g)
        out.append(last)
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


def mcnemar_p(b, c):  # exact two-sided on discordant pairs
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


# ----------------------------------------------------------------------------------------------- model
from huggingface_hub import snapshot_download
from transformers import AutoModelForImageTextToText, AutoProcessor
log("SETUP", "downloading Qwen/Qwen3.5-4B")
MP = snapshot_download("Qwen/Qwen3.5-4B")
MAXTOK = 700  # image tokens, same as the local layer study; identical for base and tuned
proc = AutoProcessor.from_pretrained(MP, max_pixels=MAXTOK * 28 * 28)
proc.tokenizer.padding_side = "left"
tok = proc.tokenizer
DTYPE = torch.float16
model = AutoModelForImageTextToText.from_pretrained(MP, torch_dtype=DTYPE, device_map={"": 0}).eval()
tm = getattr(model.model, "language_model", model.model)
NL = len(tm.layers)
log("SETUP", f"model loaded in fp16 ({NL} text layers), GPU mem {torch.cuda.memory_allocated() / 1e9:.1f} GB")
log("SETUP", f"settings: max image tokens {MAXTOK}, fp16 compute, sdpa attention")


def chat_text(prompt, with_image=True):
    content = ([{"type": "image"}] if with_image else []) + [{"type": "text", "text": prompt}]
    try:
        return proc.apply_chat_template([{"role": "user", "content": content}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        return proc.apply_chat_template([{"role": "user", "content": content}], tokenize=False, add_generation_prompt=True)


WHITE = Image.new("RGB", (960, 960), "white")


def load_img(item, blank=False):
    return WHITE if blank else Image.open(item["_img"]).convert("RGB")


@torch.no_grad()
def generate(items, mode, blank=False, bs=8, tag=""):
    rows = []
    t = time.time()
    for i in range(0, len(items), bs):
        chunk = items[i:i + bs]
        texts = [chat_text(prompt_of(it, mode)) for it in chunk]
        inp = proc(text=texts, images=[load_img(it, blank) for it in chunk], padding=True, return_tensors="pt").to("cuda")
        out = model.generate(**inp, max_new_tokens=MAXNEW if mode != "direct" else 40, do_sample=False)
        for it, o in zip(chunk, out):
            resp = tok.decode(o[inp["input_ids"].shape[1]:], skip_special_tokens=True)
            pred = parse(resp, it)
            rows.append({"id": it["id"], "split": it["_split"], "family": it["family"], "level": it["level"], "mode": mode, "blank": blank,
                         "gold": it["answer"], "pred": pred, "correct": pred == it["answer"], "response": resp[-1200:]})
        acc = sum(r["correct"] for r in rows) / len(rows)
        log(tag or "EVAL", f"{mode}{' blank' if blank else ''} {len(rows)}/{len(items)} acc so far {acc:.2f} ({time.time() - t:.0f}s)")
        torch.cuda.empty_cache()
    return rows


def gen_cached(name, *a, **k):
    """generate() with the result saved in STATE, so a resumed session skips finished evaluations."""
    f = STATE / f"{name}.json"
    if f.exists():
        rows = json.loads(f.read_text()); log("RESUME", f"{name}: loaded {len(rows)} rows from state, not regenerated"); return rows
    rows = generate(*a, **k)
    f.write_text(json.dumps(rows)); return rows


def acc_of(rows):
    k = sum(r["correct"] for r in rows); n = len(rows)
    return {"k": k, "n": n, "acc": round(k / n, 3) if n else None, "ci95": wilson(k, n)}


RES = {"base": {}, "tuned": {}}
ALL_ROWS = []


def run_eval(which, stage):
    log(stage, f"== {which}: T2 chain")
    RES[which]["t2_chain"] = gen_cached(f"eval_{which}_t2_chain", t2, "chain", tag=stage)
    log(stage, f"== {which}: T4 blank chain")
    RES[which]["t4_blank"] = gen_cached(f"eval_{which}_t4_blank", t4, "chain", blank=True, tag=stage)
    log(stage, f"== {which}: T1 chain")
    RES[which]["t1_chain"] = gen_cached(f"eval_{which}_t1_chain", t1, "chain", tag=stage)
    log(stage, f"== {which}: T3 chain (scale, unseen task)")
    RES[which]["t3_chain"] = gen_cached(f"eval_{which}_t3_chain", t3, "chain", tag=stage)
    for k in RES[which]:
        for r in RES[which][k]:
            ALL_ROWS.append(dict(r, model=which, set=k))
    log(stage, f"{which} summary: " + json.dumps({k: acc_of(v)["acc"] for k, v in RES[which].items()}))


# ----------------------------------------------------------------------------------------------- BASE
run_eval("base", "BASE")
mode_ans = max(set(r["answer"] for r in train), key=[r["answer"] for r in train].count)
G2 = acc_of([{"correct": it["answer"] == mode_ans} for it in t2])
log("BASE", f"G2 most-common-answer baseline on T2: answer {mode_ans} -> {G2['acc']}")
noise = None
if not SMOKE:
    sub = t2[:50]; rng = random.Random(7); sub2 = sub[:]; rng.shuffle(sub2)
    again = gen_cached("eval_base_noise", sub2, "chain", bs=4, tag="BASE")
    first = {r["id"]: r["pred"] for r in RES["base"]["t2_chain"]}
    noise = {"n": len(again), "changed": sum(first[r["id"]] != r["pred"] for r in again)}
    log("BASE", f"G6 noise floor: {noise['changed']}/{noise['n']} answers changed on a repeat")
log("BASE", f"G1: base T2 {acc_of(RES['base']['t2_chain'])['acc']} vs blank T4 {acc_of(RES['base']['t4_blank'])['acc']}")

# ----------------------------------------------------------------------------------------------- TRAIN
from peft import LoraConfig, get_peft_model
cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
                 target_modules=r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)")
model = get_peft_model(model, cfg)
tm = getattr(model.base_model.model.model, "language_model", model.base_model.model.model)
n_lora = sum(1 for n, _ in model.named_modules() if n.endswith("lora_A.default"))
trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
log("TRAIN", f"LoRA r16/a32/d0.05 on {n_lora} modules, trainable params {trainable / 1e6:.1f}M, adapter dtype {next(p for p in model.parameters() if p.requires_grad).dtype}")
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
model.enable_input_require_grads()
torch.manual_seed(42)
params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=1e-4, weight_decay=0.0)
ACC_STEPS = 16
steps_total = max(1, len(train) // ACC_STEPS)
WARM = min(20, steps_total)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / WARM if s < WARM else 0.5 * (1 + math.cos(math.pi * (s - WARM) / max(1, steps_total - WARM))))
scaler = torch.amp.GradScaler("cuda", init_scale=2.0 ** 7, growth_interval=50)  # smoke test: the default 65536 skipped every step (grad norm nan)


def build(item, blank=False):
    p = chat_text(prompt_of(item, "chain"))
    full = p + target_of(item) + "<|im_end|>\n"
    img = load_img(item, blank)
    plen = proc(text=[p], images=[img], return_tensors="pt")["input_ids"].shape[1]
    enc = proc(text=[full], images=[img], return_tensors="pt")
    labels = enc["input_ids"].clone(); labels[:, :plen] = -100
    return enc, labels


def val_loss(n=24):
    model.eval(); tot = 0.0
    with torch.no_grad():
        for it in val[:n]:
            enc, lab = build(it)
            with torch.autocast("cuda", dtype=torch.float16):
                tot += float(model(**enc.to("cuda"), labels=lab.to("cuda")).loss)
    model.train()
    return tot / min(n, len(val))


enc0, lab0 = build(train[0])
log("TRAIN", f"example 0 target:\n{target_of(train[0])}")
log("TRAIN", f"example 0: {enc0['input_ids'].shape[1]} tokens, {int((lab0 != -100).sum())} target tokens trained, loss only on those")
log("TRAIN", f"{steps_total} optimizer steps x {ACC_STEPS} items, lr 1e-4 cosine warmup {WARM}")
model.train()
TL = []
CK = STATE / "ckpt.pt"; START = 0


def save_ckpt(step):
    tmp = STATE / "ckpt.tmp"
    torch.save({"step": step, "lora": {n: p.detach().cpu() for n, p in model.named_parameters() if p.requires_grad},
                "opt": opt.state_dict(), "sched": sched.state_dict(), "scaler": scaler.state_dict(), "TL": TL}, tmp)
    os.replace(tmp, CK)


if CK.exists():
    ck = torch.load(CK, map_location="cpu", weights_only=False)
    with torch.no_grad():
        for n, p in model.named_parameters():
            if p.requires_grad:
                p.copy_(ck["lora"][n].to(p.device, p.dtype))
    opt.load_state_dict(ck["opt"]); sched.load_state_dict(ck["sched"]); scaler.load_state_dict(ck["scaler"])
    START, TL = ck["step"], ck["TL"]
    log("RESUME", f"training checkpoint loaded: continuing from optimizer step {START}/{steps_total}")
ts = time.time(); nan_abort = False
for step in range(START, steps_total):
    loss_acc = 0.0
    for j in range(ACC_STEPS):
        it = train[step * ACC_STEPS + j]
        enc, lab = build(it)
        with torch.autocast("cuda", dtype=torch.float16):
            loss = model(**enc.to("cuda"), labels=lab.to("cuda")).loss / ACC_STEPS
        if not torch.isfinite(loss):
            log("TRAIN", f"NON-FINITE LOSS at step {step} item {j}: {loss.item()} -> abort (fp16 overflow). Rerun with 4-bit/fp32 per the plan.")
            nan_abort = True; break
        scaler.scale(loss).backward(); loss_acc += float(loss)
    if nan_abort:
        break
    scaler.unscale_(opt); gn = float(torch.nn.utils.clip_grad_norm_(params, 1.0))
    sc0 = scaler.get_scale(); scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True); sched.step()
    skipped = (not math.isfinite(gn)) or scaler.get_scale() < sc0
    SKIPS = globals().get("SKIPS", 0) + int(skipped); globals()["SKIPS"] = SKIPS
    if skipped:
        log("TRAIN", f"  step {step + 1}: update SKIPPED (non-finite gradient, loss scale {sc0:g} -> {scaler.get_scale():g}); skipped so far {SKIPS}")
    TL.append({"step": step + 1, "loss": round(loss_acc, 4), "grad_norm": round(gn, 3), "lr": sched.get_last_lr()[0]})
    el = time.time() - ts
    log("TRAIN", f"step {step + 1}/{steps_total} loss {loss_acc:.4f} gnorm {gn:.2f} lr {sched.get_last_lr()[0]:.2e} "
                 f"elapsed {el / 60:.1f}m eta {el / (step + 1 - START) * (steps_total - step - 1) / 60:.1f}m mem {torch.cuda.max_memory_allocated() / 1e9:.1f}GB")
    if (step + 1) % 10 == 0 or step + 1 == steps_total:
        TL[-1]["val_loss"] = round(val_loss(), 4)
        log("TRAIN", f"  val loss {TL[-1]['val_loss']}")
    if (step + 1) % 10 == 0 or step + 1 == steps_total:
        save_ckpt(step + 1); log("TRAIN", f"  checkpoint saved at step {step + 1} (resumable)")
    if (step + 1) % 25 == 0 or step + 1 == steps_total:
        model.save_pretrained(str(WORK / f"adapter_step{step + 1}"))
        log("TRAIN", f"  saved adapter_step{step + 1} in {WORK}")
json.dump(TL, open(OUT / "train_loss.json", "w"))
if nan_abort:
    json.dump({"aborted": "non-finite loss (fp16)"}, open(OUT / "scores.json", "w")); sys.exit(1)
model.eval()

# ----------------------------------------------------------------------------------------------- TUNED
run_eval("tuned", "TUNED")
log("TUNED", "== tuned: direct prompt T2")
RES["tuned"]["t2_direct"] = gen_cached("eval_tuned_t2_direct", t2, "direct", bs=16, tag="TUNED")
log("TUNED", "== tuned: direct prompt T1")
RES["tuned"]["t1_direct"] = gen_cached("eval_tuned_t1_direct", t1, "direct", bs=16, tag="TUNED")
for k in ("t2_direct", "t1_direct"):
    for r in RES["tuned"][k]:
        ALL_ROWS.append(dict(r, model="tuned", set=k))

# ----------------------------------------------------------------------------------------------- SCORE
items_by_id = {r["id"]: r for r in t1 + t2 + t3}


def diag(rows):
    out = {"correct": 0, "perception": 0, "combination": 0, "unparsed": 0}
    for r in rows:
        if r["correct"]:
            out["correct"] += 1; continue
        mq = model_q(r["response"]); tq = true_q(items_by_id[r["id"]])
        if any(x is None for x in mq):
            out["unparsed"] += 1
        elif mq != tq:
            out["perception"] += 1
        else:
            out["combination"] += 1
    n = max(1, len(rows))
    return {k: round(v / n, 3) for k, v in out.items()} | {"n": len(rows)}


b2, u2 = RES["base"]["t2_chain"], RES["tuned"]["t2_chain"]
bb, ub = RES["base"]["t4_blank"], RES["tuned"]["t4_blank"]
t2ids = {r["id"] for r in t2}
bb2 = [r for r in bb if r["id"][3:] in t2ids and r["id"].startswith("t2-")]; ub2 = [r for r in ub if r["id"][3:] in t2ids and r["id"].startswith("t2-")]  # blank copies of T2 only
pairs = {r["id"]: r["correct"] for r in b2}
bc = sum(1 for r in u2 if (not pairs[r["id"]]) and r["correct"]); cc = sum(1 for r in u2 if pairs[r["id"]] and not r["correct"])
a = {"base": acc_of(b2), "tuned": acc_of(u2)}
gain = (a["tuned"]["acc"] or 0) - (a["base"]["acc"] or 0)
p_mc = mcnemar_p(bc, cc)
blank_gain = (acc_of(ub2)["acc"] or 0) - (acc_of(bb2)["acc"] or 0)
dg = {"base": diag(b2), "tuned": diag(u2)}
S1 = gain >= 0.15 and p_mc < 0.05
S2 = blank_gain < 0.05
S3 = dg["tuned"]["perception"] < dg["base"]["perception"]
t1g = (acc_of(RES["tuned"]["t1_chain"])["acc"] or 0) - (acc_of(RES["base"]["t1_chain"])["acc"] or 0)
t3g = (acc_of(RES["tuned"]["t3_chain"])["acc"] or 0) - (acc_of(RES["base"]["t3_chain"])["acc"] or 0)
S5 = (t1g > 0) == (gain > 0)
label = "Real gain" if (S1 and S2 and S3) else ("Shortcut" if (S1 and not S2) else ("No gain" if not S1 else "Partial"))
scores = {"settings": {"model": "Qwen/Qwen3.5-4B", "precision": "fp16 base, fp32 LoRA", "max_image_tokens": MAXTOK, "lora": "r16 a32 d0.05 on q,k,v,o,gate,up,down (language model)",
                       "lr": 1e-4, "effective_batch": 16, "train_items": len(train), "optimizer_steps": steps_total, "seed": 42, "smoke": SMOKE, "max_new_tokens": MAXNEW},
          "deviations": DEVIATIONS,
          "T2_chain": a, "T4_blank_T2items": {"base": acc_of(bb2), "tuned": acc_of(ub2)}, "T4_blank_all": {"base": acc_of(bb), "tuned": acc_of(ub)},
          "T1_chain": {"base": acc_of(RES["base"]["t1_chain"]), "tuned": acc_of(RES["tuned"]["t1_chain"])},
          "T3_scale_chain": {"base": acc_of(RES["base"]["t3_chain"]), "tuned": acc_of(RES["tuned"]["t3_chain"])},
          "direct": {"T1": acc_of(RES["tuned"]["t1_direct"]), "T2": acc_of(RES["tuned"]["t2_direct"])},
          "G2_most_common_T2": G2, "G6_noise": noise, "mcnemar": {"base_wrong_tuned_right": bc, "base_right_tuned_wrong": cc, "p": round(p_mc, 4)},
          "success_rule": {"S1": S1, "S2": S2, "S3": S3, "S4_T3_change": round(t3g, 3), "S5": S5, "gain_points": round(gain * 100, 1), "blank_gain_points": round(blank_gain * 100, 1)},
          "outcome": label}
json.dump(scores, open(OUT / "scores.json", "w"), indent=1)
json.dump(dg, open(OUT / "diagnose.json", "w"), indent=1)
with open(OUT / "per_item.jsonl", "w") as f:
    for r in ALL_ROWS:
        f.write(json.dumps(r) + "\n")
log("SCORE", f"T2 chain: base {a['base']['acc']} -> tuned {a['tuned']['acc']} (gain {gain * 100:+.1f} pts, McNemar p {p_mc:.3f})")
log("SCORE", f"blank (T2 items): base {acc_of(bb2)['acc']} -> tuned {acc_of(ub2)['acc']}; perception share {dg['base']['perception']} -> {dg['tuned']['perception']}")
log("SCORE", f"S1 {S1} S2 {S2} S3 {S3} S5 {S5}; T3 change {t3g * 100:+.1f} pts. OUTCOME: {label}")

# ----------------------------------------------------------------------------------------------- LAYERS: weight change (7.2)
log("LAYERS", "7.2 weight change per layer/module")
wd = {}
with torch.no_grad():
    for n, m in model.named_modules():
        if n.endswith("lora_A.default"):
            base = n[:-len(".lora_A.default")]
            mod = model.get_submodule(base)
            A, B = mod.lora_A["default"].weight.float(), mod.lora_B["default"].weight.float()
            W = mod.base_layer.weight.float()
            d = (mod.scaling["default"] * (B @ A)).norm() / W.norm()
            li = int(re.search(r"layers\.(\d+)\.", base).group(1)); typ = base.split(".")[-1]
            wd.setdefault(li, {})[typ] = round(float(d), 5)
json.dump(wd, open(OUT / "weight_delta.json", "w"), indent=1)
log("LAYERS", f"weight change computed for {len(wd)} layers")

# ----------------------------------------------------------------------------------------------- LAYERS: probes (7.1)
log("LAYERS", "7.1 probes at P1..P4 and PT, base (adapter off) vs tuned (adapter on), plus blank control")


@torch.no_grad()
def feats(items, blank=False):
    """Teacher-forced prompt + TRUE chain text. Hidden state (all layers) at the colon before each quadrant value (P1..P4) and the total (PT)."""
    out = []
    for it in items:
        p = chat_text(prompt_of(it, "chain")); tgt = target_of(it)
        img = load_img(it, blank)
        plen = proc(text=[p], images=[img], return_tensors="pt")["input_ids"].shape[1]
        enc = proc(text=[p + tgt], images=[img], return_tensors="pt").to("cuda")
        ids = enc["input_ids"][0, plen:].tolist()
        pos, line, seen = [], 0, False
        for i, t in enumerate(ids):
            s = tok.decode([t]); line += s.count("\n")
            if ":" in s and line == len(pos):
                pos.append(plen + i)
        if len(pos) < 5:
            continue
        hs = model(**enc, output_hidden_states=True, use_cache=False).hidden_states
        out.append((it, torch.stack([torch.stack([h[0, p_].float() for h in hs]) for p_ in pos[:5]]).cpu().numpy()))  # [5, L+1, D]
        torch.cuda.empty_cache()
    return out


def ridge(Xtr, y, Xte, alpha=1e3):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    a_, b_ = (Xtr - mu) / sd, (Xte - mu) / sd; ym = y.mean()
    c = np.linalg.solve(a_ @ a_.T + alpha * a_.shape[1] * 1e-3 * np.eye(len(a_)), y - ym)
    return b_ @ (a_.T @ c) + ym


def target_vec(it, which):  # P1..P4 -> quadrant count, PT -> total
    return float((true_q(it) + [int(it["answer"])])[which])


probes = {}
t2_blank_items = [r for r in t4 if r["id"].startswith("t2-") and r["id"][3:] in t2ids]
for which, ctx in (("base", "disable"), ("tuned", "enable")):
    log("LAYERS", f"features for {which}")
    if ctx == "disable":
        with model.disable_adapter():
            fv, ft, fb = feats(val), feats(t2), feats(t2_blank_items, blank=True)
    else:
        fv, ft, fb = feats(val), feats(t2), feats(t2_blank_items, blank=True)
    res = {}
    for pi, pname in enumerate(["P1", "P2", "P3", "P4", "PT"]):
        Xv = np.stack([f[pi] for _, f in fv]); yv = np.array([target_vec(it, pi) for it, _ in fv])
        for split, fs in (("T2", ft), ("T2_blank", fb)):
            if not fs:
                log("LAYERS", f"no features for {split}; skipped"); continue
            Xt = np.stack([f[pi] for _, f in fs]); yt = np.array([target_vec(it, pi) for it, _ in fs])
            rows = []
            for L in range(Xv.shape[1]):
                p = ridge(Xv[:, L], yv, Xt[:, L])
                rows.append({"layer": L, "mae": round(float(np.abs(p - yt).mean()), 2), "within1": round(float((np.abs(p - yt) <= 1).mean()), 3)})
            res[f"{pname}_{split}"] = rows
    probes[which] = res
    log("LAYERS", f"{which}: best PT layer on T2 " + str(min(res["PT_T2"], key=lambda r: r["mae"])))
json.dump(probes, open(OUT / "probes.json", "w"))

# ----------------------------------------------------------------------------------------------- plots + notes
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 5, figsize=(20, 3.6), sharey=True)
    for ax, pn in zip(axs, ["P1", "P2", "P3", "P4", "PT"]):
        for which, col in (("base", "#888"), ("tuned", "#c93d2c")):
            ax.plot([r["mae"] for r in probes[which][f"{pn}_T2"]], color=col, lw=2.5, label=f"{which} (picture)")
            if f"{pn}_T2_blank" in probes[which]:
                ax.plot([r["mae"] for r in probes[which][f"{pn}_T2_blank"]], color=col, lw=1.2, ls="--", label=f"{which} (blank)")
        ax.set_title(pn); ax.set_xlabel("layer")
    axs[0].set_ylabel("MAE in holes"); axs[0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(OUT / "probe_mae_by_layer.png", dpi=150)
    fig, ax = plt.subplots(figsize=(9, 4))
    Ls = sorted(wd)
    for typ, col in (("gate_proj", "#2c4a8a"), ("up_proj", "#00798c"), ("down_proj", "#edae49"), ("q_proj", "#c93d2c"), ("o_proj", "#555")):
        ax.plot([l for l in Ls if typ in wd[l]], [wd[l][typ] for l in Ls if typ in wd[l]], lw=2, label=typ, color=col)
    ax.set(xlabel="text layer", ylabel="||dW|| / ||W||", title="How much training changed each layer"); ax.legend()
    fig.tight_layout(); fig.savefig(OUT / "weight_delta_by_layer.png", dpi=150)
    if TL:
        fig, ax = plt.subplots(figsize=(8, 3.6)); ax.plot([t["step"] for t in TL], [t["loss"] for t in TL], lw=2); ax.set(xlabel="optimizer step", ylabel="loss", title="Training loss")
        fig.tight_layout(); fig.savefig(OUT / "loss.png", dpi=150)
except Exception as e:
    log("LAYERS", f"plot error {e}")
notes = ["# notes.md (auto-written by run.py)", "", f"Outcome: **{label}**. Smoke run: {SMOKE}.", "",
         f"- Settings: {json.dumps(scores['settings'])}", f"- Deviations from the frozen plan: {DEVIATIONS or 'none'}",
         "- Probes use teacher-forced TRUE chain text (7.1); position PT is the colon before the total.",
         "- Not done here: attention maps (7.3), logit lens (7.4), answer-only ablation (G7), patching (7.6), checkpoint choice by VAL (final adapter used).",
         f"- Total wall time: {(time.time() - T0) / 60:.0f} min"]
(OUT / "notes.md").write_text("\n".join(notes))
log("DONE", f"all stages finished in {(time.time() - T0) / 60:.0f} min. Outcome: {label}. Results in {OUT}")
