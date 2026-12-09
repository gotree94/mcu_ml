#!/usr/bin/env python3
import argparse
from pathlib import Path
import numpy as np

CLASS_NAMES = ["normal", "unbalance", "bearing"]
WINDOW = 256

def norm01(x):
    x = x.astype(np.float32)
    x = x - x.mean(axis=1, keepdims=True)
    m = np.max(np.abs(x), axis=1, keepdims=True) + 1e-6
    return np.clip((x / (2*m)) + 0.5, 0.0, 1.0).astype(np.float32)

def make_synthetic(n_per_class=1200, window=WINDOW, fs=1600.0, seed=42):
    rng = np.random.default_rng(seed)
    x_list, y_list = [], []
    t = np.arange(window, dtype=np.float32) / fs
    for label, name in enumerate(CLASS_NAMES):
        for _ in range(n_per_class):
            base = 0.02 * rng.standard_normal(window).astype(np.float32)
            f0 = rng.uniform(25, 60)   # shaft/base frequency
            if name == "normal":
                sig = 0.8*np.sin(2*np.pi*f0*t + rng.uniform(0,2*np.pi))
                sig += 0.15*np.sin(2*np.pi*2*f0*t + rng.uniform(0,2*np.pi))
                sig += 0.05*rng.standard_normal(window)
            elif name == "unbalance":
                sig = 1.6*np.sin(2*np.pi*f0*t + rng.uniform(0,2*np.pi))  # strong 1x
                sig += 0.10*np.sin(2*np.pi*2*f0*t + rng.uniform(0,2*np.pi))
                sig += 0.08*rng.standard_normal(window)
            elif name == "bearing":
                sig = 0.5*np.sin(2*np.pi*f0*t + rng.uniform(0,2*np.pi))
                sig += 0.15*rng.standard_normal(window)
                # impulsive bearing-like clicks
                n_imp = rng.integers(6, 18)
                for pos in rng.integers(0, window, size=n_imp):
                    width = int(rng.integers(2, 8))
                    amp = rng.uniform(1.5, 3.5) * rng.choice([-1,1])
                    s = max(0, pos-width); e = min(window, pos+width)
                    sig[s:e] += amp * np.hanning(e-s).astype(np.float32)
                sig += 0.15*np.sin(2*np.pi*rng.uniform(180, 420)*t)
            else:
                raise ValueError(name)
            sig = sig + base
            x_list.append(sig)
            y_list.append(label)
    x = np.stack(x_list).astype(np.float32)
    y = np.array(y_list, dtype=np.int64)
    idx = rng.permutation(len(x))
    return x[idx], y[idx]

def load_csv(path: Path, window=WINDOW):
    import csv
    xs, ys = [], []
    name_to_id = {n:i for i,n in enumerate(CLASS_NAMES)}
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        for row in r:
            label = row.get("label")
            if label is None:
                raise SystemExit("CSV must have 'label' column")
            label = label.strip().lower()
            if label not in name_to_id:
                raise SystemExit(f"unknown label: {label} (expected {CLASS_NAMES})")
            vals = []
            for i in range(window):
                k = f"v{i}"
                if k not in row:
                    raise SystemExit(f"CSV missing column {k}")
                vals.append(float(row[k]))
            xs.append(vals); ys.append(name_to_id[label])
    return np.array(xs, dtype=np.float32), np.array(ys, dtype=np.int64)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["synthetic", "csv"], default="synthetic")
    ap.add_argument("--csv", default="")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--n_per_class", type=int, default=1200)
    ap.add_argument("--window", type=int, default=WINDOW)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
    if args.source == "synthetic":
        x, y = make_synthetic(args.n_per_class, args.window, seed=args.seed)
    else:
        if not args.csv: raise SystemExit("--csv required")
        x, y = load_csv(Path(args.csv), args.window)

    x = norm01(x)[..., None]
    rng = np.random.default_rng(args.seed)
    idx = rng.permutation(len(x))
    x, y = x[idx], y[idx]
    n_test = max(1, int(len(x)*0.2))
    x_test, y_test = x[:n_test], y[:n_test]
    x_train, y_train = x[n_test:], y[n_test:]

    np.savez(out/"vib_train.npz", x=x_train, y=y_train, class_names=np.array(CLASS_NAMES))
    np.savez(out/"vib_test.npz", x=x_test, y=y_test, class_names=np.array(CLASS_NAMES))
    print("saved:", out/"vib_train.npz", out/"vib_test.npz")
    print("train:", x_train.shape, y_train.shape, "test:", x_test.shape, y_test.shape)
    print("classes:", CLASS_NAMES)
    for i,n in enumerate(CLASS_NAMES):
        print(f"  {i} {n}: train={(y_train==i).sum()} test={(y_test==i).sum()}")

if __name__ == "__main__":
    main()
