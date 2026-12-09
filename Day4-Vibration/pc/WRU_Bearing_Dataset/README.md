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

```bat


Analyzing model 
C:/Users/Administrator/STM32Cube/Repository//Packs/STMicroelectronics/X-CUBE-AI/10.2.1/Utilities/windows/stedgeai.exe analyze --target stm32f4 --name network -m C:/Users/Administrator/Vibration/pc/WRU_Bearing_Dataset/vib_int8.tflite --compression none --verbosity 1 --workspace C:/Users/ADMINI~1/AppData/Local/Temp/mxAI_workspace386994859762005263293904306886439 --output C:/Users/Administrator/.stm32cubemx/network_output 
ST Edge AI Core v2.2.0-20266 2adc00962 
Creating c (debug) info json file C:\Users\Administrator\.stm32cubemx\network_output\network_c_info.json 
  
 Exec/report summary (analyze) 
 -------------------------------------------------------------------------------------------------------------------------------- 
 model file         :   C:\Users\Administrator\Vibration\pc\WRU_Bearing_Dataset\vib_int8.tflite                                   
 type               :   tflite                                                                                                    
 c_name             :   network                                                                                                   
 compression        :   none                                                                                                      
 options            :   allocate-inputs, allocate-outputs                                                                         
 optimization       :   balanced                                                                                                  
 target/series      :   stm32f4                                                                                                   
 workspace dir      :   C:\Users\ADMINI~1\AppData\Local\Temp\mxAI_workspace386994859762005263293904306886439                      
 output dir         :   C:\Users\Administrator\.stm32cubemx\network_output                                                        
 model_fmt          :   ss/sa per channel                                                                                         
 model_name         :   vib_int8                                                                                                  
 model_hash         :   0xc5c6a8cd3434b1d5caeac03609b1c61a                                                                        
 params #           :   10,083 items (10.18 KiB)                                                                                  
 -------------------------------------------------------------------------------------------------------------------------------- 
 input 1/1          :   'serving_default_keras_tensor0', int8(1x256x1), 256 Bytes, QLinear(0.003921567,-128,int8), activations    
 output 1/1         :   'nl_18', int8(1x3), 3 Bytes, QLinear(0.003906250,-128,int8), activations                                  
 macc               :   834,816                                                                                                   
 weights (ro)       :   10,428 B (10.18 KiB) (1 segment) / -29,904(-74.1%) vs float model                                         
 activations (rw)   :   12,256 B (11.97 KiB) (1 segment) *                                                                        
 ram (total)        :   12,256 B (11.97 KiB) = 12,256 + 0 + 0                                                                     
 -------------------------------------------------------------------------------------------------------------------------------- 
 (*) 'input'/'output' buffers are allocated in the activations buffer 
Computing AI RT data/code size (target=stm32f4).. 
 Model name - vib_int8 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 m_id   layer (original)                   oshape                 param/size         macc                    connected to 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 0      serving_default_keras_tensor0 ()   [b:1,h:256,c:1] 
        reshape_0 (EXPAND_DIMS)            [b:1,h:1,w:256,c:1]                              serving_default_keras_tensor0 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 1      conv2d_1 (CONV_2D)                 [b:1,h:1,w:256,c:16]   160/208          36,880                       reshape_0 
        nl_1_nl (CONV_2D)                  [b:1,h:1,w:256,c:16]                     4,096                        conv2d_1 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 2      reshape_2 (RESHAPE)                [b:1,h:256,c:16]                                                       nl_1_nl 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 3      reshape_3 (EXPAND_DIMS)            [b:1,h:1,w:256,c:16]                                                 reshape_2 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 4      pool_4 (MAX_POOL_2D)               [b:1,h:1,w:128,c:16]                     4,096                       reshape_3 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 5      reshape_5 (RESHAPE)                [b:1,h:128,c:16]                                                        pool_4 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 6      reshape_6 (EXPAND_DIMS)            [b:1,h:1,w:128,c:16]                                                 reshape_5 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 7      conv2d_7 (CONV_2D)                 [b:1,h:1,w:128,c:32]   3,616/3,712     458,784                       reshape_6 
        nl_7_nl (CONV_2D)                  [b:1,h:1,w:128,c:32]                     4,096                        conv2d_7 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 8      reshape_8 (RESHAPE)                [b:1,h:128,c:32]                                                       nl_7_nl 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 9      reshape_9 (EXPAND_DIMS)            [b:1,h:1,w:128,c:32]                                                 reshape_8 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 10     pool_10 (MAX_POOL_2D)              [b:1,h:1,w:64,c:32]                      4,096                       reshape_9 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 11     reshape_11 (RESHAPE)               [b:1,h:64,c:32]                                                        pool_10 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 12     reshape_12 (EXPAND_DIMS)           [b:1,h:1,w:64,c:32]                                                 reshape_11 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 13     conv2d_13 (CONV_2D)                [b:1,h:1,w:64,c:32]    5,152/5,248     327,712                      reshape_12 
        nl_13_nl (CONV_2D)                 [b:1,h:1,w:64,c:32]                      2,048                       conv2d_13 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 14     reshape_14 (RESHAPE)               [b:1,h:64,c:32]                                                       nl_13_nl 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 15     pool_15 (MEAN)                     [b:1,h:1,c:32]                           2,048                      reshape_14 
        reshape_15_reshape (MEAN)          [b:1,c:32]                                                             pool_15 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 16     tfl_pseudo_qconst3 ()              [b:32,c:32]            1,024/1,024 
        tfl_pseudo_qconst2 ()              [b:32]                 32/128 
        gemm_16 (FULLY_CONNECTED)          [b:1,c:32]                               1,056              reshape_15_reshape 
                                                                                                       tfl_pseudo_qconst3 
                                                                                                       tfl_pseudo_qconst2 
        nl_16_nl (FULLY_CONNECTED)         [b:1,c:32]                                  32                         gemm_16 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 17     tfl_pseudo_qconst1 ()              [b:3,c:32]             96/96 
        tfl_pseudo_qconst ()               [b:3]                  3/12 
        gemm_17 (FULLY_CONNECTED)          [b:1,c:3]                                   99                        nl_16_nl 
                                                                                                       tfl_pseudo_qconst1 
                                                                                                        tfl_pseudo_qconst 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 18     nl_18 (SOFTMAX)                    [b:1,c:3]                                   45                         gemm_17 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 model: macc=845,088 weights=10,428 activations=-- io=-- 
 Number of operations per c-layer 
 ------- ------ ---------------------------- --------- ------------ 
 c_id    m_id   name (type)                        #op         type 
 ------- ------ ---------------------------- --------- ------------ 
 0       1      conv2d_1 (Conv2D)               36,880   smul_s8_s8 
 1       4      pool_4 (Pool)                    4,096   smul_s8_s8 
 2       7      conv2d_7_pad_before (Pad)            0   smul_s8_s8 
 3       7      conv2d_7 (Conv2D)              458,784   smul_s8_s8 
 4       10     pool_10 (Pool)                   4,096   smul_s8_s8 
 5       13     conv2d_13_pad_before (Pad)           0   smul_s8_s8 
 6       13     conv2d_13 (Conv2D)             327,712   smul_s8_s8 
 7       15     pool_15 (Pool)                   2,048   smul_s8_s8 
 8       16     gemm_16 (Dense)                  1,056   smul_s8_s8 
 9       17     gemm_17 (Dense)                     99   smul_s8_s8 
 10      18     nl_18 (Nonlinearity)                45     op_s8_s8 
 ------- ------ ---------------------------- --------- ------------ 
 total                                         834,816 
 Number of operation types 
 ---------------- --------- ----------- 
 operation type           #           % 
 ---------------- --------- ----------- 
 smul_s8_s8         834,771      100.0% 
 op_s8_s8                45        0.0% 
 Complexity report (model) 
 ------ -------------------- ------------------------- ------------------------- -------- 
 m_id   name                 c_macc                    c_rom                     c_id 
 ------ -------------------- ------------------------- ------------------------- -------- 
 1      conv2d_1             ||                 4.4%   |                  2.0%   [0] 
 4      pool_4               |                  0.5%   |                  0.0%   [1] 
 7      conv2d_7             ||||||||||||||||  55.0%   |||||||||||       35.6%   [2, 3] 
 10     pool_10              |                  0.5%   |                  0.0%   [4] 
 13     conv2d_13            |||||||||||       39.3%   ||||||||||||||||  50.3%   [5, 6] 
 15     pool_15              |                  0.2%   |                  0.0%   [7] 
 16     tfl_pseudo_qconst3   |                  0.1%   ||||              11.0%   [8] 
 17     tfl_pseudo_qconst1   |                  0.0%   |                  1.0%   [9] 
 18     nl_18                |                  0.0%   |                  0.0%   [10] 
 ------ -------------------- ------------------------- ------------------------- -------- 
 macc=834,816 weights=10,428 act=12,256 ram_io=0 
 Requested memory size by section - "stm32f4" target 
 ------------------------------ -------- -------- ------- -------- 
 module                             text   rodata    data      bss 
 ------------------------------ -------- -------- ------- -------- 
 NetworkRuntime1020_CM4_GCC.a     27,052        0       0        0 
 network.o                           784    1,057   3,760      236 
 network_data.o                       48       16      88        0 
 lib (toolchain)*                      0        0       0        0 
 ------------------------------ -------- -------- ------- -------- 
 RT total**                       27,884    1,073   3,848      236 
 ------------------------------ -------- -------- ------- -------- 
 weights                               0   10,432       0        0 
 activations                           0        0       0   12,256 
 io                                    0        0       0        0 
 ------------------------------ -------- -------- ------- -------- 
 TOTAL                            27,884   11,505   3,848   12,492 
 ------------------------------ -------- -------- ------- -------- 
 *  toolchain objects (libm/libgcc*) 
 ** RT AI runtime objects (kernels+infrastructure) 
  Summary - "stm32f4" target 
  --------------------------------------------------- 
               FLASH (ro)      %*   RAM (rw)       % 
  --------------------------------------------------- 
  RT total         32,805   75.9%      4,084   25.0% 
  --------------------------------------------------- 
  TOTAL            43,237             16,340 
  --------------------------------------------------- 
  *  rt/total 
Creating txt report file C:\Users\Administrator\.stm32cubemx\network_output\network_analyze_report.txt 
elapsed time (analyze): 19.344s 
Model file:      vib_int8.tflite 
Total Flash:     43233 B (42.22 KiB) 
    Weights:     10428 B (10.18 KiB) 
    Library:     32805 B (32.04 KiB) 
Total Ram:       16340 B (15.96 KiB) 
    Activations: 12256 B (11.97 KiB) 
    Library:     4084 B (3.99 KiB) 
    Input:       256 B (included in Activations) 
    Output:      3 B (included in Activations) 
Done 
Analyze complete on AI model
```

