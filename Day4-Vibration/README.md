# Day4: 진동 데이터 기반 예지보전(PdM) TinyML (NUCLEO-F411RE + X-CUBE-AI)

## 0. 산업계 예지보전(PdM) 관점
- 센서: 가속도계(예: ADXL345/MPU6050/IEPE)로 설비 진동 측정
- 목적: 고장 후 수리(사후보전) -> 이상 조기 탐지/분류(예지보전)
- 본 예제: 진동 1축 윈도우(256 samples)를 MCU에서 분류
  - `0: normal`      (정상 운전)
  - `1: unbalance`   (질량 불균형/편심, 회전 주기 성분 증가)
  - `2: bearing`     (베어링 결함, 충격성/고주파 성분 증가)

> 실제 현장 적용 시에는 설비별 정상/고장 데이터로 재학습 필요.

## 1. 구조
- PC: 데이터 생성/학습 -> `vib_int8.tflite` 생성 -> UART로 윈도우 전송/결과 확인
- MCU(F411): X-CUBE-AI로 추론, UART로 클래스 반환, LD2 Ready/Busy 표시
- 입력: `int8 [1, 256, 1]` (진동 윈도우 256샘플, 1채널)

## 2. 파일
- `pc/make_vibration_dataset.py` : 합성 진동 데이터 생성 또는 CSV 로드 -> `vib_train.npz`/`vib_test.npz`
- `pc/train_vibration_tflite.py` : 1D CNN 학습 + `vib_float32.tflite`, `vib_int8.tflite` 생성
- `pc/make_validation_data.py` : X-CUBE-AI validation용 `validation_vib_int8.npz` 생성
- `pc/pc_vibration_uart.py` : 1개 윈도우를 MCU로 보내고 결과 확인
- `pc/pc_vibration_uart_batch.py` : 여러 샘플 연속 테스트(accuracy)
- `board/app_x-cube-ai.c` : F411_AI용 실시간 추론 코드(AA55 + int8 payload)

## 3. PC 실행 (합성 데이터, 즉시 가능)
```bat
pip install numpy tensorflow pyserial pillow matplotlib
md Vibration
cd Vibration
md pc
cd pc

python make_vibration_dataset.py --source synthetic --out_dir .
python train_vibration_tflite.py --data_dir . --out_dir .
python make_validation_data.py --tflite vib_int8.tflite --test_npz vib_test.npz --out validation_vib_int8.npz
```

