<<<<<<< HEAD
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
- `pc/pc_ppg_uart.py` : PC에서 1개 윈도우를 MCU로 보내고 결과 확인
- `pc/pc_ppg_uart_batch.py` : 테스트셋 여러 개를 연속 전송해 정확도(accuracy) 확인
- `board/app_x-cube-ai.c` : F411_AI용 실시간 추론 코드(AA55 + int8 payload, LD2 Ready/Busy)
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

* 원본

```c

/**
  ******************************************************************************
  * @file    app_x-cube-ai.c
  * @author  X-CUBE-AI C code generator
  * @brief   AI program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */

#ifdef __cplusplus
 extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/

#if defined ( __ICCARM__ )
#elif defined ( __CC_ARM ) || ( __GNUC__ )
#endif

/* System headers */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <inttypes.h>
#include <string.h>

#include "app_x-cube-ai.h"
#include "bsp_ai.h"
#include "aiValidation.h"
#include "ai_datatypes_defines.h"

/* USER CODE BEGIN includes */
/* USER CODE END includes */

/* IO buffers ----------------------------------------------------------------*/

DEF_DATA_IN

DEF_DATA_OUT
/* Activations buffers -------------------------------------------------------*/

AI_ALIGNED(32)
static uint8_t pool0[AI_NETWORK_DATA_ACTIVATION_1_SIZE];

ai_handle data_activations0[] = {pool0};

/* Entry points --------------------------------------------------------------*/

void MX_X_CUBE_AI_Init(void)
{
    MX_UARTx_Init();
    aiValidationInit();
    /* USER CODE BEGIN 5 */
    /* USER CODE END 5 */
}

void MX_X_CUBE_AI_Process(void)
{
    aiValidationProcess();
    /* USER CODE BEGIN 6 */
    /* USER CODE END 6 */
}
/* Multiple network support --------------------------------------------------*/

#include <string.h>
#include "ai_datatypes_defines.h"

static const ai_network_entry_t networks[AI_MNETWORK_NUMBER] = {
    {
        .name = (const char *)AI_NETWORK_MODEL_NAME,
        .config = AI_NETWORK_DATA_CONFIG,
        .ai_get_report = ai_network_get_report,
        .ai_create = ai_network_create,
        .ai_destroy = ai_network_destroy,
        .ai_get_error = ai_network_get_error,
        .ai_init = ai_network_init,
        .ai_run = ai_network_run,
        .ai_forward = ai_network_forward,
        .ai_data_params_get = ai_network_data_params_get,
        .activations = data_activations0
    },
};

struct network_instance {
     const ai_network_entry_t *entry;
     ai_handle handle;
     ai_network_params params;
};

/* Number of instance is aligned on the number of network */
AI_STATIC struct network_instance gnetworks[AI_MNETWORK_NUMBER] = {0};

AI_DECLARE_STATIC
ai_bool ai_mnetwork_is_valid(const char* name,
        const ai_network_entry_t *entry)
{
    if (name && (strlen(entry->name) == strlen(name)) &&
            (strncmp(entry->name, name, strlen(entry->name)) == 0))
        return true;
    return false;
}

AI_DECLARE_STATIC
struct network_instance *ai_mnetwork_handle(struct network_instance *inst)
{
    for (int i=0; i<AI_MNETWORK_NUMBER; i++) {
        if ((inst) && (&gnetworks[i] == inst))
            return inst;
        else if ((!inst) && (gnetworks[i].entry == NULL))
            return &gnetworks[i];
    }
    return NULL;
}

AI_DECLARE_STATIC
void ai_mnetwork_release_handle(struct network_instance *inst)
{
    for (int i=0; i<AI_MNETWORK_NUMBER; i++) {
        if ((inst) && (&gnetworks[i] == inst)) {
            gnetworks[i].entry = NULL;
            return;
        }
    }
}

AI_API_ENTRY
const char* ai_mnetwork_find(const char *name, ai_int idx)
{
    const ai_network_entry_t *entry;

    for (int i=0; i<AI_MNETWORK_NUMBER; i++) {
        entry = &networks[i];
        if (ai_mnetwork_is_valid(name, entry))
            return entry->name;
        else {
            if (!idx--)
                return entry->name;
        }
    }
    return NULL;
}

AI_API_ENTRY
ai_error ai_mnetwork_create(const char *name, ai_handle* network,
        const ai_buffer* network_config)
{
    const ai_network_entry_t *entry;
    const ai_network_entry_t *found = NULL;
    ai_error err;
    struct network_instance *inst = ai_mnetwork_handle(NULL);

    if (!inst) {
        err.type = AI_ERROR_ALLOCATION_FAILED;
        err.code = AI_ERROR_CODE_NETWORK;
        return err;
    }

    for (int i=0; i<AI_MNETWORK_NUMBER; i++) {
        entry = &networks[i];
        if (ai_mnetwork_is_valid(name, entry)) {
            found = entry;
            break;
        }
    }

    if (!found) {
        err.type = AI_ERROR_INVALID_PARAM;
        err.code = AI_ERROR_CODE_NETWORK;
        return err;
    }

    if (network_config == NULL)
        err = found->ai_create(network, found->config);
    else
        err = found->ai_create(network, network_config);
    if ((err.code == AI_ERROR_CODE_NONE) && (err.type == AI_ERROR_NONE)) {
        inst->entry = found;
        inst->handle = *network;
        *network = (ai_handle*)inst;
    }

    return err;
}

AI_API_ENTRY
ai_handle ai_mnetwork_destroy(ai_handle network)
{
    struct network_instance *inn;
    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn) {
        ai_handle hdl = inn->entry->ai_destroy(inn->handle);
        if (hdl != inn->handle) {
            ai_mnetwork_release_handle(inn);
            network = AI_HANDLE_NULL;
        }
    }
    return network;
}

AI_API_ENTRY
ai_bool ai_mnetwork_get_report(ai_handle network, ai_network_report* report)
{
    struct network_instance *inn;
    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn)
        return inn->entry->ai_get_report(inn->handle, report);
    else
        return false;
}

AI_API_ENTRY
ai_error ai_mnetwork_get_error(ai_handle network)
{
    struct network_instance *inn;
    ai_error err;
    err.type = AI_ERROR_INVALID_PARAM;
    err.code = AI_ERROR_CODE_NETWORK;

    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn)
        return inn->entry->ai_get_error(inn->handle);
    else
        return err;
}

AI_API_ENTRY
ai_bool ai_mnetwork_init(ai_handle network)
{
    struct network_instance *inn;
    ai_network_params par;

    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn) {
        inn->entry->ai_data_params_get(&par);
        for (int idx=0; idx < par.map_activations.size; idx++)
          AI_BUFFER_ARRAY_ITEM_SET_ADDRESS(&par.map_activations, idx, inn->entry->activations[idx]);
        return inn->entry->ai_init(inn->handle, &par);
    }
    else
        return false;
}

AI_API_ENTRY
ai_i32 ai_mnetwork_run(ai_handle network, const ai_buffer* input,
        ai_buffer* output)
{
    struct network_instance* inn;
    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn)
        return inn->entry->ai_run(inn->handle, input, output);
    else
        return 0;
}

AI_API_ENTRY
ai_i32 ai_mnetwork_forward(ai_handle network, const ai_buffer* input)
{
    struct network_instance *inn;
    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn)
        return inn->entry->ai_forward(inn->handle, input);
    else
        return 0;
}

AI_API_ENTRY
 int ai_mnetwork_get_private_handle(ai_handle network,
         ai_handle *phandle,
         ai_network_params *pparams)
 {
     struct network_instance* inn;
     inn =  ai_mnetwork_handle((struct network_instance *)network);
     if (inn && phandle && pparams) {
         *phandle = inn->handle;
         *pparams = inn->params;
         return 0;
     }
     else
         return -1;
 }

#ifdef __cplusplus
}
#endif

```

