# Day3-PPG: PPG 센서 데이터 -> 학습 -> TFLite -> STM32(Nucleo-F411RE) UART 테스트

## 0. Kaggle 자료(찾은 후보)
- **Photoplethysmography (PPG) Dataset** (UCI, Kaggle): https://www.kaggle.com/datasets/ucimachinelearning/photoplethysmography-ppg-dataset
  - 라벨: `Normal` / `Myocardial Infarction (MI)` (이진 분류), CSV(약 63.8MB)
  - 다운로드는 Kaggle 로그인/계정 필요(웹 UI 또는 kaggle API). 이 프로젝트는 CSV를 내려받아 두면 `--source kaggle_csv`로 학습 가능.
- **PPG HR - Exercise 1** (Kaggle competition): https://www.kaggle.com/competitions/ppg-hr-exercise-1
  - raw PPG + accelerometer, HR 추정(회귀) 과제. 데이터 접근이 대회 참가/규칙 동의 필요할 수 있음.
- (참고, 비Kaggle) PPG-DaLiA(UCI), PhysioNet BIDMC 등도 실습에 자주 사용.

> 이 폴더는 **즉시 실행 가능**하도록 `synthetic`(합성 PPG) 모드를 기본 제공하고, Kaggle CSV가 있으면 같은 파이프라인으로 학습하도록 구성.

## 1. 목표/구성
- PC: PPG 윈도우 데이터 준비 -> 1D CNN 학습 -> int8 TFLite 변환
- MCU: NUCLEO-F411RE + X-CUBE-AI로 추론 (F411_AI 프로젝트 재사용)
- PC<->MCU: UART로 1개 윈도우 전송 후 결과 수신

기본 예제 라벨(합성 데이터, MAX30102 스타일 PPG 파형 모사):
- `0: normal` (정상 맥파)
- `1: tachy` (빠른 맥박/좁은 주기)
- `2: noisy` (노이즈/측정 불량)

입력: `int8 [1, 200, 1]` (200 샘플 윈도우, 1채널)

## 2. 파일
- `pc/make_ppg_dataset.py` : 합성 데이터 생성 또는 Kaggle CSV 로드 -> `ppg_train.npz`/`ppg_test.npz`
- `pc/train_ppg_tflite.py` : 학습 + `ppg_float32.tflite`, `ppg_int8.tflite` 생성
- `pc/make_validation_data.py` : X-CUBE-AI validation용 `validation_ppg_int8.npz` 생성
- `pc/pc_ppg_uart.py` : PC에서 1윈도우를 MCU로 보내고 결과 확인
- `board/app_x-cube-ai.c` : F411_AI용 실시간 추론 코드(AA55 + int8 payload)

## 3. PC 실행 (합성 데이터, 즉시 가능)
```bat
pip install numpy tensorflow pyserial pillow matplotlib
md PPG
cd PPG
md pc
cd pc

python make_ppg_dataset.py --source synthetic --out_dir .
python train_ppg_tflite.py --data_dir . --out_dir .
python make_validation_data.py --tflite ppg_int8.tflite --test_npz ppg_test.npz --out validation_ppg_int8.npz
```

