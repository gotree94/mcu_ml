# NUCLEO-F411RE + X-CUBE-AI MNIST 실시간 UART 추론 가이드 (순수 AI 버전)

## 1. 목표
- PC에서 MNIST 이미지(또는 테스트 샘플)를 UART로 전송하면, NUCLEO-F411RE가 X-CUBE-AI로 추론하고 결과를 UART로 반환하는 실시간 1장 추론 데모를 구성한다.
- 핵심은 **모델 입력 양자화 일치 + UART 프로토콜 일치 + 단일 UART 채널 사용**이다.

## 2. 환경
- 보드: NUCLEO-F411RE (STM32F411RETx, Cortex-M4, 512KB Flash / 128KB RAM)
- IDE/도구: STM32CubeIDE, STM32CubeMX, X-CUBE-AI 10.2.1
- UART: USART2 (ST-LINK VCP), `PA2=USART_TX`, `PA3=USART_RX`, 115200 8N1
- 모델: `C:\Users\Administrator\mnist_int8_quantized.tflite`
  - 입력: `int8 [1,28,28,1]` (784 bytes), scale=`0.003921568859368563`(1/255), zero_point=`-128`
  - 출력: `int8 [1,10]`, scale=`0.00390625`, zero_point=`-128`
- PC Python: `pyserial`, `numpy`, `pillow` (MNIST 샘플 사용 시 `tensorflow`)

## 3. 프로젝트 구성 (F411_AI)
프로젝트: `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_AI`

### 3.1 CubeMX(.ioc) 핵심 설정
- USART2 활성화 (PA2/PA3)
- X-CUBE-AI Core 활성화, 모델 `mnist_int8_quantized.tflite` (network)
- Device Application은 생성 시 Validation으로 되어 있을 수 있음(중요: 4.1 참고)
- 생성 함수 흐름: `MX_GPIO_Init` -> `MX_USART2_UART_Init` -> `MX_X_CUBE_AI_Init` -> `MX_X_CUBE_AI_Process`

### 3.2 main.c 핵심 구조
`main.c`에서 UART를 먼저 초기화하고, AI를 초기화한 뒤 무한 루프에서 처리한다.

```c
#include "main.h"
#include "app_x-cube-ai.h"

UART_HandleTypeDef huart2;

int main(void)
{
  HAL_Init();
  SystemClock_Config();

  MX_GPIO_Init();
  MX_USART2_UART_Init();   // AI/UART 처리 전에 반드시 초기화
  MX_X_CUBE_AI_Init();

  while (1)
  {
    MX_X_CUBE_AI_Process();
  }
}
```

실제 파일: `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_AI\Core\Src\main.c`

## 4. 보드 펌웨어 (실시간 추론 앱)

파일:
- `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_AI\X-CUBE-AI\App\app_x-cube-ai.c`
- 동일본: `D:\github\mcu_ml\Day2-411\realtime_demo\board\app_x-cube-ai.c`

### 4.1 중요한 전제: Validation 앱과 커스텀 앱은 다름
- CubeMX의 X-CUBE-AI `Validation` 앱은 ai_runner용 **바이너리 프로토콜**을 사용한다.
- 이 문서의 PC 스크립트(`pc_mnist_uart.py`)는 **커스텀 단순 프로토콜**(`0xAA55 + 784 bytes`)을 사용한다.
- 따라서 `pc_mnist_uart.py`를 쓰려면 `app_x-cube-ai.c`가 Validation이 아니라 아래 실시간 추론 코드여야 한다.
- CubeMX 재생성 시 `app_x-cube-ai.c`가 Validation 코드로 덮어써질 수 있으므로 다시 교체/복구해야 한다.

### 4.2 UART 프로토콜
- PC -> MCU: `0xAA 0x55` + `784 bytes int8` (28x28, row-major, 양자화 완료 데이터)
- MCU -> PC: `R,<digit>,<score_x1000>\r\n`
- MCU -> PC(오류): `E,timeout\r\n`, `E,infer\r\n`
- LD2 상태:
  - ON: Ready (입력 프레임 대기)
  - OFF: Busy (프레임 수신/추론/응답 처리 중)

### 4.3 입력 양자화 (모델과 동일해야 함)
PC에서 이미지 픽셀(0~255)을 아래 식으로 int8로 변환:
```python
SCALE = 0.003921568859368563  # 1/255
ZP = -128
q = round((pixel/255.0) / SCALE + ZP)  # clamp to [-128,127]
```

