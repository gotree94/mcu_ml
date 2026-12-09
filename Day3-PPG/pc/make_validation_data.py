<<<<<<< HEAD
#!/usr/bin/env python3
"""Make X-CUBE-AI validation npz for PPG int8 model."""
import argparse
from pathlib import Path
import numpy as np
import tensorflow as tf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tflite", default="ppg_int8.tflite")
    ap.add_argument("--test_npz", default="ppg_test.npz")
    ap.add_argument("--out", default="validation_ppg_int8.npz")
    ap.add_argument("--n", type=int, default=200)
    args = ap.parse_args()

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)[:args.n]   # [N,200,1], 0..1
    y = d["y"].astype(np.int64)[:args.n]
    y_oh = np.eye(int(y.max()) + 1, dtype=np.float32)[y]

    interp = tf.lite.Interpreter(model_path=args.tflite)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    q = inp.get("quantization", (1.0, 0))
    if isinstance(q, dict):
        scale = float(q["scales"][0]); zp = int(q["zero_points"][0])
    else:
        scale, zp = float(q[0]), int(q[1])
    xq = np.round(x / scale + zp).clip(-128, 127).astype(np.int8)

    np.savez(args.out, x_test=xq, y_test=y_oh)
    print("saved", args.out)
    print("x:", xq.shape, xq.dtype, "y:", y_oh.shape)
    print("scale:", scale, "zp:", zp)


if __name__ == "__main__":
    main()
=======
#!/usr/bin/env python3
"""Make X-CUBE-AI validation npz for PPG int8 model."""
import argparse
from pathlib import Path
import numpy as np
import tensorflow as tf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tflite", default="ppg_int8.tflite")
    ap.add_argument("--test_npz", default="ppg_test.npz")
    ap.add_argument("--out", default="validation_ppg_int8.npz")
    ap.add_argument("--n", type=int, default=200)
    args = ap.parse_args()

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)[:args.n]   # [N,200,1], 0..1
    y = d["y"].astype(np.int64)[:args.n]
    y_oh = np.eye(int(y.max()) + 1, dtype=np.float32)[y]

    interp = tf.lite.Interpreter(model_path=args.tflite)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    q = inp.get("quantization", (1.0, 0))
    if isinstance(q, dict):
        scale = float(q["scales"][0]); zp = int(q["zero_points"][0])
    else:
        scale, zp = float(q[0]), int(q[1])
    xq = np.round(x / scale + zp).clip(-128, 127).astype(np.int8)

    np.savez(args.out, x_test=xq, y_test=y_oh)
    print("saved", args.out)
    print("x:", xq.shape, xq.dtype, "y:", y_oh.shape)
    print("scale:", scale, "zp:", zp)


if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