```
(base) C:\Users\Administrator\PPG\pc>python make_ppg_dataset.py --source synthetic --out_dir .
saved: ppg_train.npz ppg_test.npz
train: (2880, 200, 1) (2880,) test: (720, 200, 1) (720,)
classes: ['normal', 'tachy', 'noisy']
  0 normal: train=967 test=233
  1 tachy: train=971 test=229
  2 noisy: train=942 test=258

(base) C:\Users\Administrator\PPG\pc>python train_ppg_tflite.py --data_dir . --out_dir .
2026-12-09 21:46:57.763832: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 21:46:59.063680: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 21:47:04.163032: I tensorflow/core/platform/cpu_feature_guard.cc:210] This TensorFlow binary is optimized to use available CPU instructions in performance-critical operations.
To enable the following instructions: SSE3 SSE4.1 SSE4.2 AVX AVX2 FMA, in other operations, rebuild TensorFlow with the appropriate compiler flags.
Model: "functional"
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┓
┃ Layer (type)                         ┃ Output Shape                ┃         Param # ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━┩
│ input_layer (InputLayer)             │ (None, 200, 1)              │               0 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ conv1d (Conv1D)                      │ (None, 200, 16)             │             160 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ max_pooling1d (MaxPooling1D)         │ (None, 100, 16)             │               0 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ conv1d_1 (Conv1D)                    │ (None, 100, 32)             │           3,616 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ max_pooling1d_1 (MaxPooling1D)       │ (None, 50, 32)              │               0 │
├──────────────────────────────────────┼─────────────────────────────┼─────────────────┤
│ conv1d_2 (Conv1D)                    │ (None, 50, 32)              │           5,152 │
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
45/45 ━━━━━━━━━━━━━━━━━━━━ 2s 16ms/step - accuracy: 0.3852 - loss: 1.0862 - val_accuracy: 0.9042 - val_loss: 0.9716
Epoch 2/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 1s 10ms/step - accuracy: 0.8230 - loss: 0.8430 - val_accuracy: 0.9361 - val_loss: 0.4089
Epoch 3/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 1s 11ms/step - accuracy: 0.9412 - loss: 0.3429 - val_accuracy: 0.9861 - val_loss: 0.1403
Epoch 4/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9889 - loss: 0.1178 - val_accuracy: 0.9944 - val_loss: 0.0638
Epoch 5/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9936 - loss: 0.0632 - val_accuracy: 0.9889 - val_loss: 0.0666
Epoch 6/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9949 - loss: 0.0441 - val_accuracy: 0.9986 - val_loss: 0.0297
Epoch 7/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9988 - loss: 0.0275 - val_accuracy: 0.9986 - val_loss: 0.0202
Epoch 8/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9988 - loss: 0.0181 - val_accuracy: 1.0000 - val_loss: 0.0180
Epoch 9/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 8ms/step - accuracy: 0.9938 - loss: 0.0281 - val_accuracy: 0.9958 - val_loss: 0.0367
Epoch 10/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9957 - loss: 0.0217 - val_accuracy: 1.0000 - val_loss: 0.0101
Epoch 11/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9997 - loss: 0.0105 - val_accuracy: 0.9944 - val_loss: 0.0261
Epoch 12/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9960 - loss: 0.0160 - val_accuracy: 0.9944 - val_loss: 0.0196
Epoch 13/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 10ms/step - accuracy: 0.9951 - loss: 0.0205 - val_accuracy: 1.0000 - val_loss: 0.0065
Epoch 14/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9994 - loss: 0.0106 - val_accuracy: 1.0000 - val_loss: 0.0057
Epoch 15/15
45/45 ━━━━━━━━━━━━━━━━━━━━ 0s 9ms/step - accuracy: 0.9996 - loss: 0.0059 - val_accuracy: 1.0000 - val_loss: 0.0056
test_accuracy=1.0000 loss=0.0056
Saved artifact at 'C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpa1w0i_q2'. The following endpoints are available:

* Endpoint 'serve'
  args_0 (POSITIONAL_ONLY): TensorSpec(shape=(None, 200, 1), dtype=tf.float32, name='keras_tensor')
Output Type:
  TensorSpec(shape=(None, 3), dtype=tf.float32, name=None)
Captures:
  1859020514768: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859020513616: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048763088: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048762896: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048765008: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048763280: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048764624: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048763664: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048765200: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048765776: TensorSpec(shape=(), dtype=tf.resource, name=None)
WARNING: All log messages before absl::InitializeLog() is called are written to STDERR
W0000 00:00:1796820433.825472   20940 tf_tfl_flatbuffer_helpers.cc:365] Ignored output_format.
W0000 00:00:1796820433.826024   20940 tf_tfl_flatbuffer_helpers.cc:368] Ignored drop_control_dependency.
2026-12-09 21:47:13.831901: I tensorflow/cc/saved_model/reader.cc:83] Reading SavedModel from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpa1w0i_q2
2026-12-09 21:47:13.837597: I tensorflow/cc/saved_model/reader.cc:52] Reading meta graph with tags { serve }
2026-12-09 21:47:13.837751: I tensorflow/cc/saved_model/reader.cc:147] Reading SavedModel debug info (if present) from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpa1w0i_q2
I0000 00:00:1796820433.852219   20940 mlir_graph_optimization_pass.cc:425] MLIR V1 optimization pass is not enabled
2026-12-09 21:47:13.854340: I tensorflow/cc/saved_model/loader.cc:236] Restoring SavedModel bundle.
2026-12-09 21:47:13.930074: I tensorflow/cc/saved_model/loader.cc:220] Running initialization op on SavedModel bundle at path: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpa1w0i_q2
2026-12-09 21:47:13.944993: I tensorflow/cc/saved_model/loader.cc:471] SavedModel load for tags { serve }; Status: success: OK. Took 113647 microseconds.
2026-12-09 21:47:14.037174: I tensorflow/compiler/mlir/tensorflow/utils/dump_mlir_util.cc:269] disabling MLIR crash reproducer, set env var `MLIR_CRASH_REPRODUCER_DIRECTORY` to enable.
Saved artifact at 'C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpknem8462'. The following endpoints are available:

* Endpoint 'serve'
  args_0 (POSITIONAL_ONLY): TensorSpec(shape=(None, 200, 1), dtype=tf.float32, name='keras_tensor')
Output Type:
  TensorSpec(shape=(None, 3), dtype=tf.float32, name=None)
Captures:
  1859020514768: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859020513616: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048763088: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048762896: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048765008: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048763280: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048764624: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048763664: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048765200: TensorSpec(shape=(), dtype=tf.resource, name=None)
  1859048765776: TensorSpec(shape=(), dtype=tf.resource, name=None)
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\convert.py:854: UserWarning: Statistics for quantized inputs were expected, but not specified; continuing anyway.
  warnings.warn(
W0000 00:00:1796820434.802105   20940 tf_tfl_flatbuffer_helpers.cc:365] Ignored output_format.
W0000 00:00:1796820434.802267   20940 tf_tfl_flatbuffer_helpers.cc:368] Ignored drop_control_dependency.
2026-12-09 21:47:14.803321: I tensorflow/cc/saved_model/reader.cc:83] Reading SavedModel from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpknem8462
2026-12-09 21:47:14.804908: I tensorflow/cc/saved_model/reader.cc:52] Reading meta graph with tags { serve }
2026-12-09 21:47:14.805033: I tensorflow/cc/saved_model/reader.cc:147] Reading SavedModel debug info (if present) from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpknem8462
2026-12-09 21:47:14.813115: I tensorflow/cc/saved_model/loader.cc:236] Restoring SavedModel bundle.
2026-12-09 21:47:14.849964: I tensorflow/cc/saved_model/loader.cc:220] Running initialization op on SavedModel bundle at path: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpknem8462
2026-12-09 21:47:14.863111: I tensorflow/cc/saved_model/loader.cc:471] SavedModel load for tags { serve }; Status: success: OK. Took 59789 microseconds.
fully_quantize: 0, inference_type: 6, input_inference_type: INT8, output_inference_type: INT8
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\interpreter.py:457: UserWarning:     Warning: tf.lite.Interpreter is deprecated and is scheduled for deletion in
    TF 2.20. Please use the LiteRT interpreter from the ai_edge_litert package.
    See the [migration guide](https://ai.google.dev/edge/litert/migration)
    for details.

  warnings.warn(_INTERPRETER_DELETION_WARNING)
INFO: Created TensorFlow Lite XNNPACK delegate for CPU.
int8 input [  1 200   1] <class 'numpy.int8'> (0.003921568859368563, -128)
int8 output [1 3] <class 'numpy.int8'> (0.00390625, -128)
sample pred 0 label 0
saved: ppg_float32.tflite ppg_int8.tflite

(base) C:\Users\Administrator\PPG\pc>python make_validation_data.py --tflite ppg_int8.tflite --test_npz ppg_test.npz --out validation_ppg_int8.npz
2026-12-09 21:47:19.699528: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 21:47:20.954606: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\interpreter.py:457: UserWarning:     Warning: tf.lite.Interpreter is deprecated and is scheduled for deletion in
    TF 2.20. Please use the LiteRT interpreter from the ai_edge_litert package.
    See the [migration guide](https://ai.google.dev/edge/litert/migration)
    for details.

  warnings.warn(_INTERPRETER_DELETION_WARNING)
INFO: Created TensorFlow Lite XNNPACK delegate for CPU.
saved validation_ppg_int8.npz
x: (200, 200, 1) int8 y: (200, 3)
scale: 0.003921568859368563 zp: -128
```