### 4.4 보드 핵심 코드
```c
static int acquire_and_process_data(ai_i8* data[])
{
  static uint8_t last = 0;
  uint8_t b;
  if (uart_read_exact(&b, 1, 20) != 0) return 1;            // 수신 바이트 없으면 대기
  if (!(last == 0xAA && b == 0x55)) { last = b; return 1; } // 1바이트 슬라이딩 헤더 동기화
  last = 0;
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET); // busy

  if (uart_read_exact((uint8_t*)data[0], AI_NETWORK_IN_1_SIZE_BYTES, 2000) != 0) {
    const char *msg = "E,timeout\r\n";
    HAL_UART_Transmit(&huart2, (uint8_t*)msg, 10, 100);
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET); // ready
    return 1;
  }
  return 0;
}

static int post_process(ai_i8* data[])
{
  const ai_i8 *out = (const ai_i8*)data[0];
  int best = 0; ai_i8 best_v = out[0];
  for (int i = 1; i < AI_NETWORK_OUT_1_SIZE; i++) {
    if (out[i] > best_v) { best_v = out[i]; best = i; }
  }
  int score_x1000 = (int)((((int)best_v) + 128) * 3.90625f); // 참고용 점수(근사 dequant)
  char line[64];
  int n = snprintf(line, sizeof(line), "R,%d,%d\r\n", best, score_x1000);
  HAL_UART_Transmit(&huart2, (uint8_t*)line, (uint16_t)n, 100);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET); // ready
  return 0;
}

void MX_X_CUBE_AI_Init(void)
{
  int ok = ai_boostrap(data_activations0);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, ok == 0 ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

void MX_X_CUBE_AI_Process(void)
{
  if (network) {
    int res = acquire_and_process_data(data_ins);
    if (res == 0) {
      res = ai_run();
      if (res == 0) post_process(data_outs);
      else {
        const char *msg = "E,infer\r\n";
        HAL_UART_Transmit(&huart2, (uint8_t*)msg, 8, 100);
      }
    }
  }
}
```

## 5. PC 코드 (전송/결과 표시)

파일: `D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py`

핵심 동작:
- MNIST 테스트 샘플 또는 이미지 파일을 28x28 grayscale로 준비
- 모델 입력 형식(int8, scale/zp 일치)으로 양자화
- COM 포트 open 시 DTR/RTS를 끔(보드 자동 리셋/타이밍 흔들림 방지)
- `0xAA55 + 784 bytes` 전송 후 `R,...` 응답 파싱

명령 예시:
```bat
pip install pyserial pillow numpy tensorflow
python D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py --port COM10 --random --show
python D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py --port COM10 --index 123
python D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py --port COM10 --image mydigit.png --show --invert
```

## 6. 실행 절차
1. `F411_AI` 빌드/플래시 (STM32CubeIDE + ST-LINK).
2. 보드 부팅 후 LD2 ON(Ready) 확인.
3. PC에서 `pc_mnist_uart.py` 실행.
4. 같은 명령을 반복 실행해 연속 추론 확인(리셋 불필요).

## 7. 실제 성공 로그 (최종)

* pc_mnist_uart.py

```python
#!/usr/bin/env python3
"""
Send one MNIST image to STM32 NUCLEO-F411RE (X-CUBE-AI) over UART and print prediction.

Protocol:
  PC  -> MCU: 0xAA 0x55 + 784 bytes int8 (28x28, row-major)
  MCU -> PC:  R,<digit>,<score_x1000>\r\n

Usage examples:
  python pc_mnist_uart.py --port COM5 --random
  python pc_mnist_uart.py --port COM5 --index 7
  python pc_mnist_uart.py --port COM5 --image mydigit.png
  python pc_mnist_uart.py --port COM5 --image mydigit.png --show

Notes:
- Image is resized to 28x28 grayscale, normalized to [0,1], then quantized with
  the same params as mnist_int8_quantized.tflite (scale=1/255, zero_point=-128).
- For best results use a white digit on black background (MNIST style).
"""
import argparse
import struct
import sys
import time

import numpy as np

try:
    import serial
except Exception:
    print("pyserial is required: pip install pyserial", file=sys.stderr)
    raise

SCALE = 0.003921568859368563
ZERO_POINT = -128


def quantize_u8_to_int8(img_u8: np.ndarray) -> np.ndarray:
    x = img_u8.astype(np.float32) / 255.0
    q = np.round(x / SCALE + ZERO_POINT)
    return np.clip(q, -128, 127).astype(np.int8)


def load_from_mnist(index: int | None, random: bool) -> tuple[np.ndarray, int | None]:
    from tensorflow.keras.datasets import mnist
    (_, _), (x_test, y_test) = mnist.load_data()
    if random or index is None:
        idx = int(np.random.randint(0, len(x_test)))
    else:
        idx = int(index)
    return x_test[idx], int(y_test[idx])


def load_from_image(path: str, invert: bool) -> np.ndarray:
    from PIL import Image, ImageOps
    img = Image.open(path).convert("L")
    if invert:
        img = ImageOps.invert(img)
    img = img.resize((28, 28), Image.LANCZOS)
    return np.array(img, dtype=np.uint8)


def show_ascii(img_u8: np.ndarray) -> None:
    chars = " .:-=+*#%@"
    for row in img_u8:
        print("".join(chars[min(9, int(p) * 10 // 256)] for p in row))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True, help="COM port, e.g. COM5")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--image", help="Path to image file (png/jpg/bmp)")
    ap.add_argument("--index", type=int, help="MNIST test index (0-9999)")
    ap.add_argument("--random", action="store_true", help="Pick random MNIST sample")
    ap.add_argument("--invert", action="store_true", help="Invert image colors")
    ap.add_argument("--show", action="store_true", help="Print ASCII preview")
    ap.add_argument("--timeout", type=float, default=2.0)
    args = ap.parse_args()

    label = None
    if args.image:
        img = load_from_image(args.image, args.invert)
        src = args.image
    else:
        img, label = load_from_mnist(args.index, args.random)
        src = f"MNIST test idx (label={label})"

    if args.show:
        show_ascii(img)

    payload = quantize_u8_to_int8(img).reshape(-1).tobytes()
    assert len(payload) == 784
    frame = b"\xAA\x55" + payload

    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = args.baud
    ser.timeout = args.timeout
    ser.write_timeout = 2.0
    # NUCLEO ST-LINK VCP toggles DTR/RTS on open which can reset MCU.
    ser.dtr = False
    ser.rts = False
    ser.open()
    try:
        ser.reset_input_buffer()
        ser.reset_output_buffer()
        time.sleep(0.05)
        ser.write(frame)
        ser.flush()
        t0 = time.time()
        line = ser.readline().decode(errors="replace").strip()
        dt = (time.time() - t0) * 1000
    finally:
        ser.close()

    print(f"source: {src}")
    if line.startswith("R,"):
        parts = line.split(",")
        if len(parts) >= 3:
            digit = parts[1]
            score = int(parts[2]) / 1000.0
            print(f"pred : {digit} (score~{score:.3f})  pc_roundtrip={dt:.1f}ms")
            if label is not None:
                print(f"label: {label}  {'OK' if str(label)==digit else 'MISMATCH'}")
        else:
            print(f"resp : {line}")
    else:
        print(f"resp : {line or '(no response)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

```



