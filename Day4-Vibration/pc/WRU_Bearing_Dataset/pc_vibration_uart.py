<<<<<<< HEAD
#!/usr/bin/env python3
import argparse, time
from pathlib import Path
import numpy as np
try:
    import serial
except Exception:
    raise SystemExit("pyserial required: pip install pyserial")

DEFAULT_SCALE = 0.003921568859368563
DEFAULT_ZP = -128
DEFAULT_CLASS_NAMES = ["normal","unbalance","bearing"]

def quantize(x_float01, scale, zp):
    q = np.round(x_float01 / scale + zp)
    return np.clip(q, -128, 127).astype(np.int8)

def show_ascii(x):
    x = x.reshape(-1)
    w = 72; h = 10
    xs = np.linspace(0, len(x)-1, w).astype(int)
    ys = x[xs]
    ymin, ymax = float(ys.min()), float(ys.max())
    if ymax - ymin < 1e-6: ymax = ymin + 1e-6
    rows = [[" "]*w for _ in range(h)]
    for i,v in enumerate(ys):
        r = int((1 - (v-ymin)/(ymax-ymin))*(h-1))
        rows[r][i] = "*"
    print()
    for row in rows: print("".join(row))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--test_npz", default="vib_test.npz")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--random", action="store_true")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--scale", type=float, default=DEFAULT_SCALE)
    ap.add_argument("--zp", type=int, default=DEFAULT_ZP)
    ap.add_argument("--timeout", type=float, default=2.0)
    args = ap.parse_args()

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)
    y = d["y"].astype(np.int64) if "y" in d else None
    class_names = [str(x) for x in d["class_names"].tolist()] if "class_names" in d.files else DEFAULT_CLASS_NAMES
    idx = int(np.random.randint(0, len(x))) if args.random else args.index
    sample = x[idx].reshape(-1)
    payload = quantize(sample, args.scale, args.zp).tobytes()
    if args.show: show_ascii(sample)

    ser = serial.Serial()
    ser.port = args.port; ser.baudrate = args.baud; ser.timeout = args.timeout; ser.write_timeout = 2.0
    ser.dtr = False; ser.rts = False; ser.open()
    try:
        time.sleep(0.2); ser.reset_input_buffer(); ser.reset_output_buffer()
        t0 = time.time()
        ser.write(b"\xAA\x55" + payload); ser.flush()
        line = ser.readline().decode(errors="replace").strip()
        dt = (time.time()-t0)*1000
    finally:
        ser.close()

    label = int(y[idx]) if y is not None else None
    print(f"source: {Path(args.test_npz).name}[{idx}] label={label} bytes={len(payload)}")
    pred = None
    if line.startswith("R,"):
        parts = line.split(",")
        if len(parts) >= 3:
            pred = int(parts[1]); score = int(parts[2])/1000.0
            name = class_names[pred] if pred < len(class_names) else str(pred)
            print(f"pred : {pred}({name}) (score~{score:.3f})  pc_roundtrip={dt:.1f}ms")
    if pred is None:
        print(f"raw  : {line!r}  pc_roundtrip={dt:.1f}ms")
    if label is not None and pred is not None:
        print(f"label: {label}  {'OK' if label==pred else 'NG'}")

if __name__ == "__main__":
    main()
=======
#!/usr/bin/env python3
import argparse, time
from pathlib import Path
import numpy as np
try:
    import serial
except Exception:
    raise SystemExit("pyserial required: pip install pyserial")

DEFAULT_SCALE = 0.003921568859368563
DEFAULT_ZP = -128
DEFAULT_CLASS_NAMES = ["normal","unbalance","bearing"]

def quantize(x_float01, scale, zp):
    q = np.round(x_float01 / scale + zp)
    return np.clip(q, -128, 127).astype(np.int8)

def show_ascii(x):
    x = x.reshape(-1)
    w = 72; h = 10
    xs = np.linspace(0, len(x)-1, w).astype(int)
    ys = x[xs]
    ymin, ymax = float(ys.min()), float(ys.max())
    if ymax - ymin < 1e-6: ymax = ymin + 1e-6
    rows = [[" "]*w for _ in range(h)]
    for i,v in enumerate(ys):
        r = int((1 - (v-ymin)/(ymax-ymin))*(h-1))
        rows[r][i] = "*"
    print()
    for row in rows: print("".join(row))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--test_npz", default="vib_test.npz")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--random", action="store_true")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--scale", type=float, default=DEFAULT_SCALE)
    ap.add_argument("--zp", type=int, default=DEFAULT_ZP)
    ap.add_argument("--timeout", type=float, default=2.0)
    args = ap.parse_args()

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)
    y = d["y"].astype(np.int64) if "y" in d else None
    class_names = [str(x) for x in d["class_names"].tolist()] if "class_names" in d.files else DEFAULT_CLASS_NAMES
    idx = int(np.random.randint(0, len(x))) if args.random else args.index
    sample = x[idx].reshape(-1)
    payload = quantize(sample, args.scale, args.zp).tobytes()
    if args.show: show_ascii(sample)

    ser = serial.Serial()
    ser.port = args.port; ser.baudrate = args.baud; ser.timeout = args.timeout; ser.write_timeout = 2.0
    ser.dtr = False; ser.rts = False; ser.open()
    try:
        time.sleep(0.2); ser.reset_input_buffer(); ser.reset_output_buffer()
        t0 = time.time()
        ser.write(b"\xAA\x55" + payload); ser.flush()
        line = ser.readline().decode(errors="replace").strip()
        dt = (time.time()-t0)*1000
    finally:
        ser.close()

    label = int(y[idx]) if y is not None else None
    print(f"source: {Path(args.test_npz).name}[{idx}] label={label} bytes={len(payload)}")
    pred = None
    if line.startswith("R,"):
        parts = line.split(",")
        if len(parts) >= 3:
            pred = int(parts[1]); score = int(parts[2])/1000.0
            name = class_names[pred] if pred < len(class_names) else str(pred)
            print(f"pred : {pred}({name}) (score~{score:.3f})  pc_roundtrip={dt:.1f}ms")
    if pred is None:
        print(f"raw  : {line!r}  pc_roundtrip={dt:.1f}ms")
    if label is not None and pred is not None:
        print(f"label: {label}  {'OK' if label==pred else 'NG'}")

if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
