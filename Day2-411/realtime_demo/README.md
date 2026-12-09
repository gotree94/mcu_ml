# Realtime MNIST demo (NUCLEO-F411RE + X-CUBE-AI)

PC 이미지/카메라 프레임을 28x28 int8로 전처리해서 UART로 보내고, 보드가 `ai_network_run()` 결과를 UART로 돌려주는 최소 예제.

## 구성
- `board/app_x-cube-ai.c` : 보드 측 UART 수신 + 추론 + 응답 (CubeMX 생성 `X-CUBE-AI/App/app_x-cube-ai.c`를 이 파일로 교체)
- `pc/pc_mnist_uart.py` : PC 측 이미지/MNIST 샘플 전송 + 결과 출력

## 1) 보드 쪽 적용
1. STM32CubeIDE에서 `F411_LAB` 프로젝트 열기 (기존 X-CUBE-AI `ApplicationTemplate` 구성 그대로 사용).
2. `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_LAB\X-CUBE-AI\App\app_x-cube-ai.c`를
   `board/app_x-cube-ai.c` 내용으로 교체.
3. `MX_X_CUBE_AI_Process()`를 주기적으로 호출해야 함. 가장 단순한 방법:
   - `Core/Src/main.c`의 `StartDefaultTask` 루프에서 `MX_X_CUBE_AI_Process(); osDelay(1);` 호출.
   - (기존 printf/태스크와 UART를 공유하므로, 실시간 데모 중에는 다른 태스크의 printf를 잠시 끄는 게 안전)
4. 빌드 후 보드에 플래시. UART는 기존 USART2 ST-LINK VCP (115200 8N1).

> CubeMX에서 코드 재생성하면 `app_x-cube-ai.c`가 덮어써질 수 있으니 USER CODE 영역/백업 주의.

## 2) PC 쪽 준비
```bash
pip install pyserial pillow numpy tensorflow   # MNIST 샘플/모델 양자화 파라미터 확인용
```

## 3) 실행
```bash
# MNIST 테스트 샘플 랜덤 전송
python pc/pc_mnist_uart.py --port COM5 --random --show

# 특정 MNIST 인덱스
python pc/pc_mnist_uart.py --port COM5 --index 123

# 직접 그린/캡처한 이미지 (검은 배경+흰 글씨 권장; 반대면 --invert)
python pc/pc_mnist_uart.py --port COM5 --image mydigit.png --show --invert
```

예상 출력:
```
source: MNIST test idx (label=7)
pred : 7 (score~0.996)  pc_roundtrip=xx.xms
label: 7  OK
```

## 프로토콜
- PC -> MCU: `0xAA 0x55` + 784 bytes int8 (28x28 row-major)
- MCU -> PC: `R,<digit>,<score_x1000>\r\n` / 오류 시 `E,...\r\n`
- 양자화: `q = round((pixel/255) / 0.003921568859368563 - 128)` (모델 입력 scale/zp와 동일)

## 카메라로 실시간 보내기 (확장)
OpenCV로 프레임 캡처 후 28x28 전처리해서 같은 프레임 포맷으로 연속 전송:
```python
import cv2, numpy as np, serial
SCALE, ZP = 0.003921568859368563, -128
ser = serial.Serial("COM5", 115200, timeout=1)
cap = cv2.VideoCapture(0)
while True:
    ok, frame = cap.read()
    if not ok: break
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    g = cv2.resize(g, (28,28))
    # 필요시 이진화/반전/중앙정렬 전처리 추가
    q = np.clip(np.round(g.astype(np.float32)/255.0/SCALE + ZP), -128, 127).astype(np.int8)
    ser.write(b"\xAA\x55" + q.tobytes()); ser.flush()
    print(ser.readline().decode(errors="replace").strip())
```
(카메라 입력은 MNIST와 분포가 달라 정확도는 낮을 수 있음; ROI 크롭/이진화/가운데 정렬 전처리가 중요)

## 한계/주의
- 이 방식은 "실시간 단일 추론" 데모용. CubeMX Validation 프로토콜(ai_runner)과는 별개.
- F411 RAM 128KB라 int8 모델 기준으로 동작(현재 모델 활성화 버퍼 5.7KB).
- UART를 다른 태스크 printf와 공유하므로 동시 출력 시 프레이밍 깨질 수 있음(데모 시 다른 출력 중지 권장).
