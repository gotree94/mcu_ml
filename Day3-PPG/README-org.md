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
- `pc/pc_ppg_uart.py` : PC에서 1윈도우를 MCU로 보내고 결과 확인
- `board/app_x-cube-ai.c` : F411_AI용 실시간 추론 코드(AA55 + int8 payload)

## 3. PC 실행 (합성 데이터, 즉시 가능)
```bat
pip install numpy tensorflow pyserial pillow matplotlib
cd D:\github\mcu_ml\Day3-PPG\pc

python make_ppg_dataset.py --source synthetic --out_dir .
python train_ppg_tflite.py --data_dir . --out_dir .
python make_validation_data.py --tflite ppg_int8.tflite --test_npz ppg_test.npz --out validation_ppg_int8.npz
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
- `pc/pc_ppg_uart.py` : PC에서 1윈도우를 MCU로 보내고 결과 확인
- `board/app_x-cube-ai.c` : F411_AI용 실시간 추론 코드(AA55 + int8 payload)

## 3. PC 실행 (합성 데이터, 즉시 가능)
```bat
pip install numpy tensorflow pyserial pillow matplotlib
cd D:\github\mcu_ml\Day3-PPG\pc

python make_ppg_dataset.py --source synthetic --out_dir .
python train_ppg_tflite.py --data_dir . --out_dir .
python make_validation_data.py --tflite ppg_int8.tflite --test_npz ppg_test.npz --out validation_ppg_int8.npz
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
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
