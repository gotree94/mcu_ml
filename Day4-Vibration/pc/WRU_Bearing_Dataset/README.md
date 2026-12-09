## WRU_Bearing_Dataset

```
cd D:\github\mcu_ml\Day4-Vibration\pc
python make_vibration_dataset.py --source cwru_mat --mat_dir ".\archive" --out_dir . --window 256 --step 128 --max_per_file 300 --classes normal,inner,outer
python train_vibration_tflite.py --data_dir . --out_dir .
python make_validation_data.py --tflite vib_int8.tflite --test_npz vib_test.npz --out validation_vib_int8.npz
```

```bat
(base) C:\Users\Administrator\Vibration\pc\WRU_Bearing_Dataset>python make_vibration_dataset.py --source cwru_mat --mat_dir ".\archive" --out_dir . --window 256 --step 128 --max_per_file 300 --classes normal,inner,outer
used files:
  100.mat: normal windows=300
  105.mat: inner windows=300
  106.mat: inner windows=300
  107.mat: inner windows=300
  108.mat: inner windows=300
  130.mat: outer windows=300
  131.mat: outer windows=300
  132.mat: outer windows=300
  133.mat: outer windows=300
  144.mat: outer windows=300
  145.mat: outer windows=300
  146.mat: outer windows=300
  147.mat: outer windows=300
  150.mat: outer windows=300
  151.mat: outer windows=300
  156.mat: outer windows=300
  158.mat: outer windows=300
  159.mat: outer windows=300
  160.mat: outer windows=300
  169.mat: inner windows=300
  170.mat: inner windows=300
  171.mat: inner windows=300
  172.mat: inner windows=300
  197.mat: outer windows=300
  198.mat: outer windows=300
  199.mat: outer windows=300
  200.mat: outer windows=300
  209.mat: inner windows=300
  210.mat: inner windows=300
  211.mat: inner windows=300
  212.mat: inner windows=300
  234.mat: outer windows=300
  235.mat: outer windows=300
  236.mat: outer windows=300
  237.mat: outer windows=300
  246.mat: outer windows=300
  247.mat: outer windows=300
  248.mat: outer windows=300
  249.mat: outer windows=300
  258.mat: outer windows=300
  259.mat: outer windows=300
  260.mat: outer windows=300
  261.mat: outer windows=300
  264.mat: outer windows=300
  265.mat: outer windows=300
  270.mat: outer windows=300
  271.mat: outer windows=300
  3001.mat: inner windows=300
  3002.mat: inner windows=300
  3003.mat: inner windows=300
  3004.mat: inner windows=300
  97.mat: normal windows=300
  98.mat: normal windows=300
  99.mat: normal windows=300
ignored/unmapped files (107): 109.mat, 110.mat, 111.mat, 112.mat, 118.mat, 119.mat, 120.mat, 121.mat, 122.mat, 123.mat, 124.mat, 125.mat, 135.mat, 136.mat, 137.mat, 138.mat, 148.mat, 149.mat, 161.mat, 162.mat ...
  -> edit CWRU_MAP in make_vibration_dataset.py if these should be included
saved: vib_train.npz vib_test.npz
train: (12960, 256, 1) (12960,) test: (3240, 256, 1) (3240,)
classes: ['normal', 'inner', 'outer']
  0 normal: train=952 test=248
  1 inner: train=3858 test=942
  2 outer: train=8150 test=2050

(base) C:\Users\Administrator\Vibration\pc\WRU_Bearing_Dataset>python train_vibration_tflite.py --data_dir . --out_dir .
2026-12-09 23:33:34.985750: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 23:33:36.201929: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 23:33:41.536998: I tensorflow/core/platform/cpu_feature_guard.cc:210] This TensorFlow binary is optimized to use available CPU instructions in performance-critical operations.
To enable the following instructions: SSE3 SSE4.1 SSE4.2 AVX AVX2 FMA, in other operations, rebuild TensorFlow with the appropriate compiler flags.
Model: "functional"
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┓
┃ Layer (type)                         ┃ Output Shape                ┃         Param # ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━┩
│ input_layer (InputLayer)             │ (None, 256, 1)              │               0 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ conv1d (Conv1D)                      │ (None, 256, 16)             │             160 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ max_pooling1d (MaxPooling1D)         │ (None, 128, 16)             │               0 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ conv1d_1 (Conv1D)                    │ (None, 128, 32)             │           3,616 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ max_pooling1d_1 (MaxPooling1D)       │ (None, 64, 32)              │               0 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ conv1d_2 (Conv1D)                    │ (None, 64, 32)              │           5,152 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ global_average_pooling1d             │ (None, 32)                  │               0 │
│ (GlobalAveragePooling1D)             │                             │                 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ dense (Dense)                        │ (None, 32)                  │           1,056 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ dense_1 (Dense)                      │ (None, 3)                   │              99 │
└──────────────────────────────────────┴─────────────────────────────┴─────────────────┘
 Total params: 10,083 (39.39 KB)
 Trainable params: 10,083 (39.39 KB)
 Non-trainable params: 0 (0.00 B)
Epoch 1/15
162/162 - 3s - 19ms/step - accuracy: 0.6204 - loss: 0.8751 - val_accuracy: 0.6370 - val_loss: 0.8367
Epoch 2/15
162/162 - 1s - 8ms/step - accuracy: 0.6268 - loss: 0.8200 - val_accuracy: 0.6370 - val_loss: 0.7450
Epoch 3/15
162/162 - 1s - 8ms/step - accuracy: 0.6692 - loss: 0.6347 - val_accuracy: 0.7515 - val_loss: 0.5167
Epoch 4/15
162/162 - 1s - 7ms/step - accuracy: 0.7322 - loss: 0.5141 - val_accuracy: 0.7901 - val_loss: 0.4170
Epoch 5/15
162/162 - 1s - 8ms/step - accuracy: 0.7834 - loss: 0.4277 - val_accuracy: 0.8306 - val_loss: 0.3787
Epoch 6/15
162/162 - 1s - 8ms/step - accuracy: 0.7984 - loss: 0.3931 - val_accuracy: 0.8438 - val_loss: 0.3482
Epoch 7/15
162/162 - 1s - 8ms/step - accuracy: 0.8066 - loss: 0.3693 - val_accuracy: 0.8052 - val_loss: 0.3551
Epoch 8/15
162/162 - 1s - 8ms/step - accuracy: 0.8153 - loss: 0.3542 - val_accuracy: 0.8495 - val_loss: 0.3354
Epoch 9/15
162/162 - 2s - 10ms/step - accuracy: 0.8262 - loss: 0.3352 - val_accuracy: 0.8225 - val_loss: 0.3184
Epoch 10/15
162/162 - 1s - 9ms/step - accuracy: 0.8295 - loss: 0.3312 - val_accuracy: 0.8546 - val_loss: 0.2912
Epoch 11/15
162/162 - 1s - 8ms/step - accuracy: 0.8387 - loss: 0.3169 - val_accuracy: 0.8519 - val_loss: 0.3217
Epoch 12/15
162/162 - 1s - 8ms/step - accuracy: 0.8371 - loss: 0.3192 - val_accuracy: 0.8850 - val_loss: 0.2863
Epoch 13/15
162/162 - 1s - 8ms/step - accuracy: 0.8604 - loss: 0.2925 - val_accuracy: 0.8596 - val_loss: 0.2784
Epoch 14/15
162/162 - 1s - 8ms/step - accuracy: 0.8707 - loss: 0.2755 - val_accuracy: 0.8723 - val_loss: 0.2534
Epoch 15/15
162/162 - 1s - 7ms/step - accuracy: 0.8857 - loss: 0.2482 - val_accuracy: 0.8781 - val_loss: 0.2950
test_accuracy=0.8756 loss=0.2878
Saved artifact at 'C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp6mal3qv5'. The following endpoints are available:

* Endpoint 'serve'
  args_0 (POSITIONAL_ONLY): TensorSpec(shape=(None, 256, 1), dtype=tf.float32, name='keras_tensor')
Output Type:
  TensorSpec(shape=(None, 3), dtype=tf.float32, name=None)
Captures:
  2502789637392: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502789637584: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818375504: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818378192: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818379152: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818377424: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818377232: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818377808: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818379344: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818379920: TensorSpec(shape=(), dtype=tf.resource, name=None)
WARNING: All log messages before absl::InitializeLog() is called are written to STDERR
W0000 00:00:1796826844.103955   30876 tf_tfl_flatbuffer_helpers.cc:365] Ignored output_format.
W0000 00:00:1796826844.104339   30876 tf_tfl_flatbuffer_helpers.cc:368] Ignored drop_control_dependency.
2026-12-09 23:34:04.106927: I tensorflow/cc/saved_model/reader.cc:83] Reading SavedModel from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp6mal3qv5
2026-12-09 23:34:04.108985: I tensorflow/cc/saved_model/reader.cc:52] Reading meta graph with tags { serve }
2026-12-09 23:34:04.109112: I tensorflow/cc/saved_model/reader.cc:147] Reading SavedModel debug info (if present) from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp6mal3qv5
I0000 00:00:1796826844.118979   30876 mlir_graph_optimization_pass.cc:425] MLIR V1 optimization pass is not enabled
2026-12-09 23:34:04.120081: I tensorflow/cc/saved_model/loader.cc:236] Restoring SavedModel bundle.
2026-12-09 23:34:04.179658: I tensorflow/cc/saved_model/loader.cc:220] Running initialization op on SavedModel bundle at path: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp6mal3qv5
2026-12-09 23:34:04.201687: I tensorflow/cc/saved_model/loader.cc:471] SavedModel load for tags { serve }; Status: success: OK. Took 94769 microseconds.
2026-12-09 23:34:04.226842: I tensorflow/compiler/mlir/tensorflow/utils/dump_mlir_util.cc:269] disabling MLIR crash reproducer, set env var `MLIR_CRASH_REPRODUCER_DIRECTORY` to enable.
Saved artifact at 'C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpu9xj_870'. The following endpoints are available:

* Endpoint 'serve'
  args_0 (POSITIONAL_ONLY): TensorSpec(shape=(None, 256, 1), dtype=tf.float32, name='keras_tensor')
Output Type:
  TensorSpec(shape=(None, 3), dtype=tf.float32, name=None)
Captures:
  2502789637392: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502789637584: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818375504: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818378192: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818379152: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818377424: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818377232: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818377808: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818379344: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2502818379920: TensorSpec(shape=(), dtype=tf.resource, name=None)
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\convert.py:854: UserWarning: Statistics for quantized inputs were expected, but not specified; continuing anyway.
  warnings.warn(
W0000 00:00:1796826844.776277   30876 tf_tfl_flatbuffer_helpers.cc:365] Ignored output_format.
W0000 00:00:1796826844.776426   30876 tf_tfl_flatbuffer_helpers.cc:368] Ignored drop_control_dependency.
2026-12-09 23:34:04.777390: I tensorflow/cc/saved_model/reader.cc:83] Reading SavedModel from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpu9xj_870
2026-12-09 23:34:04.779108: I tensorflow/cc/saved_model/reader.cc:52] Reading meta graph with tags { serve }
2026-12-09 23:34:04.779228: I tensorflow/cc/saved_model/reader.cc:147] Reading SavedModel debug info (if present) from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpu9xj_870
2026-12-09 23:34:04.785480: I tensorflow/cc/saved_model/loader.cc:236] Restoring SavedModel bundle.
2026-12-09 23:34:04.828865: I tensorflow/cc/saved_model/loader.cc:220] Running initialization op on SavedModel bundle at path: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpu9xj_870
2026-12-09 23:34:04.839965: I tensorflow/cc/saved_model/loader.cc:471] SavedModel load for tags { serve }; Status: success: OK. Took 62577 microseconds.
fully_quantize: 0, inference_type: 6, input_inference_type: INT8, output_inference_type: INT8
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\interpreter.py:457: UserWarning:     Warning: tf.lite.Interpreter is deprecated and is scheduled for deletion in
    TF 2.20. Please use the LiteRT interpreter from the ai_edge_litert package.
    See the [migration guide](https://ai.google.dev/edge/litert/migration)
    for details.

  warnings.warn(_INTERPRETER_DELETION_WARNING)
INFO: Created TensorFlow Lite XNNPACK delegate for CPU.
int8 input [  1 256   1] <class 'numpy.int8'> (0.003921567462384701, -128)
int8 output [1 3] <class 'numpy.int8'> (0.00390625, -128)
sample pred 2 label 2
saved: vib_float32.tflite vib_int8.tflite
```







