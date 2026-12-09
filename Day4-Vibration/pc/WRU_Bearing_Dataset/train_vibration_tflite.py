<<<<<<< HEAD
#!/usr/bin/env python3
import argparse
from pathlib import Path
import numpy as np

def build_model(window, n_classes):
    import tensorflow as tf
    inp = tf.keras.Input(shape=(window,1))
    x = tf.keras.layers.Conv1D(16, 9, padding='same', activation='relu')(inp)
    x = tf.keras.layers.MaxPool1D(2)(x)
    x = tf.keras.layers.Conv1D(32, 7, padding='same', activation='relu')(x)
    x = tf.keras.layers.MaxPool1D(2)(x)
    x = tf.keras.layers.Conv1D(32, 5, padding='same', activation='relu')(x)
    x = tf.keras.layers.GlobalAveragePooling1D()(x)
    x = tf.keras.layers.Dense(32, activation='relu')(x)
    out = tf.keras.layers.Dense(n_classes, activation='softmax')(x)
    return tf.keras.Model(inp, out)

def representative_dataset(x_train):
    def gen():
        for i in range(min(300, len(x_train))):
            yield [x_train[i:i+1].astype(np.float32)]
    return gen

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_dir", default=".")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    data_dir = Path(args.data_dir); out_dir = Path(args.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    tr = np.load(data_dir/"vib_train.npz", allow_pickle=True)
    te = np.load(data_dir/"vib_test.npz", allow_pickle=True)
    x_train,y_train = tr["x"].astype(np.float32), tr["y"].astype(np.int64)
    x_test,y_test = te["x"].astype(np.float32), te["y"].astype(np.int64)
    class_names = list(tr["class_names"])
    window = x_train.shape[1]

    import tensorflow as tf
    model = build_model(window, len(class_names))
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.summary()
    model.fit(x_train, y_train, validation_split=0.2, epochs=args.epochs, batch_size=args.batch, verbose=2)
    loss, acc = model.evaluate(x_test, y_test, verbose=0)
    print(f"test_accuracy={acc:.4f} loss={loss:.4f}")

    float_path = out_dir/"vib_float32.tflite"
    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    float_path.write_bytes(conv.convert())

    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    conv.optimizations = [tf.lite.Optimize.DEFAULT]
    conv.representative_dataset = representative_dataset(x_train)
    conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    conv.inference_input_type = tf.int8
    conv.inference_output_type = tf.int8
    int8_path = out_dir/"vib_int8.tflite"
    int8_path.write_bytes(conv.convert())

    interp = tf.lite.Interpreter(model_path=str(int8_path))
    interp.allocate_tensors()
    i = interp.get_input_details()[0]; o = interp.get_output_details()[0]
    print("int8 input", i["shape"], i["dtype"], i["quantization"])
    print("int8 output", o["shape"], o["dtype"], o["quantization"])
    q = np.round(x_test[:1] / i["quantization"][0] + i["quantization"][1]).astype(np.int8)
    interp.set_tensor(i["index"], q); interp.invoke()
    pred = int(np.argmax(interp.get_tensor(o["index"])[0]))
    print("sample pred", pred, "label", int(y_test[0]))
    print("saved:", float_path, int8_path)

if __name__ == "__main__":
    main()
=======
#!/usr/bin/env python3
import argparse
from pathlib import Path
import numpy as np

def build_model(window, n_classes):
    import tensorflow as tf
    inp = tf.keras.Input(shape=(window,1))
    x = tf.keras.layers.Conv1D(16, 9, padding='same', activation='relu')(inp)
    x = tf.keras.layers.MaxPool1D(2)(x)
    x = tf.keras.layers.Conv1D(32, 7, padding='same', activation='relu')(x)
    x = tf.keras.layers.MaxPool1D(2)(x)
    x = tf.keras.layers.Conv1D(32, 5, padding='same', activation='relu')(x)
    x = tf.keras.layers.GlobalAveragePooling1D()(x)
    x = tf.keras.layers.Dense(32, activation='relu')(x)
    out = tf.keras.layers.Dense(n_classes, activation='softmax')(x)
    return tf.keras.Model(inp, out)

def representative_dataset(x_train):
    def gen():
        for i in range(min(300, len(x_train))):
            yield [x_train[i:i+1].astype(np.float32)]
    return gen

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_dir", default=".")
    ap.add_argument("--out_dir", default=".")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    data_dir = Path(args.data_dir); out_dir = Path(args.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    tr = np.load(data_dir/"vib_train.npz", allow_pickle=True)
    te = np.load(data_dir/"vib_test.npz", allow_pickle=True)
    x_train,y_train = tr["x"].astype(np.float32), tr["y"].astype(np.int64)
    x_test,y_test = te["x"].astype(np.float32), te["y"].astype(np.int64)
    class_names = list(tr["class_names"])
    window = x_train.shape[1]

    import tensorflow as tf
    model = build_model(window, len(class_names))
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.summary()
    model.fit(x_train, y_train, validation_split=0.2, epochs=args.epochs, batch_size=args.batch, verbose=2)
    loss, acc = model.evaluate(x_test, y_test, verbose=0)
    print(f"test_accuracy={acc:.4f} loss={loss:.4f}")

    float_path = out_dir/"vib_float32.tflite"
    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    float_path.write_bytes(conv.convert())

    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    conv.optimizations = [tf.lite.Optimize.DEFAULT]
    conv.representative_dataset = representative_dataset(x_train)
    conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    conv.inference_input_type = tf.int8
    conv.inference_output_type = tf.int8
    int8_path = out_dir/"vib_int8.tflite"
    int8_path.write_bytes(conv.convert())

    interp = tf.lite.Interpreter(model_path=str(int8_path))
    interp.allocate_tensors()
    i = interp.get_input_details()[0]; o = interp.get_output_details()[0]
    print("int8 input", i["shape"], i["dtype"], i["quantization"])
    print("int8 output", o["shape"], o["dtype"], o["quantization"])
    q = np.round(x_test[:1] / i["quantization"][0] + i["quantization"][1]).astype(np.int8)
    interp.set_tensor(i["index"], q); interp.invoke()
    pred = int(np.argmax(interp.get_tensor(o["index"])[0]))
    print("sample pred", pred, "label", int(y_test[0]))
    print("saved:", float_path, int8_path)

if __name__ == "__main__":
    main()
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