## 4. Kaggle CSV로 학습(선택)
1. Kaggle에서 `PPG_Dataset.csv` 다운로드(로그인 필요)
2. 실행:
```bat
python make_ppg_dataset.py --source kaggle_csv --csv "C:\path\PPG_Dataset.csv" --out_dir .
python train_ppg_tflite.py --data_dir . --out_dir .
```
주의: Kaggle UCI PPG 데이터는 라벨/컬럼 구조가 합성 데이터와 다를 수 있어 로더에서 컬럼명(`Label`)을 맞춘다. (필요 시 `make_ppg_dataset.py` 수정)

## 5. STM32 적용 (F411_AI 프로젝트 재사용)
1. CubeMX에서 F411_AI(또는 새 프로젝트)에 X-CUBE-AI 추가, 모델=`ppg_int8.tflite` 로드/Analyze.

```


Analyzing model 
C:/Users/Administrator/STM32Cube/Repository//Packs/STMicroelectronics/X-CUBE-AI/10.2.1/Utilities/windows/stedgeai.exe analyze --target stm32f4 --name network -m C:/Users/Administrator/PPG/pc/ppg_int8.tflite --compression none --verbosity 1 --workspace C:/Users/ADMINI~1/AppData/Local/Temp/mxAI_workspace323034154747009974204415040173079 --output C:/Users/Administrator/.stm32cubemx/network_output 
ST Edge AI Core v2.2.0-20266 2adc00962 
Creating c (debug) info json file C:\Users\Administrator\.stm32cubemx\network_output\network_c_info.json 
  
 Exec/report summary (analyze) 
 -------------------------------------------------------------------------------------------------------------------------------- 
 model file         :   C:\Users\Administrator\PPG\pc\ppg_int8.tflite                                                             
 type               :   tflite                                                                                                    
 c_name             :   network                                                                                                   
 compression        :   none                                                                                                      
 options            :   allocate-inputs, allocate-outputs                                                                         
 optimization       :   balanced                                                                                                  
 target/series      :   stm32f4                                                                                                   
 workspace dir      :   C:\Users\ADMINI~1\AppData\Local\Temp\mxAI_workspace323034154747009974204415040173079                      
 output dir         :   C:\Users\Administrator\.stm32cubemx\network_output                                                        
 model_fmt          :   ss/sa per channel                                                                                         
 model_name         :   ppg_int8                                                                                                  
 model_hash         :   0x5dd63c1d2a2826d65af3627231963053                                                                        
 params #           :   10,083 items (10.18 KiB)                                                                                  
 -------------------------------------------------------------------------------------------------------------------------------- 
 input 1/1          :   'serving_default_keras_tensor0', int8(1x200x1), 200 Bytes, QLinear(0.003921569,-128,int8), activations    
 output 1/1         :   'nl_18', int8(1x3), 3 Bytes, QLinear(0.003906250,-128,int8), activations                                  
 macc               :   652,480                                                                                                   
 weights (ro)       :   10,428 B (10.18 KiB) (1 segment) / -29,904(-74.1%) vs float model                                         
 activations (rw)   :   10,912 B (10.66 KiB) (1 segment) *                                                                        
 ram (total)        :   10,912 B (10.66 KiB) = 10,912 + 0 + 0                                                                     
 -------------------------------------------------------------------------------------------------------------------------------- 
 (*) 'input'/'output' buffers are allocated in the activations buffer 
Computing AI RT data/code size (target=stm32f4).. 
 Model name - ppg_int8 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 m_id   layer (original)                   oshape                 param/size         macc                    connected to 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 0      serving_default_keras_tensor0 ()   [b:1,h:200,c:1] 
        reshape_0 (EXPAND_DIMS)            [b:1,h:1,w:200,c:1]                              serving_default_keras_tensor0 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 1      conv2d_1 (CONV_2D)                 [b:1,h:1,w:200,c:16]   160/208          28,816                       reshape_0 
        nl_1_nl (CONV_2D)                  [b:1,h:1,w:200,c:16]                     3,200                        conv2d_1 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 2      reshape_2 (RESHAPE)                [b:1,h:200,c:16]                                                       nl_1_nl 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 3      reshape_3 (EXPAND_DIMS)            [b:1,h:1,w:200,c:16]                                                 reshape_2 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 4      pool_4 (MAX_POOL_2D)               [b:1,h:1,w:100,c:16]                     3,200                       reshape_3 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 5      reshape_5 (RESHAPE)                [b:1,h:100,c:16]                                                        pool_4 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 6      reshape_6 (EXPAND_DIMS)            [b:1,h:1,w:100,c:16]                                                 reshape_5 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 7      conv2d_7 (CONV_2D)                 [b:1,h:1,w:100,c:32]   3,616/3,712     358,432                       reshape_6 
        nl_7_nl (CONV_2D)                  [b:1,h:1,w:100,c:32]                     3,200                        conv2d_7 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 8      reshape_8 (RESHAPE)                [b:1,h:100,c:32]                                                       nl_7_nl 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 9      reshape_9 (EXPAND_DIMS)            [b:1,h:1,w:100,c:32]                                                 reshape_8 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 10     pool_10 (MAX_POOL_2D)              [b:1,h:1,w:50,c:32]                      3,200                       reshape_9 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 11     reshape_11 (RESHAPE)               [b:1,h:50,c:32]                                                        pool_10 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 12     reshape_12 (EXPAND_DIMS)           [b:1,h:1,w:50,c:32]                                                 reshape_11 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 13     conv2d_13 (CONV_2D)                [b:1,h:1,w:50,c:32]    5,152/5,248     256,032                      reshape_12 
        nl_13_nl (CONV_2D)                 [b:1,h:1,w:50,c:32]                      1,600                       conv2d_13 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 14     reshape_14 (RESHAPE)               [b:1,h:50,c:32]                                                       nl_13_nl 
 ------ ---------------------------------- ---------------------- ------------- --------- ------------------------------- 
 15     pool_15 (MEAN)                     [b:1,h:1,c:32]                           1,600                      reshape_14 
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
 model: macc=660,512 weights=10,428 activations=-- io=-- 
 Number of operations per c-layer 
 ------- ------ ---------------------------- --------- ------------ 
 c_id    m_id   name (type)                        #op         type 
 ------- ------ ---------------------------- --------- ------------ 
 0       1      conv2d_1 (Conv2D)               28,816   smul_s8_s8 
 1       4      pool_4 (Pool)                    3,200   smul_s8_s8 
 2       7      conv2d_7_pad_before (Pad)            0   smul_s8_s8 
 3       7      conv2d_7 (Conv2D)              358,432   smul_s8_s8 
 4       10     pool_10 (Pool)                   3,200   smul_s8_s8 
 5       13     conv2d_13_pad_before (Pad)           0   smul_s8_s8 
 6       13     conv2d_13 (Conv2D)             256,032   smul_s8_s8 
 7       15     pool_15 (Pool)                   1,600   smul_s8_s8 
 8       16     gemm_16 (Dense)                  1,056   smul_s8_s8 
 9       17     gemm_17 (Dense)                     99   smul_s8_s8 
 10      18     nl_18 (Nonlinearity)                45     op_s8_s8 
 ------- ------ ---------------------------- --------- ------------ 
 total                                         652,480 
 Number of operation types 
 ---------------- --------- ----------- 
 operation type           #           % 
 ---------------- --------- ----------- 
 smul_s8_s8         652,435      100.0% 
 op_s8_s8                45        0.0% 
 Complexity report (model) 
 ------ -------------------- ------------------------- ------------------------- -------- 
 m_id   name                 c_macc                    c_rom                     c_id 
 ------ -------------------- ------------------------- ------------------------- -------- 
 1      conv2d_1             ||                 4.4%   |                  2.0%   [0] 
 4      pool_4               |                  0.5%   |                  0.0%   [1] 
 7      conv2d_7             ||||||||||||||||  54.9%   |||||||||||       35.6%   [2, 3] 
 10     pool_10              |                  0.5%   |                  0.0%   [4] 
 13     conv2d_13            |||||||||||       39.2%   ||||||||||||||||  50.3%   [5, 6] 
 15     pool_15              |                  0.2%   |                  0.0%   [7] 
 16     tfl_pseudo_qconst3   |                  0.2%   ||||              11.0%   [8] 
 17     tfl_pseudo_qconst1   |                  0.0%   |                  1.0%   [9] 
 18     nl_18                |                  0.0%   |                  0.0%   [10] 
 ------ -------------------- ------------------------- ------------------------- -------- 
 macc=652,480 weights=10,428 act=10,912 ram_io=0 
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
 activations                           0        0       0   10,912 
 io                                    0        0       0        0 
 ------------------------------ -------- -------- ------- -------- 
 TOTAL                            27,884   11,505   3,848   11,148 
 ------------------------------ -------- -------- ------- -------- 
 *  toolchain objects (libm/libgcc*) 
 ** RT AI runtime objects (kernels+infrastructure) 
  Summary - "stm32f4" target 
  --------------------------------------------------- 
               FLASH (ro)      %*   RAM (rw)       % 
  --------------------------------------------------- 
  RT total         32,805   75.9%      4,084   27.2% 
  --------------------------------------------------- 
  TOTAL            43,237             14,996 
  --------------------------------------------------- 
  *  rt/total 
Creating txt report file C:\Users\Administrator\.stm32cubemx\network_output\network_analyze_report.txt 
elapsed time (analyze): 28.146s 
Model file:      ppg_int8.tflite 
Total Flash:     43233 B (42.22 KiB) 
    Weights:     10428 B (10.18 KiB) 
    Library:     32805 B (32.04 KiB) 
Total Ram:       14996 B (14.64 KiB) 
    Activations: 10912 B (10.66 KiB) 
    Library:     4084 B (3.99 KiB) 
    Input:       200 B (included in Activations) 
    Output:      3 B (included in Activations) 
Done 
Analyze complete on AI model
```