```
(base) C:\Users\Administrator>cd C:\Users\Administrator\Vibration\pc

(base) C:\Users\Administrator\Vibration\pc>python make_vibration_dataset.py --source synthetic --out_dir .
saved: vib_train.npz vib_test.npz
train: (2880, 256, 1) (2880,) test: (720, 256, 1) (720,)
classes: ['normal', 'unbalance', 'bearing']
  0 normal: train=963 test=237
  1 unbalance: train=964 test=236
  2 bearing: train=953 test=247

(base) C:\Users\Administrator\Vibration\pc>python train_vibration_tflite.py --data_dir . --out_dir .
2026-12-09 22:44:22.466572: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 22:44:23.638521: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 22:44:29.188650: I tensorflow/core/platform/cpu_feature_guard.cc:210] This TensorFlow binary is optimized to use available CPU instructions in performance-critical operations.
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
36/36 - 2s - 54ms/step - accuracy: 0.5516 - loss: 1.0651 - val_accuracy: 0.5938 - val_loss: 0.9885
Epoch 2/15
36/36 - 0s - 10ms/step - accuracy: 0.6554 - loss: 0.7749 - val_accuracy: 0.6944 - val_loss: 0.5662
Epoch 3/15
36/36 - 0s - 10ms/step - accuracy: 0.7439 - loss: 0.4818 - val_accuracy: 0.7587 - val_loss: 0.4500
Epoch 4/15
36/36 - 0s - 10ms/step - accuracy: 0.7808 - loss: 0.4255 - val_accuracy: 0.8073 - val_loss: 0.4192
Epoch 5/15
36/36 - 0s - 11ms/step - accuracy: 0.8090 - loss: 0.3997 - val_accuracy: 0.8576 - val_loss: 0.3874
Epoch 6/15
36/36 - 0s - 10ms/step - accuracy: 0.7964 - loss: 0.3878 - val_accuracy: 0.7726 - val_loss: 0.3983
Epoch 7/15
36/36 - 0s - 9ms/step - accuracy: 0.8333 - loss: 0.3576 - val_accuracy: 0.8351 - val_loss: 0.3569
Epoch 8/15
36/36 - 0s - 10ms/step - accuracy: 0.8611 - loss: 0.3294 - val_accuracy: 0.8785 - val_loss: 0.3129
Epoch 9/15
36/36 - 0s - 10ms/step - accuracy: 0.8672 - loss: 0.3086 - val_accuracy: 0.8698 - val_loss: 0.2976
Epoch 10/15
36/36 - 0s - 11ms/step - accuracy: 0.8394 - loss: 0.3303 - val_accuracy: 0.8403 - val_loss: 0.3350
Epoch 11/15
36/36 - 0s - 10ms/step - accuracy: 0.8733 - loss: 0.2865 - val_accuracy: 0.8924 - val_loss: 0.2733
Epoch 12/15
36/36 - 0s - 9ms/step - accuracy: 0.8798 - loss: 0.2692 - val_accuracy: 0.8958 - val_loss: 0.2667
Epoch 13/15
36/36 - 0s - 9ms/step - accuracy: 0.8902 - loss: 0.2573 - val_accuracy: 0.8924 - val_loss: 0.2574
Epoch 14/15
36/36 - 0s - 9ms/step - accuracy: 0.8702 - loss: 0.2787 - val_accuracy: 0.8976 - val_loss: 0.2467
Epoch 15/15
36/36 - 0s - 10ms/step - accuracy: 0.8976 - loss: 0.2476 - val_accuracy: 0.8889 - val_loss: 0.2507
test_accuracy=0.9208 loss=0.2281
Saved artifact at 'C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmphmfxkbqs'. The following endpoints are available:

* Endpoint 'serve'
  args_0 (POSITIONAL_ONLY): TensorSpec(shape=(None, 256, 1), dtype=tf.float32, name='keras_tensor')
Output Type:
  TensorSpec(shape=(None, 3), dtype=tf.float32, name=None)
Captures:
  1666125194512: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666125194704: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153555792: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153558480: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153559440: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153557712: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153557520: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153558096: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153559632: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153560208: TensorSpec(shape=(), dtype=tf.resource, name=None)
WARNING: All log messages before absl::InitializeLog() is called are written to STDERR
W0000 00:00:1796823877.165525    1112 tf_tfl_flatbuffer_helpers.cc:365] Ignored output_format.
W0000 00:00:1796823877.165839    1112 tf_tfl_flatbuffer_helpers.cc:368] Ignored drop_control_dependency.
2026-12-09 22:44:37.167679: I tensorflow/cc/saved_model/reader.cc:83] Reading SavedModel from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmphmfxkbqs
2026-12-09 22:44:37.169373: I tensorflow/cc/saved_model/reader.cc:52] Reading meta graph with tags { serve }
2026-12-09 22:44:37.169524: I tensorflow/cc/saved_model/reader.cc:147] Reading SavedModel debug info (if present) from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmphmfxkbqs
I0000 00:00:1796823877.179035    1112 mlir_graph_optimization_pass.cc:425] MLIR V1 optimization pass is not enabled
2026-12-09 22:44:37.180907: I tensorflow/cc/saved_model/loader.cc:236] Restoring SavedModel bundle.
2026-12-09 22:44:37.234475: I tensorflow/cc/saved_model/loader.cc:220] Running initialization op on SavedModel bundle at path: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmphmfxkbqs
2026-12-09 22:44:37.247962: I tensorflow/cc/saved_model/loader.cc:471] SavedModel load for tags { serve }; Status: success: OK. Took 80290 microseconds.
2026-12-09 22:44:37.271428: I tensorflow/compiler/mlir/tensorflow/utils/dump_mlir_util.cc:269] disabling MLIR crash reproducer, set env var `MLIR_CRASH_REPRODUCER_DIRECTORY` to enable.
Saved artifact at 'C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp_izsbklf'. The following endpoints are available:

* Endpoint 'serve'
  args_0 (POSITIONAL_ONLY): TensorSpec(shape=(None, 256, 1), dtype=tf.float32, name='keras_tensor')
Output Type:
  TensorSpec(shape=(None, 3), dtype=tf.float32, name=None)
Captures:
  1666125194512: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666125194704: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153555792: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153558480: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153559440: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153557712: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153557520: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153558096: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153559632: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1666153560208: TensorSpec(shape=(), dtype=tf.resource, name=None)
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\convert.py:854: UserWarning: Statistics for quantized inputs were expected, but not specified; continuing anyway.
  warnings.warn(
W0000 00:00:1796823877.820906    1112 tf_tfl_flatbuffer_helpers.cc:365] Ignored output_format.
W0000 00:00:1796823877.821065    1112 tf_tfl_flatbuffer_helpers.cc:368] Ignored drop_control_dependency.
2026-12-09 22:44:37.822101: I tensorflow/cc/saved_model/reader.cc:83] Reading SavedModel from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp_izsbklf
2026-12-09 22:44:37.823623: I tensorflow/cc/saved_model/reader.cc:52] Reading meta graph with tags { serve }
2026-12-09 22:44:37.823721: I tensorflow/cc/saved_model/reader.cc:147] Reading SavedModel debug info (if present) from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp_izsbklf
2026-12-09 22:44:37.829896: I tensorflow/cc/saved_model/loader.cc:236] Restoring SavedModel bundle.
2026-12-09 22:44:37.867082: I tensorflow/cc/saved_model/loader.cc:220] Running initialization op on SavedModel bundle at path: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp_izsbklf
2026-12-09 22:44:37.879260: I tensorflow/cc/saved_model/loader.cc:471] SavedModel load for tags { serve }; Status: success: OK. Took 57162 microseconds.
fully_quantize: 0, inference_type: 6, input_inference_type: INT8, output_inference_type: INT8
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\interpreter.py:457: UserWarning:     Warning: tf.lite.Interpreter is deprecated and is scheduled for deletion in
    TF 2.20. Please use the LiteRT interpreter from the ai_edge_litert package.
    See the [migration guide](https://ai.google.dev/edge/litert/migration)
    for details.

  warnings.warn(_INTERPRETER_DELETION_WARNING)
INFO: Created TensorFlow Lite XNNPACK delegate for CPU.
int8 input [  1 256   1] <class 'numpy.int8'> (0.003921568393707275, -128)
int8 output [1 3] <class 'numpy.int8'> (0.00390625, -128)
sample pred 0 label 1
saved: vib_float32.tflite vib_int8.tflite

(base) C:\Users\Administrator\Vibration\pc>python make_validation_data.py --tflite vib_int8.tflite --test_npz vib_test.npz --out validation_vib_int8.npz
2026-12-09 22:44:41.639075: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 22:44:42.843373: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\interpreter.py:457: UserWarning:     Warning: tf.lite.Interpreter is deprecated and is scheduled for deletion in
    TF 2.20. Please use the LiteRT interpreter from the ai_edge_litert package.
    See the [migration guide](https://ai.google.dev/edge/litert/migration)
    for details.

  warnings.warn(_INTERPRETER_DELETION_WARNING)
INFO: Created TensorFlow Lite XNNPACK delegate for CPU.
saved validation_vib_int8.npz
x: (200, 256, 1) int8 y: (200,)
scale: 0.003921568393707275 zp: -128

(base) C:\Users\Administrator\Vibration\pc>
```