```c
/**
  ******************************************************************************
  * @file    app_x-cube-ai.c
  * @brief   Vibration PdM realtime UART inference (AA55 + int8 window)
  ******************************************************************************
  */
#ifdef __cplusplus
 extern "C" {
#endif

#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <inttypes.h>
#include <string.h>

#include "app_x-cube-ai.h"
#include "main.h"
#include "ai_datatypes_defines.h"
#include "network.h"
#include "network_data.h"

/* USER CODE BEGIN includes */
extern UART_HandleTypeDef huart2;
/* USER CODE END includes */

#if !defined(AI_NETWORK_INPUTS_IN_ACTIVATIONS)
AI_ALIGNED(4) ai_i8 data_in_1[AI_NETWORK_IN_1_SIZE_BYTES];
ai_i8* data_ins[AI_NETWORK_IN_NUM] = { data_in_1 };
#else
ai_i8* data_ins[AI_NETWORK_IN_NUM] = { NULL };
#endif

#if !defined(AI_NETWORK_OUTPUTS_IN_ACTIVATIONS)
AI_ALIGNED(4) ai_i8 data_out_1[AI_NETWORK_OUT_1_SIZE_BYTES];
ai_i8* data_outs[AI_NETWORK_OUT_NUM] = { data_out_1 };
#else
ai_i8* data_outs[AI_NETWORK_OUT_NUM] = { NULL };
#endif

AI_ALIGNED(32)
static uint8_t pool0[AI_NETWORK_DATA_ACTIVATION_1_SIZE];
ai_handle data_activations0[] = {pool0};

static ai_handle network = AI_HANDLE_NULL;
static ai_buffer* ai_input;
static ai_buffer* ai_output;

static void ai_log_err(const ai_error err, const char *fct)
{
  if (fct)
    printf("AI error (%s) type=0x%02x code=0x%02x\r\n", fct, err.type, err.code);
  else
    printf("AI error type=0x%02x code=0x%02x\r\n", err.type, err.code);
}

static int ai_boostrap(ai_handle *act_addr)
{
  ai_error err = ai_network_create_and_init(&network, act_addr, NULL);
  if (err.type != AI_ERROR_NONE) { ai_log_err(err, "ai_network_create_and_init"); return -1; }

  ai_input = ai_network_inputs_get(network, NULL);
  ai_output = ai_network_outputs_get(network, NULL);

#if defined(AI_NETWORK_INPUTS_IN_ACTIVATIONS)
  for (int idx=0; idx < AI_NETWORK_IN_NUM; idx++) { data_ins[idx] = ai_input[idx].data; }
#else
  for (int idx=0; idx < AI_NETWORK_IN_NUM; idx++) { ai_input[idx].data = data_ins[idx]; }
#endif
#if defined(AI_NETWORK_OUTPUTS_IN_ACTIVATIONS)
  for (int idx=0; idx < AI_NETWORK_OUT_NUM; idx++) { data_outs[idx] = ai_output[idx].data; }
#else
  for (int idx=0; idx < AI_NETWORK_OUT_NUM; idx++) { ai_output[idx].data = data_outs[idx]; }
#endif
  return 0;
}

static int ai_run(void)
{
  ai_i32 batch = ai_network_run(network, ai_input, ai_output);
  if (batch != 1) { ai_log_err(ai_network_get_error(network), "ai_network_run"); return -1; }
  return 0;
}

/* USER CODE BEGIN 2 */
/*
 * Protocol:
 *  PC -> MCU: 0xAA 0x55 + AI_NETWORK_IN_1_SIZE_BYTES bytes (int8 vibration window)
 *  MCU -> PC: "R,<class>,<score_x1000>\r\n" / "E,...\r\n"
 *  Class example: 0=normal,1=unbalance,2=bearing
 */
static int uart_read_exact(uint8_t *buf, uint16_t len, uint32_t timeout_ms)
{
  return (HAL_UART_Receive(&huart2, buf, len, timeout_ms) == HAL_OK) ? 0 : -1;
}

static int acquire_and_process_data(ai_i8* data[])
{
  static uint8_t last = 0;
  uint8_t b;
  if (uart_read_exact(&b, 1, 20) != 0) return 1;
  if (!(last == 0xAA && b == 0x55)) { last = b; return 1; }
  last = 0;

  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET); /* busy */
  if (uart_read_exact((uint8_t*)data[0], AI_NETWORK_IN_1_SIZE_BYTES, 2000) != 0) {
    const char *msg = "E,timeout\r\n";
    HAL_UART_Transmit(&huart2, (uint8_t*)msg, (uint16_t)strlen(msg), 100);
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);
    return 1;
  }
  return 0;
}

static int post_process(ai_i8* data[])
{
  const ai_i8 *out = (const ai_i8*)data[0];
  int best = 0;
  ai_i8 best_v = out[0];
  for (int i = 1; i < AI_NETWORK_OUT_1_SIZE; i++) {
    if (out[i] > best_v) { best_v = out[i]; best = i; }
  }
  int score_x1000 = ((int)best_v + 128) * 1000 / 255;
  if (score_x1000 < 0) score_x1000 = 0;
  if (score_x1000 > 1000) score_x1000 = 1000;

  char msg[48];
  int n = snprintf(msg, sizeof(msg), "R,%d,%d\r\n", best, score_x1000);
  HAL_UART_Transmit(&huart2, (uint8_t*)msg, (uint16_t)n, 100);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET); /* ready */
  return 0;
}
/* USER CODE END 2 */

void MX_X_CUBE_AI_Init(void)
{
    /* USER CODE BEGIN 5 */
    printf("\r\nVibration PdM UART inference start\r\n");
    printf("Waiting frame: AA 55 + %d bytes\r\n", (int)AI_NETWORK_IN_1_SIZE_BYTES);
    ai_boostrap(data_activations0);
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET); /* ready */
    /* USER CODE END 5 */
}

void MX_X_CUBE_AI_Process(void)
{
    /* USER CODE BEGIN 6 */
    int res = acquire_and_process_data(data_ins);
    if (res != 0) return;
    res = ai_run();
    if (res != 0) {
      const char *msg = "E,infer\r\n";
      HAL_UART_Transmit(&huart2, (uint8_t*)msg, (uint16_t)strlen(msg), 100);
      HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);
      return;
    }
    post_process(data_outs);
    /* USER CODE END 6 */
}

#ifdef __cplusplus
}
#endif
```