2. `D:\github\mcu_ml\Day3-PPG\board\app_x-cube-ai.c`를 `...\F411_AI\X-CUBE-AI\App\app_x-cube-ai.c`로 복사.
   - 입력 길이가 200이므로 코드의 `AI_NETWORK_IN_1_SIZE_BYTES`/프로토콜 payload는 생성된 네트워크 값에 맞게 동작(코드는 버퍼 크기 매크로 사용).
3. `main.c`는 `MX_USART2_UART_Init()` -> `MX_X_CUBE_AI_Init()` 후 `while(1) MX_X_CUBE_AI_Process();`
4. 빌드/플래시, LD2 ON 확인.

## 6. UART 실시간 테스트
```bat
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show
```
MCU 응답: `R,<class>,<score_x1000>\r\n`

## 7. 실제 MAX30102로 확장할 때
- MAX30102(Arduino/STM32)에서 IR/Red 샘플을 일정 샘플레이트(예: 100Hz)로 수집.
- DC 제거/정규화/윈도우(200샘플)로 PC 학습 데이터 형식과 동일하게 맞춤.
- 동일한 양자화(`q = round(x/scale + zp)`) 적용 후 UART 프레임 전송.
- 센서 노이즈/피부/모션 영향이 크므로 실제 데이터로 재학습 권장.