## 4. 실제/공개 데이터 사용 (선택)
Kaggle/공개 진동 데이터(예: CWRU Bearing Dataset, NASA IMS Bearing)를 CSV로 정리한 뒤 사용 가능.
CSV 형식(예):
```csv
v0,v1,...,v255,label
0.12,0.10,...,-0.03,normal
```
실행:
```bat
python make_vibration_dataset.py --source csv --csv "C:\path\vibration_windows.csv" --out_dir .
python train_vibration_tflite.py --data_dir . --out_dir .
```
주의: 샘플레이트/윈도우 길이/축/정규화가 학습과 MCU 입력(256, int8 quantize)과 같아야 함.

## 5. STM32 적용 (F411_AI 프로젝트 재사용)
1. CubeMX에서 F411_AI(또는 새 프로젝트)에 X-CUBE-AI 추가, 모델=`vib_int8.tflite` 로드/Analyze.

```


Analyzing model 
C:/Users/Administrator/STM32Cube/Repository//Packs/STMicroelectronics/X-CUBE-AI/10.2.1/Utilities/windows/stedgeai.exe analyze --target stm32f4 --name network -m C:/Users/Administrator/Vibration/pc/vib_int8.tflite --compression none --verbosity 1 --workspace C:/Users/ADMINI~1/AppData/Local/Temp/mxAI_workspace357021224390009441130785815292701 --output C:/Users/Administrator/.stm32cubemx/network_output 
ST Edge AI Core v2.2.0-20266 2adc00962 
Creating c (debug) info json file C:\Users\Administrator\.stm32cubemx\network_output\network_c_info.json 
  
 Exec/report summary (analyze) 
 -------------------------------------------------------------------------------------------------------------------------------- 
 model file         :   C:\Users\Administrator\Vibration\pc\vib_int8.tflite                                                       
 type               :   tflite                                                                                                    
 c_name             :   network                                                                                                   
 compression        :   none                                                                                                      
 options            :   allocate-inputs, allocate-outputs                                                                         
 optimization       :   balanced                                                                                                  
 target/series      :   stm32f4                                                                                                   
 workspace dir      :   C:\Users\ADMINI~1\AppData\Local\Temp\mxAI_workspace357021224390009441130785815292701                      
 output dir         :   C:\Users\Administrator\.stm32cubemx\network_output                                                        
 model_fmt          :   ss/sa per channel                                                                                         
 model_name         :   vib_int8                                                                                                  
 model_hash         :   0x396bc2d7cbc3d23448dce3c67decaf78                                                                        
 params #           :   10,083 items (10.18 KiB)                                                                                  
 -------------------------------------------------------------------------------------------------------------------------------- 
 input 1/1          :   'serving_default_keras_tensor0', int8(1x256x1), 256 Bytes, QLinear(0.003921568,-128,int8), activations    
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
elapsed time (analyze): 21.729s 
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

2. 생성 코드 기준 입출력 확인(예: 입력 256 bytes, 출력 3 bytes/class scores).
3. `board/app_x-cube-ai.c`를 `...\F411_AI\X-CUBE-AI\App\app_x-cube-ai.c`에 복사.

```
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


