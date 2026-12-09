<<<<<<< HEAD
#!/usr/bin/env python3
"""Send one PPG window to NUCLEO-F411RE (X-CUBE-AI) over UART.

Protocol:
  PC  -> MCU: 0xAA 0x55 + <N> bytes int8 (N = model input size, e.g. 200)
  MCU -> PC:  R,<class>,<score_x1000>\r\n

Usage:
  python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show
  python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --index 0
"""
import argparse, sys, time
import numpy as np

try:
    import serial
except Exception:
    print("pyserial is required: pip install pyserial", file=sys.stderr)
    raise

# default for ppg_int8.tflite created by train_ppg_tflite.py
DEFAULT_SCALE = 0.003921568859368563  # 1/255
DEFAULT_ZP = -128


def quantize(x_float01: np.ndarray, scale: float, zp: int) -> np.ndarray:
    q = np.round(x_float01 / scale + zp)
    return np.clip(q, -128, 127).astype(np.int8)


def show_ascii(x):
    # x: (200,) float 0..1
    h = 12
    cols = 80
    idx = np.linspace(0, len(x)-1, cols).astype(int)
    v = x[idx]
    rows = []
    for r in range(h):
        thr = 1.0 - (r/(h-1))
        rows.append(''.join('*' if vv >= thr else ' ' for vv in v))
    print('\n'.join(rows))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--test_npz", default="ppg_test.npz")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--random", action="store_true")
    ap.add_argument("--scale", type=float, default=DEFAULT_SCALE)
    ap.add_argument("--zp", type=int, default=DEFAULT_ZP)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--timeout", type=float, default=2.0)
    args = ap.parse_args()

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)  # [N,WIN,1]
    y = d["y"].astype(np.int64)
    i = int(np.random.randint(0, len(x))) if args.random else int(args.index)
    sig = x[i].reshape(-1)
    label = int(y[i])

    if args.show:
        show_ascii(sig)

    payload = quantize(sig, args.scale, args.zp).tobytes()
    frame = b"\xAA\x55" + payload

    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = args.baud
    ser.timeout = args.timeout
    ser.write_timeout = 2.0
    ser.dtr = False
    ser.rts = False
    ser.open()
    try:
        ser.reset_input_buffer()
        ser.reset_output_buffer()
        time.sleep(0.05)
        ser.write(frame)
        ser.flush()
        t0 = time.time()
        line = ser.readline().decode(errors="replace").strip()
        dt = (time.time() - t0) * 1000
    finally:
        ser.close()

    print(f"source: {args.test_npz}[{i}] label={label} bytes={len(payload)}")
    if line.startswith("R,"):
        parts = line.split(",")
        if len(parts) >= 3:
            pred = int(parts[1]); score = int(parts[2]) / 1000.0
            print(f"pred : {pred} (score~{score:.3f})  pc_roundtrip={dt:.1f}ms")
            print(f"label: {label}  {'OK' if pred==label else 'MISMATCH'}")
        else:
            print(f"resp : {line}")
    else:
        print(f"resp : {line or '(no response)'}")


if __name__ == "__main__":
    main()
=======
#!/usr/bin/env python3
"""Send one PPG window to NUCLEO-F411RE (X-CUBE-AI) over UART.

Protocol:
  PC  -> MCU: 0xAA 0x55 + <N> bytes int8 (N = model input size, e.g. 200)
  MCU -> PC:  R,<class>,<score_x1000>\r\n

Usage:
  python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show
  python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --index 0
"""
import argparse, sys, time
import numpy as np

try:
    import serial
except Exception:
    print("pyserial is required: pip install pyserial", file=sys.stderr)
    raise

# default for ppg_int8.tflite created by train_ppg_tflite.py
DEFAULT_SCALE = 0.003921568859368563  # 1/255
DEFAULT_ZP = -128


def quantize(x_float01: np.ndarray, scale: float, zp: int) -> np.ndarray:
    q = np.round(x_float01 / scale + zp)
    return np.clip(q, -128, 127).astype(np.int8)


def show_ascii(x):
    # x: (200,) float 0..1
    h = 12
    cols = 80
    idx = np.linspace(0, len(x)-1, cols).astype(int)
    v = x[idx]
    rows = []
    for r in range(h):
        thr = 1.0 - (r/(h-1))
        rows.append(''.join('*' if vv >= thr else ' ' for vv in v))
    print('\n'.join(rows))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--test_npz", default="ppg_test.npz")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--random", action="store_true")
    ap.add_argument("--scale", type=float, default=DEFAULT_SCALE)
    ap.add_argument("--zp", type=int, default=DEFAULT_ZP)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--timeout", type=float, default=2.0)
    args = ap.parse_args()

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)  # [N,WIN,1]
    y = d["y"].astype(np.int64)
    i = int(np.random.randint(0, len(x))) if args.random else int(args.index)
    sig = x[i].reshape(-1)
    label = int(y[i])

    if args.show:
        show_ascii(sig)

    payload = quantize(sig, args.scale, args.zp).tobytes()
    frame = b"\xAA\x55" + payload

    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = args.baud
    ser.timeout = args.timeout
    ser.write_timeout = 2.0
    ser.dtr = False
    ser.rts = False
    ser.open()
    try:
        ser.reset_input_buffer()
        ser.reset_output_buffer()
        time.sleep(0.05)
        ser.write(frame)
        ser.flush()
        t0 = time.time()
        line = ser.readline().decode(errors="replace").strip()
        dt = (time.time() - t0) * 1000
    finally:
        ser.close()

    print(f"source: {args.test_npz}[{i}] label={label} bytes={len(payload)}")
    if line.startswith("R,"):
        parts = line.split(",")
        if len(parts) >= 3:
            pred = int(parts[1]); score = int(parts[2]) / 1000.0
            print(f"pred : {pred} (score~{score:.3f})  pc_roundtrip={dt:.1f}ms")
            print(f"label: {label}  {'OK' if pred==label else 'MISMATCH'}")
        else:
            print(f"resp : {line}")
    else:
        print(f"resp : {line or '(no response)'}")


if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
