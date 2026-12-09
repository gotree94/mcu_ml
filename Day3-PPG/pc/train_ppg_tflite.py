<<<<<<< HEAD
#!/usr/bin/env python3
"""Train small 1D CNN on PPG windows and export float32/int8 TFLite."""
import argparse
from pathlib import Path
import numpy as np
import tensorflow as tf


def load_npz(path):
    d = np.load(path, allow_pickle=True)
    return d["x"].astype(np.float32), d["y"].astype(np.int64)


def make_model(win, n_classes):
    inp = tf.keras.Input(shape=(win, 1))
    x = tf.keras.layers.Conv1D(16, 9, padding="same", activation="relu")(inp)
    x = tf.keras.layers.MaxPool1D(2)(x)
    x = tf.keras.layers.Conv1D(32, 7, padding="same", activation="relu")(x)
    x = tf.keras.layers.MaxPool1D(2)(x)
    x = tf.keras.layers.Conv1D(32, 5, padding="same", activation="relu")(x)
    x = tf.keras.layers.GlobalAveragePooling1D()(x)
    x = tf.keras.layers.Dense(32, activation="relu")(x)
    out = tf.keras.layers.Dense(n_classes, activation="softmax")(x)
    return tf.keras.Model(inp, out)


def representative_dataset(x_train):
    # x_train is float32 [0,1]
    for i in range(min(200, len(x_train))):
        yield [x_train[i:i+1]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_dir", default=".")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    x_train, y_train = load_npz(data_dir / "ppg_train.npz")
    x_test, y_test = load_npz(data_dir / "ppg_test.npz")
    meta = np.load(data_dir / "ppg_meta.npz", allow_pickle=True)
    classes = list(meta["class_names"])
    win = x_train.shape[1]
    n_classes = len(classes)

    model = make_model(win, n_classes)
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.summary()
    model.fit(x_train, y_train, validation_data=(x_test, y_test), epochs=args.epochs, batch_size=args.batch)

    loss, acc = model.evaluate(x_test, y_test, verbose=0)
    print(f"test_accuracy={acc:.4f} loss={loss:.4f}")

    # float32 tflite
    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    tfl = conv.convert()
    (out_dir / "ppg_float32.tflite").write_bytes(tfl)

    # int8 tflite (full integer)
    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    conv.optimizations = [tf.lite.Optimize.DEFAULT]
    conv.representative_dataset = lambda: representative_dataset(x_train)
    conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    conv.inference_input_type = tf.int8
    conv.inference_output_type = tf.int8
    tfl_i8 = conv.convert()
    (out_dir / "ppg_int8.tflite").write_bytes(tfl_i8)

    # quick sanity check
    interp = tf.lite.Interpreter(model_content=tfl_i8)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    out = interp.get_output_details()[0]
    scale, zp = inp["quantization"]
    xq = np.round(x_test[:1] / scale + zp).clip(-128, 127).astype(np.int8)
    interp.set_tensor(inp["index"], xq)
    interp.invoke()
    yq = interp.get_tensor(out["index"])
    print("int8 input", inp["shape"], inp["dtype"], inp["quantization"])
    print("int8 output", out["shape"], out["dtype"], out["quantization"])
    print("sample pred", int(np.argmax(yq[0])), "label", int(y_test[0]))
    print("saved:", out_dir / "ppg_float32.tflite", out_dir / "ppg_int8.tflite")


if __name__ == "__main__":
    main()
=======
#!/usr/bin/env python3
"""Train small 1D CNN on PPG windows and export float32/int8 TFLite."""
import argparse
from pathlib import Path
import numpy as np
import tensorflow as tf


def load_npz(path):
    d = np.load(path, allow_pickle=True)
    return d["x"].astype(np.float32), d["y"].astype(np.int64)


def make_model(win, n_classes):
    inp = tf.keras.Input(shape=(win, 1))
    x = tf.keras.layers.Conv1D(16, 9, padding="same", activation="relu")(inp)
    x = tf.keras.layers.MaxPool1D(2)(x)
    x = tf.keras.layers.Conv1D(32, 7, padding="same", activation="relu")(x)
    x = tf.keras.layers.MaxPool1D(2)(x)
    x = tf.keras.layers.Conv1D(32, 5, padding="same", activation="relu")(x)
    x = tf.keras.layers.GlobalAveragePooling1D()(x)
    x = tf.keras.layers.Dense(32, activation="relu")(x)
    out = tf.keras.layers.Dense(n_classes, activation="softmax")(x)
    return tf.keras.Model(inp, out)


def representative_dataset(x_train):
    # x_train is float32 [0,1]
    for i in range(min(200, len(x_train))):
        yield [x_train[i:i+1]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_dir", default=".")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    x_train, y_train = load_npz(data_dir / "ppg_train.npz")
    x_test, y_test = load_npz(data_dir / "ppg_test.npz")
    meta = np.load(data_dir / "ppg_meta.npz", allow_pickle=True)
    classes = list(meta["class_names"])
    win = x_train.shape[1]
    n_classes = len(classes)

    model = make_model(win, n_classes)
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.summary()
    model.fit(x_train, y_train, validation_data=(x_test, y_test), epochs=args.epochs, batch_size=args.batch)

    loss, acc = model.evaluate(x_test, y_test, verbose=0)
    print(f"test_accuracy={acc:.4f} loss={loss:.4f}")

    # float32 tflite
    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    tfl = conv.convert()
    (out_dir / "ppg_float32.tflite").write_bytes(tfl)

    # int8 tflite (full integer)
    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    conv.optimizations = [tf.lite.Optimize.DEFAULT]
    conv.representative_dataset = lambda: representative_dataset(x_train)
    conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    conv.inference_input_type = tf.int8
    conv.inference_output_type = tf.int8
    tfl_i8 = conv.convert()
    (out_dir / "ppg_int8.tflite").write_bytes(tfl_i8)

    # quick sanity check
    interp = tf.lite.Interpreter(model_content=tfl_i8)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    out = interp.get_output_details()[0]
    scale, zp = inp["quantization"]
    xq = np.round(x_test[:1] / scale + zp).clip(-128, 127).astype(np.int8)
    interp.set_tensor(inp["index"], xq)
    interp.invoke()
    yq = interp.get_tensor(out["index"])
    print("int8 input", inp["shape"], inp["dtype"], inp["quantization"])
    print("int8 output", out["shape"], out["dtype"], out["quantization"])
    print("sample pred", int(np.argmax(yq[0])), "label", int(y_test[0]))
    print("saved:", out_dir / "ppg_float32.tflite", out_dir / "ppg_int8.tflite")


if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
