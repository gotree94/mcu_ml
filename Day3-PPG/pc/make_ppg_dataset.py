<<<<<<< HEAD
#!/usr/bin/env python3
"""Prepare PPG window dataset for STM32+X-CUBE-AI demo.

Outputs:
  ppg_train.npz, ppg_test.npz  (x: float32 [N,200,1] in [0,1], y: int64 labels)
  ppg_meta.npz                 (class_names, fs, window)

Sources:
  --source synthetic   : generate normal/tachy/noisy PPG-like windows (no download)
  --source kaggle_csv  : load Kaggle/UCI PPG_Dataset.csv (label column required)
"""
import argparse
from pathlib import Path
import numpy as np

FS = 100
WIN = 200
CLASSES = ["normal", "tachy", "noisy"]


def _norm01(x):
    x = x.astype(np.float32)
    mn, mx = x.min(), x.max()
    if mx - mn < 1e-6:
        return np.zeros_like(x, dtype=np.float32)
    return (x - mn) / (mx - mn)


def synth_one(rng, label):
    t = np.arange(WIN) / FS
    if label == 0:      # normal 60-90 bpm
        bpm = rng.uniform(60, 90)
    elif label == 1:    # tachy 110-150 bpm
        bpm = rng.uniform(110, 150)
    else:               # noisy
        bpm = rng.uniform(60, 120)
    f = bpm / 60.0
    phase = rng.uniform(0, 2 * np.pi)
    # simple PPG-like waveform: systolic peak + dicrotic bump
    base = 0.6 * np.sin(2 * np.pi * f * t + phase)
    base += 0.25 * np.sin(2 * np.pi * 2 * f * t + phase + 0.8)
    base += 0.05 * np.sin(2 * np.pi * 3 * f * t + phase)
    # add baseline wander
    base += 0.1 * np.sin(2 * np.pi * rng.uniform(0.1, 0.5) * t + rng.uniform(0, 6))
    # noise
    noise = rng.normal(0, 0.03 if label != 2 else 0.18, size=WIN)
    if label == 2:
        # motion spikes/dropouts
        for _ in range(rng.integers(1, 5)):
            i = int(rng.integers(0, WIN))
            base[i:min(WIN, i+int(rng.integers(2, 15)))] += rng.uniform(-1.0, 1.0)
    x = _norm01(base + noise)
    return x.astype(np.float32)


def make_synthetic(n_per_class=1200, seed=42):
    rng = np.random.default_rng(seed)
    xs, ys = [], []
    for label in range(len(CLASSES)):
        for _ in range(n_per_class):
            xs.append(synth_one(rng, label))
            ys.append(label)
    x = np.array(xs, dtype=np.float32)[..., None]
    y = np.array(ys, dtype=np.int64)
    idx = rng.permutation(len(y))
    return x[idx], y[idx]


def load_kaggle_csv(path):
    # UCI/Kaggle PPG_Dataset.csv: numeric features + 'Label' column
    import csv
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        for row in r:
            rows.append(row)
    if not rows:
        raise SystemExit("CSV empty")
    label_key = None
    for k in rows[0].keys():
        if k.strip().lower() in ("label", "target", "class"):
            label_key = k
            break
    if label_key is None:
        raise SystemExit("No Label/target column found. Columns: " + str(list(rows[0].keys())[:10]))
    feat_keys = [k for k in rows[0].keys() if k != label_key]
    xs, ys = [], []
    for row in rows:
        try:
            vals = [float(row[k]) for k in feat_keys]
        except ValueError:
            continue
        lab = row[label_key].strip()
        y = 0 if lab.lower() in ("0", "normal", "n") else 1
        v = np.array(vals, dtype=np.float32)
        # resample/crop/pad to WIN
        if len(v) >= WIN:
            # center crop
            s = (len(v) - WIN) // 2
            v = v[s:s+WIN]
        else:
            v = np.pad(v, (0, WIN-len(v)))
        xs.append(_norm01(v))
        ys.append(y)
    x = np.array(xs, dtype=np.float32)[..., None]
    y = np.array(ys, dtype=np.int64)
    # binary classes
    return x, y, ["normal", "abnormal"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["synthetic", "kaggle_csv"], default="synthetic")
    ap.add_argument("--csv", help="Path to PPG_Dataset.csv (for kaggle_csv)")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--n_per_class", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    if args.source == "synthetic":
        x, y = make_synthetic(args.n_per_class, args.seed)
        classes = CLASSES
    else:
        if not args.csv:
            raise SystemExit("--csv is required for --source kaggle_csv")
        x, y, classes = load_kaggle_csv(args.csv)

    rng = np.random.default_rng(args.seed)
    idx = rng.permutation(len(y))
    x, y = x[idx], y[idx]
    n_test = max(1, int(len(y) * 0.2))
    x_test, y_test = x[:n_test], y[:n_test]
    x_train, y_train = x[n_test:], y[n_test:]

    np.savez(out / "ppg_train.npz", x=x_train, y=y_train)
    np.savez(out / "ppg_test.npz", x=x_test, y=y_test)
    np.savez(out / "ppg_meta.npz", class_names=np.array(classes), fs=FS, window=WIN)
    print("saved:", out / "ppg_train.npz", out / "ppg_test.npz")
    print("train:", x_train.shape, y_train.shape, "test:", x_test.shape, y_test.shape)
    print("classes:", classes)
    for i, c in enumerate(classes):
        print(f"  {i} {c}: train={(y_train==i).sum()} test={(y_test==i).sum()}")