* 수정본

```c
/**
  ******************************************************************************
  * @file    app_x-cube-ai.c
  * @brief   PPG realtime UART inference (PC window -> UART -> ai_run -> UART)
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

/* IO buffers ----------------------------------------------------------------*/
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

/* Activations buffers -------------------------------------------------------*/
AI_ALIGNED(32)
static uint8_t pool0[AI_NETWORK_DATA_ACTIVATION_1_SIZE];
ai_handle data_activations0[] = {pool0};

/* AI objects ----------------------------------------------------------------*/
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
  ai_error err;
  err = ai_network_create_and_init(&network, act_addr, NULL);
  if (err.type != AI_ERROR_NONE) {
    ai_log_err(err, "ai_network_create_and_init");
    return -1;
  }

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
  ai_i32 batch;
  batch = ai_network_run(network, ai_input, ai_output);
  if (batch != 1) {
    ai_log_err(ai_network_get_error(network), "ai_network_run");
    return -1;
  }
  return 0;
}

/* USER CODE BEGIN 2 */
/*
 * Protocol (binary):
 *  PC -> MCU: 0xAA 0x55 + AI_NETWORK_IN_1_SIZE_BYTES bytes int8 (PPG window)
 *  MCU -> PC: "R,<class>,<score_x1000>\r\n" / "E,...\r\n"
 *
 * For ppg_int8.tflite (200x1 int8): payload is 200 bytes.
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
  /* approx dequant for default int8 output scale ~0.00390625, zp -128 */
  int score_x1000 = (int)((((int)best_v) + 128) * 3.90625f);
  char line[64];
  int n = snprintf(line, sizeof(line), "R,%d,%d\r\n", best, score_x1000);
  HAL_UART_Transmit(&huart2, (uint8_t*)line, (uint16_t)n, 100);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET); /* ready */
  return 0;
}
/* USER CODE END 2 */

void MX_X_CUBE_AI_Init(void)
{
  /* USER CODE BEGIN 5 */
  int ok = ai_boostrap(data_activations0);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, ok == 0 ? GPIO_PIN_SET : GPIO_PIN_RESET);
  /* USER CODE END 5 */
}

void MX_X_CUBE_AI_Process(void)
{
  /* USER CODE BEGIN 6 */
  int res;
  if (network) {
    res = acquire_and_process_data(data_ins);
    if (res == 0) {
      res = ai_run();
      if (res == 0) {
        res = post_process(data_outs);
      } else {
        const char *msg = "E,infer\r\n";
        HAL_UART_Transmit(&huart2, (uint8_t*)msg, (uint16_t)strlen(msg), 100);
        HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);
      }
    }
  }
  /* USER CODE END 6 */
}

#ifdef __cplusplus
}
#endif

```


3. `main.c`는 `MX_USART2_UART_Init()` -> `MX_X_CUBE_AI_Init()` 후 `while(1) MX_X_CUBE_AI_Process();`
4. 빌드/플래시, LD2 ON 확인.

## 6. UART 실시간 테스트
```bat
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show
```
MCU 응답: `R,<class>,<score_x1000>\r\n`

```
(base) C:\Users\Administrator\PPG\pc>python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show


                  *                                             *
    *             *                                             *
  ******        ***              *  *       *      **           * ** **
  ******** *  * ***              *  **      * **   ***         ** *****  *****
 *******************            ** ******** ***** ****        ********** *******
********************           ***********************       *******************
**********************        ************************     *********************
********************** *    **************************   ***********************
************************ ****************************** ************************
********************************************************************************
source: ppg_test.npz[19] label=2 bytes=200
pred : 2 (score~0.996)  pc_roundtrip=16.2ms
label: 2  OK
```

## 7. 새로 학습/변환한 TFLite를 MCU에 반영할 때 (중요)
모델을 다시 학습하면 `ppg_int8.tflite`/가중치가 바뀌므로, **PC 스크립트만 바꾸는 것으로는 MCU 동작이 안 바뀜**. 아래 순서로 다시 반영해야 함.

1. PC에서 재학습/재변환
   ```bat
   python make_ppg_dataset.py --source synthetic --out_dir . --n_per_class 5000
   python train_ppg_tflite.py --data_dir . --out_dir .
   python make_validation_data.py --tflite ppg_int8.tflite --test_npz ppg_test.npz --out validation_ppg_int8.npz
   ```
2. CubeMX/X-CUBE-AI에서 새 `ppg_int8.tflite`를 다시 로드하고 Analyze/Generate Code 수행
   - `AI_NETWORK_IN/OUT_*_SIZE_BYTES` 등은 생성된 `network*.h` 기준으로 결정됨(이 예제는 200 in / 3 out).
3. `board/app_x-cube-ai.c`의 실시간 UART 추론 코드가 덮어써졌으면 다시 복사
4. 빌드/플래시 후 `pc_ppg_uart.py` 또는 배치 테스트로 확인

> MCU 펌웨어를 그대로 두고 테스트만 많이 하는 것은 "현재 플래시된 모델" 검증이고, 새 TFLite 성능 검증은 반드시 재생성/재플래시 후 해야 한다.

## 8. 추가 테스트(많은 데이터 시험)

### 8.1 한 개씩 수동 테스트
```bat
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --index 0 --show
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --index 1 --show
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show
```
- `--index`로 특정 샘플 재현
- `--random`으로 무작위 샘플 확인

### 8.2 여러 개 자동 테스트(배치, 권장)
`pc/pc_ppg_uart_batch.py` 사용:
```bat
cd C:\Users\Administrator\PPG\pc
python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --n 100
python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --n 100 --shuffle
python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --start 100 --n 200
```
- 샘플별 `label/pred/OK/NG`, 마지막에 `accuracy` 출력
- 보드가 LD2 ON(Ready) 상태이고, 같은 UART를 쓰는 다른 출력이 없어야 안정적

실행 예:
```text
[19] label=2 pred=2 OK 16.2ms
...
result: 98/100 correct, errors=0, accuracy=98.00%
```

### 8.3 테스트 데이터 양 늘리기
```bat
python make_ppg_dataset.py --source synthetic --out_dir . --n_per_class 5000
python train_ppg_tflite.py --data_dir . --out_dir .
```
- 데이터/모델이 바뀌면 7장 절차대로 TFLite 재생성/재플래시 후 배치 테스트.

## 9. 실제 MAX30102로 확장할 때
- MAX30102(Arduino/STM32)에서 IR/Red 샘플을 일정 샘플레이트(예: 100Hz)로 수집.
- DC 제거/정규화/윈도우(200샘플)로 PC 학습 데이터 형식과 동일하게 맞춤.
- 동일한 양자화(`q = round(x/scale + zp)`) 적용 후 UART 프레임 전송.
- 센서 노이즈/피부/모션 영향이 크므로 실제 데이터로 재학습 권장.
=======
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
- `pc/pc_ppg_uart.py` : PC에서 1개 윈도우를 MCU로 보내고 결과 확인
- `pc/pc_ppg_uart_batch.py` : 테스트셋 여러 개를 연속 전송해 정확도(accuracy) 확인
- `board/app_x-cube-ai.c` : F411_AI용 실시간 추론 코드(AA55 + int8 payload, LD2 Ready/Busy)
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

```bat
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

```bat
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

* 원본