## UART 실시간 테스트
프로토콜:
- PC -> MCU: `0xAA 0x55` + 256 bytes(int8)
- MCU -> PC: `R,<class>,<score_x1000>\r\n`

단일 테스트:
```bat
python pc_vibration_uart.py --port COM10 --test_npz vib_test.npz --index 0 --show
python pc_vibration_uart.py --port COM10 --test_npz vib_test.npz --random --show
```

```bat
(base) C:\Users\Administrator\Vibration\pc\WRU_Bearing_Dataset>python pc_vibration_uart.py --port COM10 --test_npz vib_test.npz --index 0 --show

                                                                  *   **
                                                                 *
  **    *                      *    *                           *    *
         *        **     **   *    *    **   **  **   **
 *  *  *  ********  ** **       *                  ***  ****
      *               *    **        ***  ***  **           ****
*                            *   **
     *
                                                                   *
                                                                    *
source: vib_test.npz[0] label=2 bytes=256
pred : 2(outer) (score~0.964)  pc_roundtrip=41.6ms
label: 2  OK

(base) C:\Users\Administrator\Vibration\pc\WRU_Bearing_Dataset>python pc_vibration_uart.py --port COM10 --test_npz vib_test.npz --random --show

 *   *
   *               *
      * * *
                  * ******* * **     *      *    *      * **
       * *   ****               ***** **   *    * **   * *    *    *
  * *      *     *         * *          * *  ***     **     *   *   ****
*           *                            *          *          *  *
                                                                 *

                                                             *
source: vib_test.npz[365] label=2 bytes=256
pred : 2(outer) (score~0.811)  pc_roundtrip=41.7ms
label: 2  OK
```


