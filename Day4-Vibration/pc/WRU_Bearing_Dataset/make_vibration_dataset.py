<<<<<<< HEAD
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

# Common CWRU 12k/48k Drive End fault file numbers (approx. mapping).
# Classes are grouped for a simple PdM demo: normal / inner / outer.
CWRU_MAP = {
    "normal": {97,98,99,100},
    "inner": {105,106,107,108,169,170,171,172,209,210,211,212,3001,3002,3003,3004},
    "outer": {130,131,132,133,144,145,146,147,150,151,152,153,156,158,159,160,197,198,199,200,
              234,235,236,237,246,247,248,249,258,259,260,261,264,265,266,267,268,269,270,271},
    "ball":  {118,119,120,121,185,186,187,188,222,223,224,225},
}

def _pick_signal(mat: dict):
    # Prefer Drive End accelerometer
    keys = [k for k in mat.keys() if not k.startswith("__")]
    for suffix in ["_DE_time", "_FE_time", "_BA_time"]:
        for k in keys:
            if k.endswith(suffix):
                return np.asarray(mat[k]).reshape(-1).astype(np.float32)
    # fallback: first numeric vector
    for k in keys:
        v = np.asarray(mat[k])
        if v.ndim >= 1 and v.size > 1024 and np.issubdtype(v.dtype, np.number):
            return v.reshape(-1).astype(np.float32)
    raise ValueError(f"no signal key found in {keys[:10]}")

def load_cwru_mat(mat_dir: Path, window=WINDOW, step=None, classes=("normal","inner","outer"), max_per_file=400):
    try:
        import scipy.io as sio
    except Exception as e:
        raise SystemExit(f"scipy required for .mat: {e}\ninstall: pip install scipy")
    if step is None:
        step = window // 2
    name_to_id = {n:i for i,n in enumerate(classes)}
    xs, ys = [], []
    used_files = []
    ignored = []
    for f in sorted(mat_dir.glob("*.mat")):
        try:
            num = int(''.join(ch for ch in f.stem if ch.isdigit()))
        except Exception:
            ignored.append(f.name)
            continue
        label = None
        for cls in classes:
            if num in CWRU_MAP.get(cls, set()):
                label = cls
                break
        if label is None:
            ignored.append(f.name)
            continue
        mat = sio.loadmat(f)
        sig = _pick_signal(mat)
        sig = sig.astype(np.float32)
        # normalize per-file
        sig = sig - np.mean(sig)
        mx = np.max(np.abs(sig)) + 1e-6
        sig = sig / mx
        count = 0
        for start in range(0, len(sig) - window + 1, step):
            win = sig[start:start+window]
            # scale to 0..1 like training pipeline
            win = np.clip((win / 2.0) + 0.5, 0.0, 1.0)
            xs.append(win)
            ys.append(name_to_id[label])
            count += 1
            if count >= max_per_file:
                break
        used_files.append((f.name, label, count))
    if not xs:
        raise SystemExit("No CWRU .mat files matched. Check --mat_dir and class mapping (see CWRU_MAP).")
    print("used files:")
    for n,l,c in used_files:
        print(f"  {n}: {l} windows={c}")
    if ignored:
        print(f"ignored/unmapped files ({len(ignored)}): {', '.join(ignored[:20])}{' ...' if len(ignored)>20 else ''}")
        print("  -> edit CWRU_MAP in make_vibration_dataset.py if these should be included")
    return np.array(xs, dtype=np.float32), np.array(ys, dtype=np.int64), list(classes)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["synthetic", "csv", "cwru_mat"], default="synthetic")
    ap.add_argument("--csv", default="")
    ap.add_argument("--mat_dir", default="", help="folder containing CWRU .mat files (e.g. archive)")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--n_per_class", type=int, default=1200)
    ap.add_argument("--window", type=int, default=WINDOW)
    ap.add_argument("--step", type=int, default=128, help="window step for cwru_mat")
    ap.add_argument("--max_per_file", type=int, default=300, help="max windows per .mat file")
    ap.add_argument("--classes", default="normal,inner,outer", help="comma list for cwru_mat")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
    class_names = CLASS_NAMES
    if args.source == "synthetic":
        x, y = make_synthetic(args.n_per_class, args.window, seed=args.seed)
        x = norm01(x)[..., None]
    elif args.source == "csv":
        if not args.csv: raise SystemExit("--csv required")
        x, y = load_csv(Path(args.csv), args.window)
        x = norm01(x)[..., None]
    else:
        if not args.mat_dir: raise SystemExit("--mat_dir required for cwru_mat")
        class_names = [s.strip() for s in args.classes.split(",") if s.strip()]
        x, y, class_names = load_cwru_mat(Path(args.mat_dir), window=args.window, step=args.step, classes=tuple(class_names), max_per_file=args.max_per_file)
        x = x[..., None]

    rng = np.random.default_rng(args.seed)
    idx = rng.permutation(len(x))
    x, y = x[idx], y[idx]
    n_test = max(1, int(len(x)*0.2))
    x_test, y_test = x[:n_test], y[:n_test]
    x_train, y_train = x[n_test:], y[n_test:]

    np.savez(out/"vib_train.npz", x=x_train, y=y_train, class_names=np.array(class_names))
    np.savez(out/"vib_test.npz", x=x_test, y=y_test, class_names=np.array(class_names))
    print("saved:", out/"vib_train.npz", out/"vib_test.npz")
    print("train:", x_train.shape, y_train.shape, "test:", x_test.shape, y_test.shape)
    print("classes:", class_names)
    for i,n in enumerate(class_names):
        print(f"  {i} {n}: train={(y_train==i).sum()} test={(y_test==i).sum()}")