```c
/**
  ******************************************************************************
  * @file    app_x-cube-ai.c
  * @author  X-CUBE-AI C code generator
  * @brief   AI program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */

#ifdef __cplusplus
 extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/

#if defined ( __ICCARM__ )
#elif defined ( __CC_ARM ) || ( __GNUC__ )
#endif

/* System headers */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <inttypes.h>
#include <string.h>

#include "app_x-cube-ai.h"
#include "bsp_ai.h"
#include "aiValidation.h"
#include "ai_datatypes_defines.h"

/* USER CODE BEGIN includes */
/* USER CODE END includes */

/* IO buffers ----------------------------------------------------------------*/

DEF_DATA_IN

DEF_DATA_OUT
/* Activations buffers -------------------------------------------------------*/

AI_ALIGNED(32)
static uint8_t pool0[AI_NETWORK_DATA_ACTIVATION_1_SIZE];

ai_handle data_activations0[] = {pool0};

/* Entry points --------------------------------------------------------------*/

void MX_X_CUBE_AI_Init(void)
{
    MX_UARTx_Init();
    aiValidationInit();
    /* USER CODE BEGIN 5 */
    /* USER CODE END 5 */
}

void MX_X_CUBE_AI_Process(void)
{
    aiValidationProcess();
    /* USER CODE BEGIN 6 */
    /* USER CODE END 6 */
}
/* Multiple network support --------------------------------------------------*/

#include <string.h>
#include "ai_datatypes_defines.h"

static const ai_network_entry_t networks[AI_MNETWORK_NUMBER] = {
    {
        .name = (const char *)AI_NETWORK_MODEL_NAME,
        .config = AI_NETWORK_DATA_CONFIG,
        .ai_get_report = ai_network_get_report,
        .ai_create = ai_network_create,
        .ai_destroy = ai_network_destroy,
        .ai_get_error = ai_network_get_error,
        .ai_init = ai_network_init,
        .ai_run = ai_network_run,
        .ai_forward = ai_network_forward,
        .ai_data_params_get = ai_network_data_params_get,
        .activations = data_activations0
    },
};

struct network_instance {
     const ai_network_entry_t *entry;
     ai_handle handle;
     ai_network_params params;
};

/* Number of instance is aligned on the number of network */
AI_STATIC struct network_instance gnetworks[AI_MNETWORK_NUMBER] = {0};

AI_DECLARE_STATIC
ai_bool ai_mnetwork_is_valid(const char* name,
        const ai_network_entry_t *entry)
{
    if (name && (strlen(entry->name) == strlen(name)) &&
            (strncmp(entry->name, name, strlen(entry->name)) == 0))
        return true;
    return false;
}

AI_DECLARE_STATIC
struct network_instance *ai_mnetwork_handle(struct network_instance *inst)
{
    for (int i=0; i<AI_MNETWORK_NUMBER; i++) {
        if ((inst) && (&gnetworks[i] == inst))
            return inst;
        else if ((!inst) && (gnetworks[i].entry == NULL))
            return &gnetworks[i];
    }
    return NULL;
}

AI_DECLARE_STATIC
void ai_mnetwork_release_handle(struct network_instance *inst)
{
    for (int i=0; i<AI_MNETWORK_NUMBER; i++) {
        if ((inst) && (&gnetworks[i] == inst)) {
            gnetworks[i].entry = NULL;
            return;
        }
    }
}

AI_API_ENTRY
const char* ai_mnetwork_find(const char *name, ai_int idx)
{
    const ai_network_entry_t *entry;

    for (int i=0; i<AI_MNETWORK_NUMBER; i++) {
        entry = &networks[i];
        if (ai_mnetwork_is_valid(name, entry))
            return entry->name;
        else {
            if (!idx--)
                return entry->name;
        }
    }
    return NULL;
}

AI_API_ENTRY
ai_error ai_mnetwork_create(const char *name, ai_handle* network,
        const ai_buffer* network_config)
{
    const ai_network_entry_t *entry;
    const ai_network_entry_t *found = NULL;
    ai_error err;
    struct network_instance *inst = ai_mnetwork_handle(NULL);

    if (!inst) {
        err.type = AI_ERROR_ALLOCATION_FAILED;
        err.code = AI_ERROR_CODE_NETWORK;
        return err;
    }

    for (int i=0; i<AI_MNETWORK_NUMBER; i++) {
        entry = &networks[i];
        if (ai_mnetwork_is_valid(name, entry)) {
            found = entry;
            break;
        }
    }

    if (!found) {
        err.type = AI_ERROR_INVALID_PARAM;
        err.code = AI_ERROR_CODE_NETWORK;
        return err;
    }

    if (network_config == NULL)
        err = found->ai_create(network, found->config);
    else
        err = found->ai_create(network, network_config);
    if ((err.code == AI_ERROR_CODE_NONE) && (err.type == AI_ERROR_NONE)) {
        inst->entry = found;
        inst->handle = *network;
        *network = (ai_handle*)inst;
    }

    return err;
}

AI_API_ENTRY
ai_handle ai_mnetwork_destroy(ai_handle network)
{
    struct network_instance *inn;
    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn) {
        ai_handle hdl = inn->entry->ai_destroy(inn->handle);
        if (hdl != inn->handle) {
            ai_mnetwork_release_handle(inn);
            network = AI_HANDLE_NULL;
        }
    }
    return network;
}

AI_API_ENTRY
ai_bool ai_mnetwork_get_report(ai_handle network, ai_network_report* report)
{
    struct network_instance *inn;
    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn)
        return inn->entry->ai_get_report(inn->handle, report);
    else
        return false;
}

AI_API_ENTRY
ai_error ai_mnetwork_get_error(ai_handle network)
{
    struct network_instance *inn;
    ai_error err;
    err.type = AI_ERROR_INVALID_PARAM;
    err.code = AI_ERROR_CODE_NETWORK;

    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn)
        return inn->entry->ai_get_error(inn->handle);
    else
        return err;
}

AI_API_ENTRY
ai_bool ai_mnetwork_init(ai_handle network)
{
    struct network_instance *inn;
    ai_network_params par;

    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn) {
        inn->entry->ai_data_params_get(&par);
        for (int idx=0; idx < par.map_activations.size; idx++)
          AI_BUFFER_ARRAY_ITEM_SET_ADDRESS(&par.map_activations, idx, inn->entry->activations[idx]);
        return inn->entry->ai_init(inn->handle, &par);
    }
    else
        return false;
}

AI_API_ENTRY
ai_i32 ai_mnetwork_run(ai_handle network, const ai_buffer* input,
        ai_buffer* output)
{
    struct network_instance* inn;
    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn)
        return inn->entry->ai_run(inn->handle, input, output);
    else
        return 0;
}

AI_API_ENTRY
ai_i32 ai_mnetwork_forward(ai_handle network, const ai_buffer* input)
{
    struct network_instance *inn;
    inn =  ai_mnetwork_handle((struct network_instance *)network);
    if (inn)
        return inn->entry->ai_forward(inn->handle, input);
    else
        return 0;
}

AI_API_ENTRY
 int ai_mnetwork_get_private_handle(ai_handle network,
         ai_handle *phandle,
         ai_network_params *pparams)
 {
     struct network_instance* inn;
     inn =  ai_mnetwork_handle((struct network_instance *)network);
     if (inn && phandle && pparams) {
         *phandle = inn->handle;
         *pparams = inn->params;
         return 0;
     }
     else
         return -1;
 }

#ifdef __cplusplus
}
#endif

```

* 수정본