배치 테스트(정확도):
```bat
python pc_vibration_uart_batch.py --port COM10 --test_npz vib_test.npz --n 200
python pc_vibration_uart_batch.py --port COM10 --test_npz vib_test.npz --n 200 --shuffle
```


```bat
(base) C:\Users\Administrator\Vibration\pc\WRU_Bearing_Dataset>python pc_vibration_uart_batch.py --port COM10 --test_npz vib_test.npz --n 200
[0] label=2 pred=2 OK 19.7ms
[1] label=2 pred=2 OK 19.8ms
[2] label=2 pred=1 NG 20.3ms
[3] label=2 pred=2 OK 21.0ms
[4] label=2 pred=2 OK 20.4ms
[5] label=2 pred=2 OK 20.4ms
[6] label=2 pred=2 OK 21.2ms
[7] label=2 pred=2 OK 21.4ms
[8] label=2 pred=2 OK 20.2ms
[9] label=2 pred=2 OK 20.9ms
[10] label=2 pred=2 OK 19.7ms
[11] label=2 pred=1 NG 20.6ms
[12] label=2 pred=2 OK 20.0ms
[13] label=2 pred=2 OK 20.7ms
[14] label=1 pred=2 NG 20.3ms
[15] label=2 pred=2 OK 21.3ms
[16] label=2 pred=2 OK 19.4ms
[17] label=1 pred=1 OK 20.4ms
[18] label=2 pred=1 NG 21.3ms
[19] label=2 pred=2 OK 20.0ms
[20] label=2 pred=2 OK 20.0ms
[21] label=2 pred=1 NG 20.8ms
[22] label=2 pred=1 NG 21.1ms
[23] label=2 pred=2 OK 19.8ms
[24] label=2 pred=2 OK 19.5ms
[25] label=2 pred=1 NG 20.3ms
[26] label=1 pred=1 OK 20.4ms
[27] label=2 pred=2 OK 20.5ms
[28] label=2 pred=2 OK 20.1ms
[29] label=2 pred=2 OK 19.8ms
[30] label=1 pred=1 OK 19.8ms
[31] label=2 pred=2 OK 20.4ms
[32] label=2 pred=2 OK 19.3ms
[33] label=2 pred=2 OK 21.4ms
[34] label=2 pred=2 OK 20.2ms
[35] label=2 pred=2 OK 20.9ms
[36] label=1 pred=1 OK 20.8ms
[37] label=2 pred=1 NG 20.0ms
[38] label=1 pred=1 OK 20.4ms
[39] label=2 pred=2 OK 20.2ms
[40] label=1 pred=1 OK 20.6ms
[41] label=2 pred=2 OK 21.3ms
[42] label=2 pred=2 OK 21.2ms
[43] label=1 pred=2 NG 20.3ms
[44] label=2 pred=2 OK 20.8ms
[45] label=2 pred=2 OK 20.2ms
[46] label=2 pred=2 OK 20.0ms
[47] label=2 pred=2 OK 20.3ms
[48] label=2 pred=2 OK 19.4ms
[49] label=2 pred=2 OK 21.0ms
[50] label=1 pred=1 OK 19.5ms
[51] label=2 pred=2 OK 21.4ms
[52] label=2 pred=2 OK 20.2ms
[53] label=0 pred=0 OK 20.3ms
[54] label=1 pred=1 OK 20.2ms
[55] label=2 pred=2 OK 20.0ms
[56] label=2 pred=1 NG 21.3ms
[57] label=2 pred=2 OK 21.1ms
[58] label=2 pred=2 OK 20.3ms
[59] label=2 pred=2 OK 20.2ms
[60] label=2 pred=2 OK 20.1ms
[61] label=1 pred=1 OK 20.5ms
[62] label=2 pred=2 OK 20.5ms
[63] label=1 pred=2 NG 20.9ms
[64] label=1 pred=2 NG 21.2ms
[65] label=1 pred=1 OK 20.3ms
[66] label=2 pred=2 OK 19.7ms
[67] label=2 pred=2 OK 19.6ms
[68] label=2 pred=2 OK 20.2ms
[69] label=2 pred=2 OK 20.8ms
[70] label=2 pred=2 OK 20.2ms
[71] label=2 pred=2 OK 19.9ms
[72] label=2 pred=2 OK 20.4ms
[73] label=2 pred=2 OK 20.1ms
[74] label=1 pred=1 OK 19.8ms
[75] label=2 pred=2 OK 20.0ms
[76] label=2 pred=2 OK 20.4ms
[77] label=2 pred=2 OK 20.1ms
[78] label=1 pred=1 OK 19.8ms
[79] label=1 pred=2 NG 20.7ms
[80] label=2 pred=2 OK 21.0ms
[81] label=1 pred=2 NG 20.4ms
[82] label=2 pred=1 NG 20.0ms
[83] label=2 pred=2 OK 19.5ms
[84] label=1 pred=1 OK 20.0ms
[85] label=1 pred=1 OK 21.2ms
[86] label=2 pred=2 OK 21.1ms
[87] label=2 pred=2 OK 20.1ms
[88] label=2 pred=2 OK 21.1ms
[89] label=2 pred=2 OK 19.6ms
[90] label=2 pred=2 OK 19.4ms
[91] label=2 pred=1 NG 20.3ms
[92] label=0 pred=0 OK 19.9ms
[93] label=0 pred=0 OK 20.2ms
[94] label=2 pred=2 OK 19.4ms
[95] label=1 pred=1 OK 20.4ms
[96] label=1 pred=2 NG 20.8ms
[97] label=1 pred=1 OK 20.5ms
[98] label=2 pred=2 OK 20.1ms
[99] label=2 pred=2 OK 19.6ms
[100] label=1 pred=1 OK 20.0ms
[101] label=2 pred=1 NG 21.1ms
[102] label=2 pred=2 OK 19.7ms
[103] label=2 pred=2 OK 21.3ms
[104] label=2 pred=2 OK 19.9ms
[105] label=1 pred=1 OK 20.3ms
[106] label=2 pred=2 OK 20.2ms
[107] label=1 pred=1 OK 20.0ms
[108] label=0 pred=0 OK 20.6ms
[109] label=2 pred=2 OK 21.1ms
[110] label=1 pred=2 NG 20.6ms
[111] label=2 pred=2 OK 21.9ms
[112] label=2 pred=2 OK 21.1ms
[113] label=2 pred=2 OK 20.3ms
[114] label=2 pred=1 NG 19.9ms
[115] label=2 pred=2 OK 21.0ms
[116] label=2 pred=2 OK 20.1ms
[117] label=1 pred=1 OK 20.8ms
[118] label=2 pred=2 OK 19.6ms
[119] label=0 pred=0 OK 20.0ms
[120] label=1 pred=2 NG 20.1ms
[121] label=1 pred=1 OK 18.8ms
[122] label=2 pred=2 OK 21.1ms
[123] label=2 pred=2 OK 19.3ms
[124] label=2 pred=2 OK 20.5ms
[125] label=1 pred=1 OK 20.1ms
[126] label=1 pred=1 OK 19.6ms
[127] label=1 pred=1 OK 21.0ms
[128] label=1 pred=2 NG 21.1ms
[129] label=2 pred=2 OK 21.0ms
[130] label=1 pred=1 OK 20.6ms
[131] label=2 pred=2 OK 20.0ms
[132] label=2 pred=2 OK 19.8ms
[133] label=1 pred=1 OK 20.2ms
[134] label=2 pred=2 OK 20.4ms
[135] label=1 pred=1 OK 20.1ms
[136] label=1 pred=1 OK 19.7ms
[137] label=0 pred=0 OK 20.6ms
[138] label=1 pred=2 NG 20.8ms
[139] label=2 pred=2 OK 20.6ms
[140] label=1 pred=1 OK 20.1ms
[141] label=2 pred=1 NG 20.2ms
[142] label=1 pred=2 NG 19.8ms
[143] label=1 pred=1 OK 19.7ms
[144] label=2 pred=2 OK 20.6ms
[145] label=2 pred=2 OK 20.1ms
[146] label=2 pred=2 OK 21.7ms
[147] label=1 pred=1 OK 20.0ms
[148] label=2 pred=2 OK 21.6ms
[149] label=2 pred=2 OK 20.3ms
[150] label=1 pred=2 NG 19.6ms
[151] label=1 pred=1 OK 20.1ms
[152] label=2 pred=2 OK 19.9ms
[153] label=2 pred=2 OK 20.2ms
[154] label=1 pred=1 OK 20.1ms
[155] label=2 pred=2 OK 19.5ms
[156] label=2 pred=2 OK 19.7ms
[157] label=0 pred=0 OK 19.9ms
[158] label=2 pred=2 OK 20.6ms
[159] label=2 pred=2 OK 21.0ms
[160] label=0 pred=0 OK 18.7ms
[161] label=2 pred=2 OK 20.4ms
[162] label=1 pred=1 OK 20.4ms
[163] label=1 pred=1 OK 20.2ms
[164] label=0 pred=0 OK 19.9ms
[165] label=2 pred=2 OK 20.4ms
[166] label=2 pred=2 OK 20.2ms
[167] label=0 pred=0 OK 20.8ms
[168] label=1 pred=2 NG 20.1ms
[169] label=2 pred=2 OK 20.6ms
[170] label=2 pred=1 NG 20.3ms
[171] label=1 pred=1 OK 19.9ms
[172] label=1 pred=2 NG 20.1ms
[173] label=1 pred=1 OK 20.5ms
[174] label=1 pred=1 OK 19.8ms
[175] label=2 pred=2 OK 19.8ms
[176] label=1 pred=1 OK 19.9ms
[177] label=2 pred=2 OK 19.9ms
[178] label=1 pred=1 OK 20.6ms
[179] label=2 pred=2 OK 21.0ms
[180] label=2 pred=2 OK 19.7ms
[181] label=1 pred=1 OK 20.0ms
[182] label=1 pred=1 OK 20.2ms
[183] label=0 pred=0 OK 18.9ms
[184] label=2 pred=2 OK 20.5ms
[185] label=2 pred=2 OK 20.2ms
[186] label=2 pred=1 NG 19.5ms
[187] label=2 pred=2 OK 20.0ms
[188] label=2 pred=2 OK 19.7ms
[189] label=2 pred=2 OK 20.2ms
[190] label=2 pred=2 OK 21.1ms
[191] label=2 pred=2 OK 19.7ms
[192] label=1 pred=2 NG 20.0ms
[193] label=2 pred=2 OK 20.4ms
[194] label=2 pred=2 OK 20.9ms
[195] label=2 pred=2 OK 20.4ms
[196] label=1 pred=1 OK 21.4ms
[197] label=1 pred=1 OK 20.2ms
[198] label=2 pred=2 OK 20.0ms
[199] label=2 pred=2 OK 20.9ms
result: 169/200 correct, errors=0, accuracy=84.50%

(base) C:\Users\Administrator\Vibration\pc\WRU_Bearing_Dataset>python pc_vibration_uart_batch.py --port COM10 --test_npz vib_test.npz --n 200 --shuffle
[155] label=2 pred=2 OK 19.7ms
[196] label=1 pred=1 OK 21.5ms
[159] label=2 pred=2 OK 19.1ms
[195] label=2 pred=2 OK 21.6ms
[6] label=2 pred=2 OK 20.2ms
[33] label=2 pred=2 OK 19.7ms
[132] label=2 pred=2 OK 21.3ms
[32] label=2 pred=2 OK 20.1ms
[168] label=1 pred=2 NG 20.2ms
[16] label=2 pred=2 OK 20.1ms
[134] label=2 pred=2 OK 19.8ms
[111] label=2 pred=2 OK 20.6ms
[180] label=2 pred=2 OK 19.3ms
[125] label=1 pred=1 OK 21.5ms
[54] label=1 pred=1 OK 20.8ms
[21] label=2 pred=1 NG 21.2ms
[124] label=2 pred=2 OK 20.6ms
[26] label=1 pred=1 OK 20.1ms
[63] label=1 pred=2 NG 20.9ms
[38] label=1 pred=1 OK 19.8ms
[198] label=2 pred=2 OK 21.3ms
[167] label=0 pred=0 OK 21.6ms
[57] label=2 pred=2 OK 21.1ms
[14] label=1 pred=2 NG 20.5ms
[58] label=2 pred=2 OK 20.3ms
[42] label=2 pred=2 OK 19.7ms
[120] label=1 pred=2 NG 19.5ms
[91] label=2 pred=1 NG 20.0ms
[27] label=2 pred=2 OK 20.3ms
[37] label=2 pred=1 NG 19.6ms
[35] label=2 pred=2 OK 19.6ms
[103] label=2 pred=2 OK 19.6ms
[191] label=2 pred=2 OK 21.2ms
[98] label=2 pred=2 OK 19.5ms
[79] label=1 pred=2 NG 19.7ms
[62] label=2 pred=2 OK 20.5ms
[146] label=2 pred=2 OK 20.1ms
[133] label=1 pred=1 OK 20.4ms
[81] label=1 pred=2 NG 21.2ms
[76] label=2 pred=2 OK 20.9ms
[47] label=2 pred=2 OK 20.3ms
[102] label=2 pred=2 OK 21.4ms
[55] label=2 pred=2 OK 21.5ms
[36] label=1 pred=1 OK 20.1ms
[190] label=2 pred=2 OK 20.5ms
[18] label=2 pred=1 NG 20.2ms
[107] label=1 pred=1 OK 19.4ms
[83] label=2 pred=2 OK 21.0ms
[12] label=2 pred=2 OK 20.9ms
[49] label=2 pred=2 OK 21.3ms
[5] label=2 pred=2 OK 19.1ms
[40] label=1 pred=1 OK 20.7ms
[75] label=2 pred=2 OK 20.1ms
[11] label=2 pred=1 NG 21.5ms
[115] label=2 pred=2 OK 19.9ms
[52] label=2 pred=2 OK 19.8ms
[126] label=1 pred=1 OK 21.2ms
[114] label=2 pred=1 NG 20.0ms
[150] label=1 pred=2 NG 20.3ms
[117] label=1 pred=1 OK 19.7ms
[193] label=2 pred=2 OK 20.0ms
[118] label=2 pred=2 OK 20.1ms
[189] label=2 pred=2 OK 22.2ms
[77] label=2 pred=2 OK 19.5ms
[90] label=2 pred=2 OK 19.6ms
[123] label=2 pred=2 OK 19.8ms
[87] label=2 pred=2 OK 20.7ms
[129] label=2 pred=2 OK 21.2ms
[43] label=1 pred=2 NG 20.2ms
[3] label=2 pred=2 OK 19.4ms
[56] label=2 pred=1 NG 20.8ms
[137] label=0 pred=0 OK 20.0ms
[145] label=2 pred=2 OK 19.7ms
[104] label=2 pred=2 OK 19.6ms
[157] label=0 pred=0 OK 19.3ms
[4] label=2 pred=2 OK 20.3ms
[194] label=2 pred=2 OK 21.1ms
[2] label=2 pred=1 NG 21.1ms
[141] label=2 pred=1 NG 20.0ms
[187] label=2 pred=2 OK 20.9ms
[23] label=2 pred=2 OK 21.3ms
[186] label=2 pred=1 NG 20.2ms
[85] label=1 pred=1 OK 20.4ms
[171] label=1 pred=1 OK 20.5ms
[163] label=1 pred=1 OK 20.6ms
[30] label=1 pred=1 OK 19.7ms
[149] label=2 pred=2 OK 19.0ms
[164] label=0 pred=0 OK 20.5ms
[25] label=2 pred=1 NG 19.6ms
[69] label=2 pred=2 OK 20.2ms
[110] label=1 pred=2 NG 20.2ms
[10] label=2 pred=2 OK 21.6ms
[65] label=1 pred=1 OK 19.7ms
[66] label=2 pred=2 OK 20.3ms
[68] label=2 pred=2 OK 21.0ms
[39] label=2 pred=2 OK 20.3ms
[34] label=2 pred=2 OK 19.7ms
[94] label=2 pred=2 OK 20.6ms
[7] label=2 pred=2 OK 20.6ms
[71] label=2 pred=2 OK 20.1ms
[170] label=2 pred=1 NG 19.5ms
[95] label=1 pred=1 OK 20.5ms
[73] label=2 pred=2 OK 19.9ms
[108] label=0 pred=0 OK 20.1ms
[70] label=2 pred=2 OK 20.2ms
[166] label=2 pred=2 OK 20.5ms
[178] label=1 pred=1 OK 20.9ms
[184] label=2 pred=2 OK 20.4ms
[46] label=2 pred=2 OK 20.2ms
[101] label=2 pred=1 NG 20.5ms
[197] label=1 pred=1 OK 20.7ms
[177] label=2 pred=2 OK 19.4ms
[45] label=2 pred=2 OK 19.3ms
[127] label=1 pred=1 OK 20.2ms
[99] label=2 pred=2 OK 19.6ms
[13] label=2 pred=2 OK 21.6ms
[156] label=2 pred=2 OK 20.4ms
[74] label=1 pred=1 OK 20.5ms
[41] label=2 pred=2 OK 19.5ms
[28] label=2 pred=2 OK 20.5ms
[100] label=1 pred=1 OK 20.5ms
[22] label=2 pred=1 NG 20.5ms
[106] label=2 pred=2 OK 20.5ms
[116] label=2 pred=2 OK 20.9ms
[60] label=2 pred=2 OK 20.2ms
[122] label=2 pred=2 OK 20.2ms
[138] label=1 pred=2 NG 19.6ms
[154] label=1 pred=1 OK 20.6ms
[119] label=0 pred=0 OK 20.9ms
[20] label=2 pred=2 OK 18.9ms
[185] label=2 pred=2 OK 20.3ms
[140] label=1 pred=1 OK 20.7ms
[188] label=2 pred=2 OK 21.9ms
[88] label=2 pred=2 OK 20.4ms
[84] label=1 pred=1 OK 19.6ms
[172] label=1 pred=2 NG 21.2ms
[182] label=1 pred=1 OK 19.9ms
[44] label=2 pred=2 OK 21.3ms
[92] label=0 pred=0 OK 19.5ms
[176] label=1 pred=1 OK 20.3ms
[72] label=2 pred=2 OK 20.1ms
[64] label=1 pred=2 NG 19.6ms
[67] label=2 pred=2 OK 20.0ms
[109] label=2 pred=2 OK 20.3ms
[112] label=2 pred=2 OK 20.6ms
[135] label=1 pred=1 OK 19.6ms
[113] label=2 pred=2 OK 20.1ms
[53] label=0 pred=0 OK 20.4ms
[89] label=2 pred=2 OK 20.8ms
[61] label=1 pred=1 OK 21.8ms
[1] label=2 pred=2 OK 21.3ms
[142] label=1 pred=2 NG 20.3ms
[128] label=1 pred=2 NG 21.7ms
[143] label=1 pred=1 OK 19.3ms
[162] label=1 pred=1 OK 19.8ms
[153] label=2 pred=2 OK 21.2ms
[179] label=2 pred=2 OK 20.7ms
[93] label=0 pred=0 OK 20.0ms
[31] label=2 pred=2 OK 20.2ms
[48] label=2 pred=2 OK 18.7ms
[173] label=1 pred=1 OK 20.7ms
[51] label=2 pred=2 OK 21.0ms
[130] label=1 pred=1 OK 20.9ms
[59] label=2 pred=2 OK 20.7ms
[15] label=2 pred=2 OK 21.1ms
[105] label=1 pred=1 OK 20.0ms
[80] label=2 pred=2 OK 20.8ms
[0] label=2 pred=2 OK 20.1ms
[9] label=2 pred=2 OK 19.3ms
[147] label=1 pred=1 OK 21.4ms
[131] label=2 pred=2 OK 20.3ms
[199] label=2 pred=2 OK 19.7ms
[29] label=2 pred=2 OK 20.2ms
[152] label=2 pred=2 OK 21.8ms
[78] label=1 pred=1 OK 19.4ms
[121] label=1 pred=1 OK 20.8ms
[8] label=2 pred=2 OK 19.6ms
[139] label=2 pred=2 OK 20.3ms
[175] label=2 pred=2 OK 20.0ms
[151] label=1 pred=1 OK 20.0ms
[158] label=2 pred=2 OK 20.3ms
[50] label=1 pred=1 OK 20.8ms
[86] label=2 pred=2 OK 20.2ms
[82] label=2 pred=1 NG 19.5ms
[144] label=2 pred=2 OK 19.8ms
[160] label=0 pred=0 OK 21.1ms
[17] label=1 pred=1 OK 20.7ms
[169] label=2 pred=2 OK 21.7ms
[161] label=2 pred=2 OK 20.6ms
[148] label=2 pred=2 OK 20.4ms
[136] label=1 pred=1 OK 20.2ms
[97] label=1 pred=1 OK 19.6ms
[192] label=1 pred=2 NG 20.4ms
[181] label=1 pred=1 OK 19.7ms
[183] label=0 pred=0 OK 21.0ms
[24] label=2 pred=2 OK 19.8ms
[19] label=2 pred=2 OK 20.0ms
[165] label=2 pred=2 OK 19.9ms
[174] label=1 pred=1 OK 20.7ms
[96] label=1 pred=2 NG 20.5ms
result: 169/200 correct, errors=0, accuracy=84.50%
```






