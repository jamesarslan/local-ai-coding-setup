"""CPU-only, pinned Harness Hub merge. The model and adapter supply data only."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[var] = "2"

SOURCES = json.loads(Path(__file__).with_name("sources.json").read_bytes())
SHARD = "model-00001-of-00001.safetensors"
MERGED = "f93e47608f67cbf999a71f19692de8fce1e757e5d4d8b5934851b1902abda375"
FILES = dict(SOURCES["original"]["files"], **{SHARD: MERGED})


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(folder, files):
    for name, sha in files.items():
        path = folder / name
        check(path.is_file() and path.resolve() == path and digest(path) == sha,
              "Missing, redirected or incorrect file: " + name)


def fetch(root):
    from huggingface_hub import hf_hub_download
    for name, item in SOURCES.items():
        folder = root / name
        for file in item["files"]:
            if not (folder / file).exists():
                hf_hub_download(item["repo"], file, revision=item["revision"],
                                local_dir=folder, token=False)
        verify(folder, item["files"])
        print("Verified", item["repo"], item["revision"])


def layout(stream):
    size = int.from_bytes(stream.read(8), "little")
    check(0 < size < 16_000_000, "Invalid safetensors header")
    entries = json.loads(stream.read(size))
    entries.pop("__metadata__", None)
    return entries, size + 8


def edits(base, adapter):
    import numpy as np
    table, start = layout(base)
    factors, offset = layout(adapter)
    changes = []
    for layer in range(24):
        for raw, proj in (("wq_du", "q"), ("wk_dv", "k"), ("wv_dv", "v"), ("wo_ud", "o")):
            target = table[f"model.llm.layers.{layer}.attn.{raw}.weight"]
            rows, cols = target["shape"]
            lo, hi = target["data_offsets"]
            check(target["dtype"] == "BF16" and hi-lo == 2*rows*cols, "Unexpected target")
            prefix = f"base_model.model.model.language_model.layers.{layer}.self_attn.{proj}_proj.linear"
            arrays = []
            for label, shape in (("A", [32, cols]), ("B", [rows, 32])):
                entry = factors.pop(f"{prefix}.lora_{label}.weight")
                check(entry["dtype"] == "F32" and entry["shape"] == shape, "Unexpected adapter")
                left, right = entry["data_offsets"]
                adapter.seek(offset + left)
                arrays.append(np.frombuffer(adapter.read(right-left), "<f4").reshape(shape))
            changes.append((start+lo, start+hi, *arrays))
    check(not factors and len(changes) == 96, "Unexpected PEFT target count")
    return sorted(changes, key=lambda x: x[0])


def project(data, a, b):
    import numpy as np
    raw = np.frombuffer(data, "<u2").reshape(len(b), a.shape[1])
    value = (raw.astype("<u4") << 16).view("<f4") + np.float32(2) * (b @ a)
    check(np.isfinite(value).all(), "Nonfinite merge")
    bits = value.view("<u4")
    return ((bits + 0x7fff + ((bits >> 16) & 1)) >> 16).astype("<u2").tobytes()


def merge(root):
    out = root / "merged"
    check(not os.path.lexists(out), "Merged directory exists. Use verify.")
    base = root / "original"
    # Authenticate the entire original *before* considering PEFT offsets.
    # This rejects already merged checkpoints, even with the same header.
    for name in ("adapter", "original"):
        verify(root / name, SOURCES[name]["files"])
    size = (base / SHARD).stat().st_size
    check(shutil.disk_usage(root).free > size + (2 << 30), "Insufficient space for output")
    with tempfile.TemporaryDirectory(dir=root, prefix="merge-") as tmp:
        work = Path(tmp)
        for name in FILES:
            if name != SHARD:
                (work / name).parent.mkdir(exist_ok=True)
                shutil.copyfile(base / name, work / name)
        with (base / SHARD).open("rb") as src, (root / "adapter/adapter_model.safetensors").open("rb") as peft, \
                (work / SHARD).open("xb") as dst:
            changes = edits(src, peft)
            src.seek(0)
            for lo, hi, a, b in changes:
                check(src.tell() <= lo < hi <= size, "Overlapping targets")
                while src.tell() < lo:
                    buf = src.read(min(lo-src.tell(), 8 << 20))
                    check(buf, "Truncated source")
                    dst.write(buf)
                dst.write(project(src.read(hi-lo), a, b))
            shutil.copyfileobj(src, dst, 8 << 20)
            dst.flush()
            os.fsync(dst.fileno())
        verify(work, FILES)
        check(not os.path.lexists(out), "Concurrent merge")
        work.rename(out)
    print("Verified 96 projections and complete merged shard", MERGED)
