"""PoC experiment E3 — does XLM-R-base fit the CPU latency budget? (risk R7, NFR-01, NFR-02)

Uses the exact XLM-R-base architecture with RANDOM weights: latency depends on the architecture and
sequence length, not on the weight values, so it can be measured before the model is trained.
It says nothing about accuracy. Compares PyTorch FP32, ONNX Runtime FP32 and ONNX Runtime INT8.

    python -m src.poc.latency            # needs: torch transformers onnx onnxscript onnxruntime
"""
import gc
import json
import os
import pathlib
import platform
import tempfile
import time

import numpy as np
import onnxruntime as ort
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import XLMRobertaConfig, XLMRobertaForSequenceClassification

OUT = pathlib.Path(__file__).resolve().parents[2] / "reports" / "poc-latency.json"
CASES = {"typical text, 1x16": (1, 16), "500 chars, 1x160": (1, 160), "batch chunk, 64x32": (64, 32)}


class Logits(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, input_ids, attention_mask):
        return self.model(input_ids=input_ids, attention_mask=attention_mask).logits


def torch_fn(model):
    def run(ids, mask):
        with torch.inference_mode():
            model(torch.from_numpy(ids), torch.from_numpy(mask))
    return run


def cpu_name():
    try:
        with open("/proc/cpuinfo") as f:
            return next(line.split(":")[1].strip() for line in f if line.startswith("model name"))
    except (OSError, StopIteration):
        return platform.processor()


def measure(fn, shape, runs):
    ids = np.random.randint(5, 250_000, shape, dtype=np.int64)
    mask = np.ones(shape, dtype=np.int64)
    for _ in range(3):
        fn(ids, mask)
    times = []
    for _ in range(runs):
        t = time.perf_counter()
        fn(ids, mask)
        times.append((time.perf_counter() - t) * 1000)
    return {"p50_ms": round(float(np.percentile(times, 50)), 1), "p95_ms": round(float(np.percentile(times, 95)), 1),
            "items_per_s": round(shape[0] * 1000 / float(np.median(times)), 1)}


def main():
    torch.manual_seed(42)
    np.random.seed(42)
    cfg = XLMRobertaConfig(vocab_size=250002, hidden_size=768, num_hidden_layers=12, num_attention_heads=12,
                           intermediate_size=3072, max_position_embeddings=514, type_vocab_size=1,
                           layer_norm_eps=1e-5, num_labels=6)
    model = Logits(XLMRobertaForSequenceClassification(cfg)).eval()
    res = {"cpu": cpu_name(), "threads": os.cpu_count(), "weights": "random (latency only)",
           "parameters_m": round(sum(p.numel() for p in model.parameters()) / 1e6, 1), "results": {}}
    runs = {c: 100 if shp[0] == 1 else 12 for c, shp in CASES.items()}

    def bench(name, fn, path=None):
        res["results"][name] = {c: measure(fn, shp, runs[c]) for c, shp in CASES.items()}
        if path:
            res["results"][name]["size_mb"] = round(os.path.getsize(path) / 1e6)
        print(name, res["results"][name], flush=True)

    def onnx_fn(path):
        s = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
        return lambda i, m: s.run(None, {"input_ids": i, "attention_mask": m})

    # One engine at a time, so that the benchmark fits into 8 GB of RAM
    with tempfile.TemporaryDirectory() as tmp:
        fp32, int8 = f"{tmp}/fp32.onnx", f"{tmp}/int8.onnx"

        bench("PyTorch FP32", torch_fn(model))
        sample = (torch.ones(2, 16, dtype=torch.long), torch.ones(2, 16, dtype=torch.long))
        axes = {"input_ids": {0: "b", 1: "s"}, "attention_mask": {0: "b", 1: "s"}}
        torch.onnx.export(model, sample, fp32, input_names=["input_ids", "attention_mask"], output_names=["logits"],
                          dynamic_axes=axes, opset_version=17, dynamo=False)
        del model
        gc.collect()
        bench("ONNX FP32", onnx_fn(fp32), fp32)
        gc.collect()
        quantize_dynamic(fp32, int8, weight_type=QuantType.QInt8)
        gc.collect()
        bench("ONNX INT8", onnx_fn(int8), int8)
    OUT.write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