```c
/**
  ******************************************************************************
  * @file    app_x-cube-ai.c
  * @brief   PPG realtime UART inference (PC window -> UART -> ai_run -> UART)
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

/* IO buffers ----------------------------------------------------------------*/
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

/* Activations buffers -------------------------------------------------------*/
AI_ALIGNED(32)
static uint8_t pool0[AI_NETWORK_DATA_ACTIVATION_1_SIZE];
ai_handle data_activations0[] = {pool0};

/* AI objects ----------------------------------------------------------------*/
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
  ai_error err;
  err = ai_network_create_and_init(&network, act_addr, NULL);
  if (err.type != AI_ERROR_NONE) {
    ai_log_err(err, "ai_network_create_and_init");
    return -1;
  }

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
  ai_i32 batch;
  batch = ai_network_run(network, ai_input, ai_output);
  if (batch != 1) {
    ai_log_err(ai_network_get_error(network), "ai_network_run");
    return -1;
  }
  return 0;
}

/* USER CODE BEGIN 2 */
/*
 * Protocol (binary):
 *  PC -> MCU: 0xAA 0x55 + AI_NETWORK_IN_1_SIZE_BYTES bytes int8 (PPG window)
 *  MCU -> PC: "R,<class>,<score_x1000>\r\n" / "E,...\r\n"
 *
 * For ppg_int8.tflite (200x1 int8): payload is 200 bytes.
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
  /* approx dequant for default int8 output scale ~0.00390625, zp -128 */
  int score_x1000 = (int)((((int)best_v) + 128) * 3.90625f);
  char line[64];
  int n = snprintf(line, sizeof(line), "R,%d,%d\r\n", best, score_x1000);
  HAL_UART_Transmit(&huart2, (uint8_t*)line, (uint16_t)n, 100);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET); /* ready */
  return 0;
}
/* USER CODE END 2 */

void MX_X_CUBE_AI_Init(void)
{
  /* USER CODE BEGIN 5 */
  int ok = ai_boostrap(data_activations0);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, ok == 0 ? GPIO_PIN_SET : GPIO_PIN_RESET);
  /* USER CODE END 5 */
}

void MX_X_CUBE_AI_Process(void)
{
  /* USER CODE BEGIN 6 */
  int res;
  if (network) {
    res = acquire_and_process_data(data_ins);
    if (res == 0) {
      res = ai_run();
      if (res == 0) {
        res = post_process(data_outs);
      } else {
        const char *msg = "E,infer\r\n";
        HAL_UART_Transmit(&huart2, (uint8_t*)msg, (uint16_t)strlen(msg), 100);
        HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);
      }
    }
  }
  /* USER CODE END 6 */
}

#ifdef __cplusplus
}
#endif

```


3. `main.c`는 `MX_USART2_UART_Init()` -> `MX_X_CUBE_AI_Init()` 후 `while(1) MX_X_CUBE_AI_Process();`
4. 빌드/플래시, LD2 ON 확인.

## 6. UART 실시간 테스트
```bat
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show
```
MCU 응답: `R,<class>,<score_x1000>\r\n`

```bat
(base) C:\Users\Administrator\PPG\pc>python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show


                  *                                             *
    *             *                                             *
  ******        ***              *  *       *      **           * ** **
  ******** *  * ***              *  **      * **   ***         ** *****  *****
 *******************            ** ******** ***** ****        ********** *******
********************           ***********************       *******************
**********************        ************************     *********************
********************** *    **************************   ***********************
************************ ****************************** ************************
********************************************************************************
source: ppg_test.npz[19] label=2 bytes=200
pred : 2 (score~0.996)  pc_roundtrip=16.2ms
label: 2  OK
```

## 7. 새로 학습/변환한 TFLite를 MCU에 반영할 때 (중요)
모델을 다시 학습하면 `ppg_int8.tflite`/가중치가 바뀌므로, **PC 스크립트만 바꾸는 것으로는 MCU 동작이 안 바뀜**. 아래 순서로 다시 반영해야 함.

1. PC에서 재학습/재변환
   ```bat
   python make_ppg_dataset.py --source synthetic --out_dir . --n_per_class 5000
   python train_ppg_tflite.py --data_dir . --out_dir .
   python make_validation_data.py --tflite ppg_int8.tflite --test_npz ppg_test.npz --out validation_ppg_int8.npz
   ```
2. CubeMX/X-CUBE-AI에서 새 `ppg_int8.tflite`를 다시 로드하고 Analyze/Generate Code 수행
   - `AI_NETWORK_IN/OUT_*_SIZE_BYTES` 등은 생성된 `network*.h` 기준으로 결정됨(이 예제는 200 in / 3 out).
3. `board/app_x-cube-ai.c`의 실시간 UART 추론 코드가 덮어써졌으면 다시 복사
4. 빌드/플래시 후 `pc_ppg_uart.py` 또는 배치 테스트로 확인

> MCU 펌웨어를 그대로 두고 테스트만 많이 하는 것은 "현재 플래시된 모델" 검증이고, 새 TFLite 성능 검증은 반드시 재생성/재플래시 후 해야 한다.

## 8. 추가 테스트(많은 데이터 시험)

### 8.1 한 개씩 수동 테스트
```bat
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --index 0 --show
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --index 1 --show
python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show
```
- `--index`로 특정 샘플 재현
- `--random`으로 무작위 샘플 확인

```bat
(base) C:\Users\Administrator\PPG\pc>python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --index 0 --show

  **                   ***                   ***                    *
  ****                 ****                  ****                 ****
 *****                ******* *             ******                ****
************          ***********          ***********           *******  *
************          ************         ************          ***********
**************       **************        *************        **************
**************       **************       ***************       ***************
***************     ****************      ***************       ***************
****************    *****************    *****************     ****************
****************   *******************   *******************  ******************
********************************************************************************
source: ppg_test.npz[0] label=1 bytes=200
pred : 1 (score~0.996)  pc_roundtrip=17.5ms
label: 1  OK

(base) C:\Users\Administrator\PPG\pc>python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --index 1 --show

**                                      **                 ***                 *
***                 **                 ****                ****                *
****               ****                ****               ******              **
****               *****               *****              ******              **
*****              *****              *********          ***********         ***
*******           *********          ************        ***********         ***
**********        ************       *************      **************       ***
***********      **************      **************     ***************     ****
************    ***************     ***************** ******************   *****
************   *****************   *********************************************
********************************************************************************
source: ppg_test.npz[1] label=1 bytes=200
pred : 1 (score~0.996)  pc_roundtrip=17.8ms
label: 1  OK

(base) C:\Users\Administrator\PPG\pc>python pc_ppg_uart.py --port COM10 --test_npz ppg_test.npz --random --show
                          *
                        ******                                *****
                       *********                            *********
                     ***********                           **********
                   **************                        *************
                 *****************                     ****************
           *** ********************              * *********************
         ***************************          ***************************
        ****************************         *****************************
      *******************************      ********************************
*    ***********************************  **********************************
********************************************************************************
source: ppg_test.npz[2328] label=0 bytes=200
pred : 0 (score~0.996)  pc_roundtrip=17.0ms
label: 0  OK
```

### 8.2 여러 개 자동 테스트(배치, 권장)
`pc/pc_ppg_uart_batch.py` 사용:
```bat
cd C:\Users\Administrator\PPG\pc
python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --n 100
python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --n 100 --shuffle
python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --start 100 --n 200
```
- 샘플별 `label/pred/OK/NG`, 마지막에 `accuracy` 출력
- 보드가 LD2 ON(Ready) 상태이고, 같은 UART를 쓰는 다른 출력이 없어야 안정적

실행 예:
```text
[19] label=2 pred=2 OK 16.2ms
...
result: 98/100 correct, errors=0, accuracy=98.00%
```

