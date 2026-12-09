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
