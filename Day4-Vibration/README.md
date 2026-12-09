# Day4: 진동 데이터 기반 예지보전(PdM) TinyML (NUCLEO-F411RE + X-CUBE-AI)

## 0. 산업계 예지보전(PdM) 관점
- 센서: 가속도계(예: ADXL345/MPU6050/IEPE)로 설비 진동 측정
- 목적: 고장 후 수리(사후보전) -> 이상 조기 탐지/분류(예지보전)
- 본 예제: 진동 1축 윈도우(256 samples)를 MCU에서 분류
  - 합성 데이터 기본: `0: normal`, `1: unbalance`, `2: bearing`
  - CWRU `.mat` 기본: `0: normal`, `1: inner`(내륜), `2: outer`(외륜) (`--classes`로 변경 가능)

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
cd D:\github\mcu_ml\Day4-Vibration\pc

python make_vibration_dataset.py --source synthetic --out_dir .
python train_vibration_tflite.py --data_dir . --out_dir .
python make_validation_data.py --tflite vib_int8.tflite --test_npz vib_test.npz --out validation_vib_int8.npz
```

## 4. 실제/공개 데이터 사용 (CWRU .mat)

`D:\github\mcu_ml\Day4-Vibration\pc\archive` 처럼 받은 CWRU 스타일 `.mat` 파일(`97.mat`, `100.mat` ..., 내부 키 `*_DE_time`)은 바로 변환 가능.

```bat
pip install numpy tensorflow pyserial pillow matplotlib scipy
cd D:\github\mcu_ml\Day4-Vibration\pc

python make_vibration_dataset.py --source cwru_mat --mat_dir ".\archive" --out_dir . --window 256 --step 128 --max_per_file 300 --classes normal,inner,outer
python train_vibration_tflite.py --data_dir . --out_dir .
python make_validation_data.py --tflite vib_int8.tflite --test_npz vib_test.npz --out validation_vib_int8.npz
```

- `normal,inner,outer` = 정상/내륜결함/외륜결함 3클래스(예지보전 기본 데모)
- `--window 256 --step 128` = 256샘플 윈도우, 50% 오버랩
- `--max_per_file` = 파일당 윈도우 수 제한(데이터 균형/메모리 조절)
- 파일 번호 -> 클래스 매핑은 `pc/make_vibration_dataset.py`의 `CWRU_MAP`에서 수정

CSV도 가능(`--source csv`, 컬럼 `v0..v255,label`). 주의: 샘플레이트/윈도우 길이/축/정규화가 학습과 MCU 입력(256, int8 quantize)과 같아야 함. `.mat` 3클래스로 학습하면 MCU/X-CUBE-AI 출력 클래스 수도 3개로 맞아야 함.

## 5. STM32 적용 (F411_AI 프로젝트 재사용)
1. CubeMX에서 F411_AI(또는 새 프로젝트)에 X-CUBE-AI 추가, 모델=`vib_int8.tflite` 로드/Analyze.
2. 생성 코드 기준 입출력 확인(예: 입력 256 bytes, 출력 3 bytes/class scores).
3. `board/app_x-cube-ai.c`를 `...\F411_AI\X-CUBE-AI\App\app_x-cube-ai.c`에 복사.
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