```bat
(base) C:\Users\Administrator\PPG\pc>python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --n 100
[0] label=1 pred=1 OK 17.1ms
[1] label=1 pred=1 OK 16.9ms
[2] label=0 pred=0 OK 17.6ms
[3] label=0 pred=0 OK 17.2ms
[4] label=0 pred=0 OK 16.8ms
[5] label=2 pred=2 OK 17.0ms
[6] label=1 pred=1 OK 16.5ms
[7] label=1 pred=1 OK 17.3ms
[8] label=2 pred=2 OK 16.6ms
[9] label=2 pred=2 OK 15.8ms
[10] label=0 pred=0 OK 16.3ms
[11] label=1 pred=1 OK 16.4ms
[12] label=2 pred=2 OK 17.2ms
[13] label=0 pred=0 OK 17.3ms
[14] label=2 pred=2 OK 17.1ms
[15] label=0 pred=0 OK 17.5ms
[16] label=0 pred=0 OK 17.5ms
[17] label=2 pred=2 OK 16.9ms
[18] label=2 pred=2 OK 16.3ms
[19] label=1 pred=1 OK 17.4ms
[20] label=1 pred=1 OK 16.4ms
[21] label=1 pred=1 OK 16.7ms
[22] label=2 pred=2 OK 17.0ms
[23] label=2 pred=2 OK 15.8ms
[24] label=2 pred=2 OK 16.6ms
[25] label=2 pred=2 OK 16.9ms
[26] label=2 pred=2 OK 17.0ms
[27] label=0 pred=0 OK 18.0ms
[28] label=1 pred=1 OK 16.5ms
[29] label=2 pred=2 OK 16.7ms
[30] label=0 pred=0 OK 16.8ms
[31] label=1 pred=1 OK 17.0ms
[32] label=1 pred=1 OK 17.9ms
[33] label=0 pred=0 OK 16.6ms
[34] label=1 pred=1 OK 17.5ms
[35] label=2 pred=2 OK 17.5ms
[36] label=2 pred=2 OK 17.5ms
[37] label=0 pred=0 OK 16.6ms
[38] label=2 pred=2 OK 16.1ms
[39] label=0 pred=0 OK 16.7ms
[40] label=2 pred=2 OK 17.4ms
[41] label=2 pred=2 OK 17.9ms
[42] label=2 pred=2 OK 17.9ms
[43] label=0 pred=0 OK 17.9ms
[44] label=1 pred=1 OK 17.4ms
[45] label=0 pred=0 OK 16.7ms
[46] label=1 pred=1 OK 16.9ms
[47] label=0 pred=0 OK 16.8ms
[48] label=1 pred=1 OK 17.5ms
[49] label=0 pred=0 OK 15.8ms
[50] label=1 pred=1 OK 16.7ms
[51] label=0 pred=0 OK 16.9ms
[52] label=1 pred=1 OK 17.6ms
[53] label=1 pred=1 OK 16.5ms
[54] label=0 pred=0 OK 17.4ms
[55] label=1 pred=1 OK 16.3ms
[56] label=2 pred=2 OK 15.9ms
[57] label=0 pred=0 OK 17.2ms
[58] label=2 pred=2 OK 17.1ms
[59] label=0 pred=0 OK 17.3ms
[60] label=2 pred=2 OK 15.9ms
[61] label=1 pred=1 OK 15.7ms
[62] label=2 pred=2 OK 17.0ms
[63] label=1 pred=1 OK 16.3ms
[64] label=0 pred=0 OK 17.8ms
[65] label=1 pred=1 OK 16.7ms
[66] label=1 pred=1 OK 17.1ms
[67] label=0 pred=0 OK 17.8ms
[68] label=2 pred=2 OK 16.5ms
[69] label=2 pred=2 OK 16.9ms
[70] label=0 pred=0 OK 17.5ms
[71] label=0 pred=0 OK 15.4ms
[72] label=2 pred=2 OK 17.1ms
[73] label=0 pred=0 OK 17.3ms
[74] label=1 pred=1 OK 17.0ms
[75] label=0 pred=0 OK 17.4ms
[76] label=1 pred=1 OK 15.9ms
[77] label=2 pred=2 OK 17.1ms
[78] label=2 pred=2 OK 16.9ms
[79] label=2 pred=2 OK 17.8ms
[80] label=1 pred=1 OK 16.9ms
[81] label=1 pred=1 OK 16.9ms
[82] label=1 pred=1 OK 17.2ms
[83] label=1 pred=1 OK 17.1ms
[84] label=2 pred=2 OK 17.2ms
[85] label=0 pred=0 OK 16.9ms
[86] label=0 pred=0 OK 17.0ms
[87] label=0 pred=0 OK 17.9ms
[88] label=2 pred=2 OK 16.7ms
[89] label=0 pred=0 OK 17.0ms
[90] label=2 pred=2 OK 15.6ms
[91] label=2 pred=2 OK 17.3ms
[92] label=1 pred=1 OK 16.9ms
[93] label=0 pred=0 OK 17.2ms
[94] label=0 pred=0 OK 16.1ms
[95] label=2 pred=2 OK 17.5ms
[96] label=0 pred=0 OK 17.1ms
[97] label=0 pred=0 OK 15.0ms
[98] label=2 pred=2 OK 16.4ms
[99] label=1 pred=1 OK 17.0ms
result: 100/100 correct, errors=0, accuracy=100.00%

(base) C:\Users\Administrator\PPG\pc>python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --n 100 --shuffle
[95] label=2 pred=2 OK 16.2ms
[21] label=1 pred=1 OK 17.5ms
[38] label=2 pred=2 OK 16.6ms
[51] label=0 pred=0 OK 16.8ms
[28] label=1 pred=1 OK 16.7ms
[36] label=2 pred=2 OK 17.2ms
[96] label=0 pred=0 OK 16.6ms
[2] label=0 pred=0 OK 16.6ms
[82] label=1 pred=1 OK 16.7ms
[91] label=2 pred=2 OK 16.8ms
[76] label=1 pred=1 OK 16.3ms
[37] label=0 pred=0 OK 16.9ms
[59] label=0 pred=0 OK 16.7ms
[79] label=2 pred=2 OK 16.1ms
[89] label=0 pred=0 OK 17.5ms
[85] label=0 pred=0 OK 17.2ms
[29] label=2 pred=2 OK 17.1ms
[23] label=2 pred=2 OK 17.2ms
[16] label=0 pred=0 OK 16.8ms
[78] label=2 pred=2 OK 17.4ms
[24] label=2 pred=2 OK 16.6ms
[0] label=1 pred=1 OK 16.6ms
[80] label=1 pred=1 OK 17.0ms
[81] label=1 pred=1 OK 16.4ms
[74] label=1 pred=1 OK 17.9ms
[50] label=1 pred=1 OK 16.9ms
[20] label=1 pred=1 OK 17.1ms
[32] label=1 pred=1 OK 17.7ms
[34] label=1 pred=1 OK 17.0ms
[69] label=2 pred=2 OK 18.1ms
[94] label=0 pred=0 OK 17.1ms
[33] label=0 pred=0 OK 17.5ms
[9] label=2 pred=2 OK 17.3ms
[14] label=2 pred=2 OK 16.8ms
[44] label=1 pred=1 OK 17.3ms
[57] label=0 pred=0 OK 17.0ms
[72] label=2 pred=2 OK 17.3ms
[15] label=0 pred=0 OK 16.8ms
[55] label=1 pred=1 OK 17.9ms
[3] label=0 pred=0 OK 16.9ms
[66] label=1 pred=1 OK 17.0ms
[18] label=2 pred=2 OK 17.1ms
[42] label=2 pred=2 OK 17.2ms
[27] label=0 pred=0 OK 16.7ms
[98] label=2 pred=2 OK 17.5ms
[48] label=1 pred=1 OK 16.6ms
[86] label=0 pred=0 OK 17.3ms
[53] label=1 pred=1 OK 17.6ms
[58] label=2 pred=2 OK 16.9ms
[67] label=0 pred=0 OK 16.7ms
[25] label=2 pred=2 OK 17.9ms
[12] label=2 pred=2 OK 16.9ms
[64] label=0 pred=0 OK 17.2ms
[47] label=0 pred=0 OK 16.4ms
[93] label=0 pred=0 OK 18.1ms
[6] label=1 pred=1 OK 17.0ms
[8] label=2 pred=2 OK 17.9ms
[92] label=1 pred=1 OK 16.7ms
[45] label=0 pred=0 OK 16.8ms
[60] label=2 pred=2 OK 17.4ms
[17] label=2 pred=2 OK 16.8ms
[87] label=0 pred=0 OK 15.6ms
[97] label=0 pred=0 OK 16.0ms
[46] label=1 pred=1 OK 15.9ms
[65] label=1 pred=1 OK 16.5ms
[99] label=1 pred=1 OK 16.7ms
[31] label=1 pred=1 OK 17.0ms
[4] label=0 pred=0 OK 17.1ms
[11] label=1 pred=1 OK 17.0ms
[71] label=0 pred=0 OK 17.2ms
[19] label=1 pred=1 OK 17.5ms
[56] label=2 pred=2 OK 16.8ms
[88] label=2 pred=2 OK 17.1ms
[49] label=0 pred=0 OK 15.9ms
[54] label=0 pred=0 OK 17.7ms
[35] label=2 pred=2 OK 18.6ms
[77] label=2 pred=2 OK 16.9ms
[52] label=1 pred=1 OK 16.9ms
[30] label=0 pred=0 OK 17.1ms
[39] label=0 pred=0 OK 17.1ms
[75] label=0 pred=0 OK 16.6ms
[63] label=1 pred=1 OK 17.2ms
[7] label=1 pred=1 OK 17.2ms
[13] label=0 pred=0 OK 17.0ms
[61] label=1 pred=1 OK 18.2ms
[73] label=0 pred=0 OK 17.4ms
[10] label=0 pred=0 OK 17.9ms
[70] label=0 pred=0 OK 18.5ms
[5] label=2 pred=2 OK 16.3ms
[84] label=2 pred=2 OK 17.5ms
[90] label=2 pred=2 OK 16.4ms
[62] label=2 pred=2 OK 17.6ms
[43] label=0 pred=0 OK 16.8ms
[83] label=1 pred=1 OK 15.6ms
[68] label=2 pred=2 OK 16.7ms
[26] label=2 pred=2 OK 17.1ms
[41] label=2 pred=2 OK 17.3ms
[22] label=2 pred=2 OK 17.2ms
[1] label=1 pred=1 OK 17.0ms
[40] label=2 pred=2 OK 16.5ms
result: 100/100 correct, errors=0, accuracy=100.00%

(base) C:\Users\Administrator\PPG\pc>python pc_ppg_uart_batch.py --port COM10 --test_npz ppg_test.npz --start 100 --n 200
[100] label=1 pred=1 OK 17.1ms
[101] label=0 pred=0 OK 15.6ms
[102] label=1 pred=1 OK 17.0ms
[103] label=0 pred=0 OK 16.9ms
[104] label=2 pred=2 OK 16.9ms
[105] label=2 pred=2 OK 16.7ms
[106] label=0 pred=0 OK 17.5ms
[107] label=0 pred=0 OK 16.5ms
[108] label=0 pred=0 OK 16.4ms
[109] label=1 pred=1 OK 17.5ms
[110] label=0 pred=0 OK 17.1ms
[111] label=0 pred=0 OK 17.2ms
[112] label=1 pred=1 OK 17.1ms
[113] label=1 pred=1 OK 15.5ms
[114] label=1 pred=1 OK 17.2ms
[115] label=2 pred=2 OK 17.7ms
[116] label=2 pred=2 OK 17.4ms
[117] label=0 pred=0 OK 16.9ms
[118] label=0 pred=0 OK 16.8ms
[119] label=2 pred=2 OK 17.1ms
[120] label=1 pred=1 OK 15.6ms
[121] label=2 pred=2 OK 16.7ms
[122] label=0 pred=0 OK 17.8ms
[123] label=2 pred=2 OK 17.0ms
[124] label=2 pred=2 OK 17.9ms
[125] label=1 pred=1 OK 17.5ms
[126] label=0 pred=0 OK 17.2ms
[127] label=1 pred=1 OK 16.9ms
[128] label=2 pred=2 OK 15.8ms
[129] label=1 pred=1 OK 17.0ms
[130] label=2 pred=2 OK 16.9ms
[131] label=0 pred=0 OK 16.1ms
[132] label=1 pred=1 OK 16.9ms
[133] label=0 pred=0 OK 17.0ms
[134] label=1 pred=1 OK 17.0ms
[135] label=0 pred=0 OK 18.2ms
[136] label=1 pred=1 OK 17.2ms
[137] label=1 pred=1 OK 16.2ms
[138] label=2 pred=2 OK 16.4ms
[139] label=1 pred=1 OK 17.9ms
[140] label=1 pred=1 OK 17.2ms
[141] label=2 pred=2 OK 15.7ms
[142] label=2 pred=2 OK 17.0ms
[143] label=2 pred=2 OK 15.7ms
[144] label=1 pred=1 OK 15.7ms
[145] label=1 pred=1 OK 17.1ms
[146] label=2 pred=2 OK 17.2ms
[147] label=1 pred=1 OK 17.1ms
[148] label=0 pred=0 OK 16.7ms
[149] label=1 pred=1 OK 17.1ms
[150] label=2 pred=2 OK 16.3ms
[151] label=2 pred=2 OK 16.5ms
[152] label=2 pred=2 OK 16.3ms
[153] label=2 pred=2 OK 16.3ms
[154] label=2 pred=2 OK 17.2ms
[155] label=2 pred=2 OK 17.2ms
[156] label=1 pred=1 OK 18.3ms
[157] label=2 pred=2 OK 16.6ms
[158] label=1 pred=1 OK 15.6ms
[159] label=0 pred=0 OK 17.1ms
[160] label=0 pred=0 OK 16.9ms
[161] label=2 pred=2 OK 18.0ms
[162] label=1 pred=1 OK 17.3ms
[163] label=2 pred=2 OK 17.4ms
[164] label=1 pred=1 OK 16.6ms
[165] label=1 pred=1 OK 16.5ms
[166] label=0 pred=0 OK 17.8ms
[167] label=2 pred=2 OK 17.0ms
[168] label=2 pred=2 OK 16.7ms
[169] label=1 pred=1 OK 17.0ms
[170] label=2 pred=2 OK 17.1ms
[171] label=2 pred=2 OK 18.3ms
[172] label=2 pred=2 OK 16.8ms
[173] label=2 pred=2 OK 17.5ms
[174] label=0 pred=0 OK 17.2ms
[175] label=2 pred=2 OK 17.2ms
[176] label=1 pred=1 OK 16.9ms
[177] label=2 pred=2 OK 16.8ms
[178] label=1 pred=1 OK 17.0ms
[179] label=1 pred=1 OK 16.8ms
[180] label=0 pred=0 OK 16.9ms
[181] label=1 pred=1 OK 17.2ms
[182] label=2 pred=2 OK 16.9ms
[183] label=1 pred=1 OK 17.7ms
[184] label=0 pred=0 OK 17.3ms
[185] label=1 pred=1 OK 17.2ms
[186] label=2 pred=2 OK 17.4ms
[187] label=1 pred=1 OK 16.9ms
[188] label=2 pred=2 OK 17.1ms
[189] label=2 pred=2 OK 16.7ms
[190] label=2 pred=2 OK 16.4ms
[191] label=1 pred=1 OK 16.9ms
[192] label=2 pred=2 OK 16.7ms
[193] label=1 pred=1 OK 16.9ms
[194] label=0 pred=0 OK 16.8ms
[195] label=1 pred=1 OK 16.1ms
[196] label=2 pred=2 OK 16.3ms
[197] label=2 pred=2 OK 17.0ms
[198] label=2 pred=2 OK 16.1ms
[199] label=0 pred=0 OK 17.0ms
[200] label=2 pred=2 OK 15.8ms
[201] label=0 pred=0 OK 16.1ms
[202] label=2 pred=2 OK 17.0ms
[203] label=2 pred=2 OK 17.5ms
[204] label=0 pred=0 OK 17.2ms
[205] label=2 pred=2 OK 16.7ms
[206] label=2 pred=2 OK 16.9ms
[207] label=0 pred=0 OK 15.9ms
[208] label=0 pred=0 OK 17.7ms
[209] label=0 pred=0 OK 16.9ms
[210] label=2 pred=2 OK 16.3ms
[211] label=1 pred=1 OK 17.3ms
[212] label=2 pred=2 OK 17.3ms
[213] label=0 pred=0 OK 18.1ms
[214] label=2 pred=2 OK 17.2ms
[215] label=1 pred=1 OK 17.2ms
[216] label=0 pred=0 OK 17.1ms
[217] label=0 pred=0 OK 17.1ms
[218] label=1 pred=1 OK 17.1ms
[219] label=2 pred=2 OK 17.0ms
[220] label=1 pred=1 OK 17.3ms
[221] label=0 pred=0 OK 16.8ms
[222] label=2 pred=2 OK 16.6ms
[223] label=2 pred=2 OK 18.0ms
[224] label=0 pred=0 OK 17.2ms
[225] label=1 pred=1 OK 17.0ms
[226] label=0 pred=0 OK 17.1ms
[227] label=1 pred=1 OK 17.1ms
[228] label=0 pred=0 OK 17.2ms
[229] label=1 pred=1 OK 17.5ms
[230] label=1 pred=1 OK 16.2ms
[231] label=1 pred=1 OK 17.7ms
[232] label=2 pred=2 OK 16.6ms
[233] label=2 pred=2 OK 17.1ms
[234] label=0 pred=0 OK 16.3ms
[235] label=1 pred=1 OK 16.6ms
[236] label=0 pred=0 OK 16.9ms
[237] label=0 pred=0 OK 17.0ms
[238] label=0 pred=0 OK 17.8ms
[239] label=0 pred=0 OK 17.7ms
[240] label=1 pred=1 OK 16.0ms
[241] label=1 pred=1 OK 16.9ms
[242] label=2 pred=2 OK 16.0ms
[243] label=2 pred=2 OK 17.1ms
[244] label=2 pred=2 OK 16.1ms
[245] label=0 pred=0 OK 18.0ms
[246] label=1 pred=1 OK 16.9ms
[247] label=2 pred=2 OK 16.5ms
[248] label=2 pred=2 OK 17.0ms
[249] label=0 pred=0 OK 16.8ms
[250] label=0 pred=0 OK 16.4ms
[251] label=0 pred=0 OK 16.6ms
[252] label=2 pred=2 OK 16.1ms
[253] label=1 pred=1 OK 16.4ms
[254] label=0 pred=0 OK 17.7ms
[255] label=2 pred=2 OK 17.3ms
[256] label=2 pred=2 OK 15.9ms
[257] label=1 pred=1 OK 16.2ms
[258] label=0 pred=0 OK 17.1ms
[259] label=2 pred=2 OK 17.0ms
[260] label=1 pred=1 OK 17.2ms
[261] label=1 pred=1 OK 16.8ms
[262] label=1 pred=1 OK 17.0ms
[263] label=1 pred=1 OK 17.1ms
[264] label=2 pred=2 OK 17.7ms
[265] label=0 pred=0 OK 17.2ms
[266] label=1 pred=1 OK 17.5ms
[267] label=0 pred=0 OK 15.8ms
[268] label=0 pred=0 OK 17.1ms
[269] label=0 pred=0 OK 15.4ms
[270] label=2 pred=2 OK 16.6ms
[271] label=0 pred=0 OK 15.3ms
[272] label=0 pred=0 OK 16.8ms
[273] label=1 pred=1 OK 16.3ms
[274] label=1 pred=1 OK 17.1ms
[275] label=0 pred=0 OK 16.9ms
[276] label=1 pred=1 OK 17.1ms
[277] label=0 pred=0 OK 17.0ms
[278] label=0 pred=0 OK 17.2ms
[279] label=2 pred=2 OK 16.8ms
[280] label=2 pred=2 OK 17.0ms
[281] label=2 pred=2 OK 17.4ms
[282] label=2 pred=2 OK 16.4ms
[283] label=0 pred=0 OK 16.1ms
[284] label=0 pred=0 OK 16.3ms
[285] label=1 pred=1 OK 16.9ms
[286] label=2 pred=2 OK 16.9ms
[287] label=1 pred=1 OK 16.7ms
[288] label=2 pred=2 OK 17.6ms
[289] label=0 pred=0 OK 16.0ms
[290] label=2 pred=2 OK 16.8ms
[291] label=1 pred=1 OK 16.5ms
[292] label=1 pred=1 OK 15.9ms
[293] label=0 pred=0 OK 17.0ms
[294] label=1 pred=1 OK 17.0ms
[295] label=2 pred=2 OK 17.4ms
[296] label=1 pred=1 OK 16.3ms
[297] label=0 pred=0 OK 15.8ms
[298] label=2 pred=2 OK 16.7ms
[299] label=0 pred=0 OK 17.1ms
result: 200/200 correct, errors=0, accuracy=100.00%
```