if __name__ == "__main__":
    main()
=======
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

# Common CWRU 12k/48k Drive End fault file numbers (approx. mapping).
# Classes are grouped for a simple PdM demo: normal / inner / outer.
CWRU_MAP = {
    "normal": {97,98,99,100},
    "inner": {105,106,107,108,169,170,171,172,209,210,211,212,3001,3002,3003,3004},
    "outer": {130,131,132,133,144,145,146,147,150,151,152,153,156,158,159,160,197,198,199,200,
              234,235,236,237,246,247,248,249,258,259,260,261,264,265,266,267,268,269,270,271},
    "ball":  {118,119,120,121,185,186,187,188,222,223,224,225},
}

def _pick_signal(mat: dict):
    # Prefer Drive End accelerometer
    keys = [k for k in mat.keys() if not k.startswith("__")]
    for suffix in ["_DE_time", "_FE_time", "_BA_time"]:
        for k in keys:
            if k.endswith(suffix):
                return np.asarray(mat[k]).reshape(-1).astype(np.float32)
    # fallback: first numeric vector
    for k in keys:
        v = np.asarray(mat[k])
        if v.ndim >= 1 and v.size > 1024 and np.issubdtype(v.dtype, np.number):
            return v.reshape(-1).astype(np.float32)
    raise ValueError(f"no signal key found in {keys[:10]}")

def load_cwru_mat(mat_dir: Path, window=WINDOW, step=None, classes=("normal","inner","outer"), max_per_file=400):
    try:
        import scipy.io as sio
    except Exception as e:
        raise SystemExit(f"scipy required for .mat: {e}\ninstall: pip install scipy")
    if step is None:
        step = window // 2
    name_to_id = {n:i for i,n in enumerate(classes)}
    xs, ys = [], []
    used_files = []
    ignored = []
    for f in sorted(mat_dir.glob("*.mat")):
        try:
            num = int(''.join(ch for ch in f.stem if ch.isdigit()))
        except Exception:
            ignored.append(f.name)
            continue
        label = None
        for cls in classes:
            if num in CWRU_MAP.get(cls, set()):
                label = cls
                break
        if label is None:
            ignored.append(f.name)
            continue
        mat = sio.loadmat(f)
        sig = _pick_signal(mat)
        sig = sig.astype(np.float32)
        # normalize per-file
        sig = sig - np.mean(sig)
        mx = np.max(np.abs(sig)) + 1e-6
        sig = sig / mx
        count = 0
        for start in range(0, len(sig) - window + 1, step):
            win = sig[start:start+window]
            # scale to 0..1 like training pipeline
            win = np.clip((win / 2.0) + 0.5, 0.0, 1.0)
            xs.append(win)
            ys.append(name_to_id[label])
            count += 1
            if count >= max_per_file:
                break
        used_files.append((f.name, label, count))
    if not xs:
        raise SystemExit("No CWRU .mat files matched. Check --mat_dir and class mapping (see CWRU_MAP).")
    print("used files:")
    for n,l,c in used_files:
        print(f"  {n}: {l} windows={c}")
    if ignored:
        print(f"ignored/unmapped files ({len(ignored)}): {', '.join(ignored[:20])}{' ...' if len(ignored)>20 else ''}")
        print("  -> edit CWRU_MAP in make_vibration_dataset.py if these should be included")
    return np.array(xs, dtype=np.float32), np.array(ys, dtype=np.int64), list(classes)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["synthetic", "csv", "cwru_mat"], default="synthetic")
    ap.add_argument("--csv", default="")
    ap.add_argument("--mat_dir", default="", help="folder containing CWRU .mat files (e.g. archive)")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--n_per_class", type=int, default=1200)
    ap.add_argument("--window", type=int, default=WINDOW)
    ap.add_argument("--step", type=int, default=128, help="window step for cwru_mat")
    ap.add_argument("--max_per_file", type=int, default=300, help="max windows per .mat file")
    ap.add_argument("--classes", default="normal,inner,outer", help="comma list for cwru_mat")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
    class_names = CLASS_NAMES
    if args.source == "synthetic":
        x, y = make_synthetic(args.n_per_class, args.window, seed=args.seed)
        x = norm01(x)[..., None]
    elif args.source == "csv":
        if not args.csv: raise SystemExit("--csv required")
        x, y = load_csv(Path(args.csv), args.window)
        x = norm01(x)[..., None]
    else:
        if not args.mat_dir: raise SystemExit("--mat_dir required for cwru_mat")
        class_names = [s.strip() for s in args.classes.split(",") if s.strip()]
        x, y, class_names = load_cwru_mat(Path(args.mat_dir), window=args.window, step=args.step, classes=tuple(class_names), max_per_file=args.max_per_file)
        x = x[..., None]

    rng = np.random.default_rng(args.seed)
    idx = rng.permutation(len(x))
    x, y = x[idx], y[idx]
    n_test = max(1, int(len(x)*0.2))
    x_test, y_test = x[:n_test], y[:n_test]
    x_train, y_train = x[n_test:], y[n_test:]

    np.savez(out/"vib_train.npz", x=x_train, y=y_train, class_names=np.array(class_names))
    np.savez(out/"vib_test.npz", x=x_test, y=y_test, class_names=np.array(class_names))
    print("saved:", out/"vib_train.npz", out/"vib_test.npz")
    print("train:", x_train.shape, y_train.shape, "test:", x_test.shape, y_test.shape)
    print("classes:", class_names)
    for i,n in enumerate(class_names):
        print(f"  {i} {n}: train={(y_train==i).sum()} test={(y_test==i).sum()}")

if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
