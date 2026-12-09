<<<<<<< HEAD
#!/usr/bin/env python3
import argparse
from pathlib import Path
import numpy as np

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tflite", default="vib_int8.tflite")
    ap.add_argument("--test_npz", default="vib_test.npz")
    ap.add_argument("--out", default="validation_vib_int8.npz")
    ap.add_argument("--n", type=int, default=200)
    args = ap.parse_args()

    try:
        import tensorflow as tf
    except Exception as e:
        raise SystemExit(f"tensorflow required: {e}")

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)
    y = d["y"].astype(np.int64)
    n = min(args.n, len(x))
    x = x[:n]; y = y[:n]

    interp = tf.lite.Interpreter(model_path=args.tflite)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    scale, zp = inp["quantization"]
    if scale == 0:
        scale, zp = 1.0, 0
    q = np.round(x / scale + zp).clip(-128,127).astype(np.int8)
    np.savez(args.out, x=q, y=y)
    print("saved", args.out)
    print("x:", q.shape, q.dtype, "y:", y.shape)
    print("scale:", scale, "zp:", zp)

if __name__ == "__main__":
    main()
=======
#!/usr/bin/env python3
import argparse
from pathlib import Path
import numpy as np

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tflite", default="vib_int8.tflite")
    ap.add_argument("--test_npz", default="vib_test.npz")
    ap.add_argument("--out", default="validation_vib_int8.npz")
    ap.add_argument("--n", type=int, default=200)
    args = ap.parse_args()

    try:
        import tensorflow as tf
    except Exception as e:
        raise SystemExit(f"tensorflow required: {e}")

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)
    y = d["y"].astype(np.int64)
    n = min(args.n, len(x))
    x = x[:n]; y = y[:n]

    interp = tf.lite.Interpreter(model_path=args.tflite)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    scale, zp = inp["quantization"]
    if scale == 0:
        scale, zp = 1.0, 0
    q = np.round(x / scale + zp).clip(-128,127).astype(np.int8)
    np.savez(args.out, x=q, y=y)
    print("saved", args.out)
    print("x:", q.shape, q.dtype, "y:", y.shape)
    print("scale:", scale, "zp:", zp)

if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