```text
(base) python pc_mnist_uart.py --port COM10 --random --show
... (tensorflow oneDNN/MessageFactory 경고는 환경 경고, 동작과 무관) ...

source: MNIST test idx (label=5)
pred : 5 (score~0.996)  pc_roundtrip=4.8ms
label: 5  OK
```

의미:
- `pred == label` 이므로 추론 결과 정상
- `score~0.996`은 출력 int8 값을 근사 dequant한 참고 점수
- `pc_roundtrip`은 PC 기준 왕복 시간(UART 전송 + MCU 추론 + 응답)

## 8. 자주 발생한 문제와 원인

| 증상 | 원인 | 해결 |
|---|---|---|
| `resp : ������` | 보드는 Validation(ai_runner) 프로토콜, PC는 커스텀 AA55 프로토콜 사용 | `app_x-cube-ai.c`를 실시간 추론 버전으로 교체 (또는 PC를 Validation/ai_runner 방식으로 맞춤) |
| `E801(HwIOError): Invalid firmware` (ai_runner) | 보드 펌웨어가 Validation 앱이 아님 | CubeMX Device Application=Validation으로 빌드/플래시 |
| 첫 실행만 되고 이후 무응답 | COM 포트 open 시 DTR/RTS 토글로 리셋/타이밍 흔들림, 헤더 재동기 취약 | PC에서 DTR/RTS 비활성화, MCU에서 1바이트 슬라이딩 헤더 동기화 |
| `NIST realtime inference ready` 같은 배너가 응답으로 섞임 | UART에 부팅 배너 printf 출력 | 배너 printf 제거, LD2 Ready 표시 사용 |
| USART2에 다른 텍스트가 섞여 프레임 깨짐 | 같은 UART를 다른 출력이 공유 | AI 추론용 UART는 단일 프로토콜만 사용 |
| `Descriptors cannot be created directly` (ai_runner 사용 시) | protobuf 버전과 ST 생성 pb 코드 불일치 | `set PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python` 또는 protobuf 3.20.x 환경 사용 |

## 9. 확인 체크리스트
- [ ] `F411_AI`가 빌드/플래시됨
- [ ] `main.c`에서 `MX_USART2_UART_Init()` 호출됨
- [ ] `app_x-cube-ai.c`가 실시간 추론 버전(AA55 프로토콜)임
- [ ] LD2 ON(Ready) 상태 확인 후 전송
- [ ] PC 스크립트 포트 번호(COMx) 정확함
- [ ] 이미지 전처리/양자화가 모델 scale/zp와 일치함

## 10. 확장 아이디어
- OpenCV 카메라 프레임을 28x28로 전처리해 연속 추론
- 응답에 추론 시간(ms) 추가
- 버튼(B1) 눌렀을 때만 1회 추론
- 결과를 LCD/OLED로 표시
- Validation(ai_runner)용 프로젝트와 실시간 데모용 프로젝트를 분리 운영
