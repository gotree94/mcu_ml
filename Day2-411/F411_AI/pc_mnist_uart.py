#!/usr/bin/env python3
"""
Send one MNIST image to STM32 NUCLEO-F411RE (X-CUBE-AI) over UART and print prediction.

Protocol:
  PC  -> MCU: 0xAA 0x55 + 784 bytes int8 (28x28, row-major)
  MCU -> PC:  R,<digit>,<score_x1000>\r\n

Usage examples:
  python pc_mnist_uart.py --port COM5 --random
  python pc_mnist_uart.py --port COM5 --index 7
  python pc_mnist_uart.py --port COM5 --image mydigit.png
  python pc_mnist_uart.py --port COM5 --image mydigit.png --show

Notes:
- Image is resized to 28x28 grayscale, normalized to [0,1], then quantized with
  the same params as mnist_int8_quantized.tflite (scale=1/255, zero_point=-128).
- For best results use a white digit on black background (MNIST style).
"""
import argparse
import struct
import sys
import time

import numpy as np

try:
    import serial
except Exception:
    print("pyserial is required: pip install pyserial", file=sys.stderr)
    raise

SCALE = 0.003921568859368563
ZERO_POINT = -128


def quantize_u8_to_int8(img_u8: np.ndarray) -> np.ndarray:
    x = img_u8.astype(np.float32) / 255.0
    q = np.round(x / SCALE + ZERO_POINT)
    return np.clip(q, -128, 127).astype(np.int8)


def load_from_mnist(index: int | None, random: bool) -> tuple[np.ndarray, int | None]:
    from tensorflow.keras.datasets import mnist
    (_, _), (x_test, y_test) = mnist.load_data()
    if random or index is None:
        idx = int(np.random.randint(0, len(x_test)))
    else:
        idx = int(index)
    return x_test[idx], int(y_test[idx])


def load_from_image(path: str, invert: bool) -> np.ndarray:
    from PIL import Image, ImageOps
    img = Image.open(path).convert("L")
    if invert:
        img = ImageOps.invert(img)
    img = img.resize((28, 28), Image.LANCZOS)
    return np.array(img, dtype=np.uint8)


def show_ascii(img_u8: np.ndarray) -> None:
    chars = " .:-=+*#%@"
    for row in img_u8:
        print("".join(chars[min(9, int(p) * 10 // 256)] for p in row))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True, help="COM port, e.g. COM5")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--image", help="Path to image file (png/jpg/bmp)")
    ap.add_argument("--index", type=int, help="MNIST test index (0-9999)")
    ap.add_argument("--random", action="store_true", help="Pick random MNIST sample")
    ap.add_argument("--invert", action="store_true", help="Invert image colors")
    ap.add_argument("--show", action="store_true", help="Print ASCII preview")
    ap.add_argument("--timeout", type=float, default=2.0)
    args = ap.parse_args()

    label = None
    if args.image:
        img = load_from_image(args.image, args.invert)
        src = args.image
    else:
        img, label = load_from_mnist(args.index, args.random)
        src = f"MNIST test idx (label={label})"

    if args.show:
        show_ascii(img)

    payload = quantize_u8_to_int8(img).reshape(-1).tobytes()
    assert len(payload) == 784
    frame = b"\xAA\x55" + payload

    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = args.baud
    ser.timeout = args.timeout
    ser.write_timeout = 2.0
    # NUCLEO ST-LINK VCP toggles DTR/RTS on open which can reset MCU.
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

    print(f"source: {src}")
    if line.startswith("R,"):
        parts = line.split(",")
        if len(parts) >= 3:
            digit = parts[1]
            score = int(parts[2]) / 1000.0
            print(f"pred : {digit} (score~{score:.3f})  pc_roundtrip={dt:.1f}ms")
            if label is not None:
                print(f"label: {label}  {'OK' if str(label)==digit else 'MISMATCH'}")
        else:
            print(f"resp : {line}")
    else:
        print(f"resp : {line or '(no response)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