if __name__ == "__main__":
    main()
=======
#!/usr/bin/env python3
"""Prepare PPG window dataset for STM32+X-CUBE-AI demo.

Outputs:
  ppg_train.npz, ppg_test.npz  (x: float32 [N,200,1] in [0,1], y: int64 labels)
  ppg_meta.npz                 (class_names, fs, window)

Sources:
  --source synthetic   : generate normal/tachy/noisy PPG-like windows (no download)
  --source kaggle_csv  : load Kaggle/UCI PPG_Dataset.csv (label column required)
"""
import argparse
from pathlib import Path
import numpy as np

FS = 100
WIN = 200
CLASSES = ["normal", "tachy", "noisy"]


def _norm01(x):
    x = x.astype(np.float32)
    mn, mx = x.min(), x.max()
    if mx - mn < 1e-6:
        return np.zeros_like(x, dtype=np.float32)
    return (x - mn) / (mx - mn)


def synth_one(rng, label):
    t = np.arange(WIN) / FS
    if label == 0:      # normal 60-90 bpm
        bpm = rng.uniform(60, 90)
    elif label == 1:    # tachy 110-150 bpm
        bpm = rng.uniform(110, 150)
    else:               # noisy
        bpm = rng.uniform(60, 120)
    f = bpm / 60.0
    phase = rng.uniform(0, 2 * np.pi)
    # simple PPG-like waveform: systolic peak + dicrotic bump
    base = 0.6 * np.sin(2 * np.pi * f * t + phase)
    base += 0.25 * np.sin(2 * np.pi * 2 * f * t + phase + 0.8)
    base += 0.05 * np.sin(2 * np.pi * 3 * f * t + phase)
    # add baseline wander
    base += 0.1 * np.sin(2 * np.pi * rng.uniform(0.1, 0.5) * t + rng.uniform(0, 6))
    # noise
    noise = rng.normal(0, 0.03 if label != 2 else 0.18, size=WIN)
    if label == 2:
        # motion spikes/dropouts
        for _ in range(rng.integers(1, 5)):
            i = int(rng.integers(0, WIN))
            base[i:min(WIN, i+int(rng.integers(2, 15)))] += rng.uniform(-1.0, 1.0)
    x = _norm01(base + noise)
    return x.astype(np.float32)


def make_synthetic(n_per_class=1200, seed=42):
    rng = np.random.default_rng(seed)
    xs, ys = [], []
    for label in range(len(CLASSES)):
        for _ in range(n_per_class):
            xs.append(synth_one(rng, label))
            ys.append(label)
    x = np.array(xs, dtype=np.float32)[..., None]
    y = np.array(ys, dtype=np.int64)
    idx = rng.permutation(len(y))
    return x[idx], y[idx]


def load_kaggle_csv(path):
    # UCI/Kaggle PPG_Dataset.csv: numeric features + 'Label' column
    import csv
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        for row in r:
            rows.append(row)
    if not rows:
        raise SystemExit("CSV empty")
    label_key = None
    for k in rows[0].keys():
        if k.strip().lower() in ("label", "target", "class"):
            label_key = k
            break
    if label_key is None:
        raise SystemExit("No Label/target column found. Columns: " + str(list(rows[0].keys())[:10]))
    feat_keys = [k for k in rows[0].keys() if k != label_key]
    xs, ys = [], []
    for row in rows:
        try:
            vals = [float(row[k]) for k in feat_keys]
        except ValueError:
            continue
        lab = row[label_key].strip()
        y = 0 if lab.lower() in ("0", "normal", "n") else 1
        v = np.array(vals, dtype=np.float32)
        # resample/crop/pad to WIN
        if len(v) >= WIN:
            # center crop
            s = (len(v) - WIN) // 2
            v = v[s:s+WIN]
        else:
            v = np.pad(v, (0, WIN-len(v)))
        xs.append(_norm01(v))
        ys.append(y)
    x = np.array(xs, dtype=np.float32)[..., None]
    y = np.array(ys, dtype=np.int64)
    # binary classes
    return x, y, ["normal", "abnormal"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["synthetic", "kaggle_csv"], default="synthetic")
    ap.add_argument("--csv", help="Path to PPG_Dataset.csv (for kaggle_csv)")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--n_per_class", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    if args.source == "synthetic":
        x, y = make_synthetic(args.n_per_class, args.seed)
        classes = CLASSES
    else:
        if not args.csv:
            raise SystemExit("--csv is required for --source kaggle_csv")
        x, y, classes = load_kaggle_csv(args.csv)

    rng = np.random.default_rng(args.seed)
    idx = rng.permutation(len(y))
    x, y = x[idx], y[idx]
    n_test = max(1, int(len(y) * 0.2))
    x_test, y_test = x[:n_test], y[:n_test]
    x_train, y_train = x[n_test:], y[n_test:]

    np.savez(out / "ppg_train.npz", x=x_train, y=y_train)
    np.savez(out / "ppg_test.npz", x=x_test, y=y_test)
    np.savez(out / "ppg_meta.npz", class_names=np.array(classes), fs=FS, window=WIN)
    print("saved:", out / "ppg_train.npz", out / "ppg_test.npz")
    print("train:", x_train.shape, y_train.shape, "test:", x_test.shape, y_test.shape)
    print("classes:", classes)
    for i, c in enumerate(classes):
        print(f"  {i} {c}: train={(y_train==i).sum()} test={(y_test==i).sum()}")


if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