4. `Core/Src/main.c`는 아래 순서 유지:
   - `MX_USART2_UART_Init();`
   - `MX_X_CUBE_AI_Init();`
   - `while(1) { MX_X_CUBE_AI_Process(); }`
5. 빌드/플래시.

## 6. UART 실시간 테스트
프로토콜:
- PC -> MCU: `0xAA 0x55` + 256 bytes(int8)
- MCU -> PC: `R,<class>,<score_x1000>\r\n`

단일 테스트:
```bat
python pc_vibration_uart.py --port COM10 --test_npz vib_test.npz --index 0 --show
python pc_vibration_uart.py --port COM10 --test_npz vib_test.npz --random --show
```

배치 테스트(정확도):
```bat
python pc_vibration_uart_batch.py --port COM10 --test_npz vib_test.npz --n 200
python pc_vibration_uart_batch.py --port COM10 --test_npz vib_test.npz --n 200 --shuffle
```

정상 확인 예:
```text
source: vib_test.npz[12] label=2 bytes=256
pred : 2 (score~0.998)  pc_roundtrip=18.1ms
label: 2  OK
```

## 7. 새 TFLite를 다시 만들었을 때
- 데이터/모델이 바뀌면 CubeMX에서 새 `vib_int8.tflite` 재로드 -> 코드 재생성 -> `app_x-cube-ai.c` 재복사 -> 빌드/플래시 필요.
- MCU 펌웨어를 그대로 두고 배치 테스트만 돌리면 "현재 플래시된 모델" 검증.

## 8. 실제 센서 확장 아이디어
- ADXL345/MPU6050에서 1kHz~3.2kHz 등 고정 샘플레이트로 256샘플 윈도우 수집
- 평균 제거(DC offset), 정규화, 학습 시와 동일한 스케일/양자화 적용
- 특징 추가가 필요하면 FFT/RMS/crest factor를 PC에서 비교 후 TinyML 모델 확장
- 현장에서는 온도/회전속도(RPM)와 함께 멀티센서 예지보전으로 확장