### 8.3 테스트 데이터 양 늘리기
```bat
python make_ppg_dataset.py --source synthetic --out_dir . --n_per_class 5000
python train_ppg_tflite.py --data_dir . --out_dir .
```
- 데이터/모델이 바뀌면 7장 절차대로 TFLite 재생성/재플래시 후 배치 테스트.

```bat
(base) C:\Users\Administrator\PPG\pc>python make_ppg_dataset.py --source synthetic --out_dir . --n_per_class 5000
saved: ppg_train.npz ppg_test.npz
train: (12000, 200, 1) (12000,) test: (3000, 200, 1) (3000,)
classes: ['normal', 'tachy', 'noisy']
  0 normal: train=4027 test=973
  1 tachy: train=4030 test=970
  2 noisy: train=3943 test=1057

(base) C:\Users\Administrator\PPG\pc>python train_ppg_tflite.py --data_dir . --out_dir .
2026-12-09 22:26:03.614930: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 22:26:04.947228: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
2026-12-09 22:26:10.073628: I tensorflow/core/platform/cpu_feature_guard.cc:210] This TensorFlow binary is optimized to use available CPU instructions in performance-critical operations.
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
188/188 ━━━━━━━━━━━━━━━━━━━━ 3s 9ms/step - accuracy: 0.5226 - loss: 0.9031 - val_accuracy: 0.9947 - val_loss: 0.0742
Epoch 2/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 7ms/step - accuracy: 0.9918 - loss: 0.0621 - val_accuracy: 1.0000 - val_loss: 0.0203
Epoch 3/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 8ms/step - accuracy: 0.9988 - loss: 0.0189 - val_accuracy: 1.0000 - val_loss: 0.0090
Epoch 4/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 7ms/step - accuracy: 0.9996 - loss: 0.0099 - val_accuracy: 1.0000 - val_loss: 0.0049
Epoch 5/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 8ms/step - accuracy: 0.9998 - loss: 0.0059 - val_accuracy: 0.9997 - val_loss: 0.0061
Epoch 6/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 8ms/step - accuracy: 0.9998 - loss: 0.0046 - val_accuracy: 0.9997 - val_loss: 0.0047
Epoch 7/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 7ms/step - accuracy: 0.9998 - loss: 0.0039 - val_accuracy: 0.9447 - val_loss: 0.1367
Epoch 8/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 2s 8ms/step - accuracy: 0.9439 - loss: 0.2282 - val_accuracy: 1.0000 - val_loss: 0.0039
Epoch 9/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 8ms/step - accuracy: 1.0000 - loss: 0.0037 - val_accuracy: 1.0000 - val_loss: 0.0026
Epoch 10/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 2s 8ms/step - accuracy: 1.0000 - loss: 0.0024 - val_accuracy: 1.0000 - val_loss: 0.0017
Epoch 11/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 8ms/step - accuracy: 1.0000 - loss: 0.0018 - val_accuracy: 1.0000 - val_loss: 0.0014
Epoch 12/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 1s 8ms/step - accuracy: 1.0000 - loss: 0.0015 - val_accuracy: 1.0000 - val_loss: 0.0013
Epoch 13/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 2s 8ms/step - accuracy: 1.0000 - loss: 0.0012 - val_accuracy: 1.0000 - val_loss: 8.7753e-04
Epoch 14/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 2s 9ms/step - accuracy: 1.0000 - loss: 9.2436e-04 - val_accuracy: 1.0000 - val_loss: 7.9520e-04
Epoch 15/15
188/188 ━━━━━━━━━━━━━━━━━━━━ 2s 9ms/step - accuracy: 1.0000 - loss: 9.0398e-04 - val_accuracy: 1.0000 - val_loss: 0.0018
test_accuracy=1.0000 loss=0.0018
Saved artifact at 'C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpjj1e1sx3'. The following endpoints are available:

* Endpoint 'serve'
  args_0 (POSITIONAL_ONLY): TensorSpec(shape=(None, 200, 1), dtype=tf.float32, name='keras_tensor')
Output Type:
  TensorSpec(shape=(None, 3), dtype=tf.float32, name=None)
Captures:
  2903508133328: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903508132176: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536905936: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536905744: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536907856: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536906128: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536907472: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536906512: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536908048: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536908624: TensorSpec(shape=(), dtype=tf.resource, name=None)
WARNING: All log messages before absl::InitializeLog() is called are written to STDERR
W0000 00:00:1796822795.575251    3964 tf_tfl_flatbuffer_helpers.cc:365] Ignored output_format.
W0000 00:00:1796822795.575632    3964 tf_tfl_flatbuffer_helpers.cc:368] Ignored drop_control_dependency.
2026-12-09 22:26:35.577371: I tensorflow/cc/saved_model/reader.cc:83] Reading SavedModel from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpjj1e1sx3
2026-12-09 22:26:35.580892: I tensorflow/cc/saved_model/reader.cc:52] Reading meta graph with tags { serve }
2026-12-09 22:26:35.581079: I tensorflow/cc/saved_model/reader.cc:147] Reading SavedModel debug info (if present) from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpjj1e1sx3
I0000 00:00:1796822795.595394    3964 mlir_graph_optimization_pass.cc:425] MLIR V1 optimization pass is not enabled
2026-12-09 22:26:35.597466: I tensorflow/cc/saved_model/loader.cc:236] Restoring SavedModel bundle.
2026-12-09 22:26:35.680278: I tensorflow/cc/saved_model/loader.cc:220] Running initialization op on SavedModel bundle at path: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmpjj1e1sx3
2026-12-09 22:26:35.709334: I tensorflow/cc/saved_model/loader.cc:471] SavedModel load for tags { serve }; Status: success: OK. Took 131971 microseconds.
2026-12-09 22:26:35.741692: I tensorflow/compiler/mlir/tensorflow/utils/dump_mlir_util.cc:269] disabling MLIR crash reproducer, set env var `MLIR_CRASH_REPRODUCER_DIRECTORY` to enable.
Saved artifact at 'C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp3q_130li'. The following endpoints are available:

* Endpoint 'serve'
  args_0 (POSITIONAL_ONLY): TensorSpec(shape=(None, 200, 1), dtype=tf.float32, name='keras_tensor')
Output Type:
  TensorSpec(shape=(None, 3), dtype=tf.float32, name=None)
Captures:
  2903508133328: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903508132176: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536905936: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536905744: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536907856: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536906128: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536907472: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536906512: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536908048: TensorSpec(shape=(), dtype=tf.resource, name=None)
  2903536908624: TensorSpec(shape=(), dtype=tf.resource, name=None)
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\convert.py:854: UserWarning: Statistics for quantized inputs were expected, but not specified; continuing anyway.
  warnings.warn(
W0000 00:00:1796822796.575448    3964 tf_tfl_flatbuffer_helpers.cc:365] Ignored output_format.
W0000 00:00:1796822796.575646    3964 tf_tfl_flatbuffer_helpers.cc:368] Ignored drop_control_dependency.
2026-12-09 22:26:36.577204: I tensorflow/cc/saved_model/reader.cc:83] Reading SavedModel from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp3q_130li
2026-12-09 22:26:36.580035: I tensorflow/cc/saved_model/reader.cc:52] Reading meta graph with tags { serve }
2026-12-09 22:26:36.580186: I tensorflow/cc/saved_model/reader.cc:147] Reading SavedModel debug info (if present) from: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp3q_130li
2026-12-09 22:26:36.594080: I tensorflow/cc/saved_model/loader.cc:236] Restoring SavedModel bundle.
2026-12-09 22:26:36.665529: I tensorflow/cc/saved_model/loader.cc:220] Running initialization op on SavedModel bundle at path: C:\Users\Public\Documents\ESTsoft\CreatorTemp\tmp3q_130li
2026-12-09 22:26:36.685434: I tensorflow/cc/saved_model/loader.cc:471] SavedModel load for tags { serve }; Status: success: OK. Took 108231 microseconds.
fully_quantize: 0, inference_type: 6, input_inference_type: INT8, output_inference_type: INT8
C:\ProgramData\anaconda3\Lib\site-packages\tensorflow\lite\python\interpreter.py:457: UserWarning:     Warning: tf.lite.Interpreter is deprecated and is scheduled for deletion in
    TF 2.20. Please use the LiteRT interpreter from the ai_edge_litert package.
    See the [migration guide](https://ai.google.dev/edge/litert/migration)
    for details.

  warnings.warn(_INTERPRETER_DELETION_WARNING)
INFO: Created TensorFlow Lite XNNPACK delegate for CPU.
int8 input [  1 200   1] <class 'numpy.int8'> (0.003921568859368563, -128)
int8 output [1 3] <class 'numpy.int8'> (0.00390625, -128)
sample pred 1 label 1
saved: ppg_float32.tflite ppg_int8.tflite

(base) C:\Users\Administrator\PPG\pc>
```


## 9. 실제 MAX30102로 확장할 때
- MAX30102(Arduino/STM32)에서 IR/Red 샘플을 일정 샘플레이트(예: 100Hz)로 수집.
- DC 제거/정규화/윈도우(200샘플)로 PC 학습 데이터 형식과 동일하게 맞춤.
- 동일한 양자화(`q = round(x/scale + zp)`) 적용 후 UART 프레임 전송.
- 센서 노이즈/피부/모션 영향이 크므로 실제 데이터로 재학습 권장.
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
