<<<<<<< HEAD
#!/usr/bin/env python3
import argparse, time
import numpy as np
try:
    import serial
except Exception:
    raise SystemExit("pyserial required: pip install pyserial")

DEFAULT_SCALE = 0.003921568859368563  # 1/255
DEFAULT_ZP = -128

def quantize(x_float01, scale, zp):
    q = np.round(x_float01 / scale + zp)
    return np.clip(q, -128, 127).astype(np.int8)

def send_one(ser, payload):
    ser.reset_input_buffer()
    ser.reset_output_buffer()
    ser.write(b"\xAA\x55" + payload)
    ser.flush()
    t0 = time.time()
    line = ser.readline().decode(errors="replace").strip()
    dt = (time.time() - t0) * 1000
    return line, dt

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--test_npz", default="ppg_test.npz")
    ap.add_argument("--n", type=int, default=100, help="number of samples")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--scale", type=float, default=DEFAULT_SCALE)
    ap.add_argument("--zp", type=int, default=DEFAULT_ZP)
    ap.add_argument("--timeout", type=float, default=2.0)
    args = ap.parse_args()

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)
    y = d["y"].astype(np.int64)
    idxs = np.arange(args.start, min(len(x), args.start + args.n))
    if args.shuffle:
        np.random.shuffle(idxs)

    ok = total = err = 0
    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = args.baud
    ser.timeout = args.timeout
    ser.write_timeout = 2.0
    ser.dtr = False
    ser.rts = False
    ser.open()
    try:
        time.sleep(0.2)
        ser.reset_input_buffer()
        for i in idxs:
            payload = quantize(x[i].reshape(-1), args.scale, args.zp).tobytes()
            line, dt = send_one(ser, payload)
            pred = None
            if line.startswith("R,"):
                parts = line.split(",")
                if len(parts) >= 3:
                    pred = int(parts[1])
            label = int(y[i])
            total += 1
            if pred is None:
                err += 1
                print(f"[{i}] label={label} pred=None NG {dt:.1f}ms resp={line!r}")
            else:
                good = (pred == label)
                ok += int(good)
                print(f"[{i}] label={label} pred={pred} {'OK' if good else 'NG'} {dt:.1f}ms")
    finally:
        ser.close()

    print(f"result: {ok}/{total} correct, errors={err}, accuracy={ok/total*100:.2f}%")

if __name__ == "__main__":
    main()
=======
#!/usr/bin/env python3
import argparse, time
import numpy as np
try:
    import serial
except Exception:
    raise SystemExit("pyserial required: pip install pyserial")

DEFAULT_SCALE = 0.003921568859368563  # 1/255
DEFAULT_ZP = -128

def quantize(x_float01, scale, zp):
    q = np.round(x_float01 / scale + zp)
    return np.clip(q, -128, 127).astype(np.int8)

def send_one(ser, payload):
    ser.reset_input_buffer()
    ser.reset_output_buffer()
    ser.write(b"\xAA\x55" + payload)
    ser.flush()
    t0 = time.time()
    line = ser.readline().decode(errors="replace").strip()
    dt = (time.time() - t0) * 1000
    return line, dt

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--test_npz", default="ppg_test.npz")
    ap.add_argument("--n", type=int, default=100, help="number of samples")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--scale", type=float, default=DEFAULT_SCALE)
    ap.add_argument("--zp", type=int, default=DEFAULT_ZP)
    ap.add_argument("--timeout", type=float, default=2.0)
    args = ap.parse_args()

    d = np.load(args.test_npz, allow_pickle=True)
    x = d["x"].astype(np.float32)
    y = d["y"].astype(np.int64)
    idxs = np.arange(args.start, min(len(x), args.start + args.n))
    if args.shuffle:
        np.random.shuffle(idxs)

    ok = total = err = 0
    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = args.baud
    ser.timeout = args.timeout
    ser.write_timeout = 2.0
    ser.dtr = False
    ser.rts = False
    ser.open()
    try:
        time.sleep(0.2)
        ser.reset_input_buffer()
        for i in idxs:
            payload = quantize(x[i].reshape(-1), args.scale, args.zp).tobytes()
            line, dt = send_one(ser, payload)
            pred = None
            if line.startswith("R,"):
                parts = line.split(",")
                if len(parts) >= 3:
                    pred = int(parts[1])
            label = int(y[i])
            total += 1
            if pred is None:
                err += 1
                print(f"[{i}] label={label} pred=None NG {dt:.1f}ms resp={line!r}")
            else:
                good = (pred == label)
                ok += int(good)
                print(f"[{i}] label={label} pred={pred} {'OK' if good else 'NG'} {dt:.1f}ms")
    finally:
        ser.close()

    print(f"result: {ok}/{total} correct, errors={err}, accuracy={ok/total*100:.2f}%")

if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
