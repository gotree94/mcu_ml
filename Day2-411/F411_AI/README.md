# NUCLEO-F411RE + X-CUBE-AI MNIST 실시간 추론 (RTOS 제거 순수 버전) 정리

## 1. 목표
- PC에서 MNIST 이미지(또는 테스트 샘플)를 UART로 보내면, STM32F411RE(Nucleo-F411RE)에서 X-CUBE-AI로 추론하고 결과를 UART로 돌려주는 **실시간 1장 추론 데모** 구성.
- 기존 `F411_LAB`(FreeRTOS + Ultrasonic/DHT + X-CUBE-AI 혼합)에서 UART 충돌 문제가 있어, **RTOS 없는 순수 AI 프로젝트 `F411_AI`**로 분리.

## 2. 환경 / 대상
- 보드: NUCLEO-F411RE (STM32F411RETx, Cortex-M4, 512KB Flash / 128KB RAM)
- IDE/도구: STM32CubeIDE, STM32CubeMX, X-CUBE-AI 10.2.1
- 통신: USART2 (ST-LINK VCP), `PA2=USART_TX`, `PA3=USART_RX`, 115200 8N1
- 모델: `C:\Users\Administrator\mnist_int8_quantized.tflite`
  - 입력: `int8`, shape `[1,28,28,1]` (784 bytes), scale=`0.003921568859368563`(=1/255), zero_point=`-128`
  - 출력: `int8`, shape `[1,10]`, scale=`0.00390625`, zero_point=`-128`
  - Flash 약 121~125KB / Activation RAM 약 5.7KB (F411 128KB RAM에 적합)
- PC: Python (Anaconda), `pyserial`, `numpy`, `pillow`, (`tensorflow`는 MNIST 샘플 로드용)

## 3. 프로젝트 경로
- RTOS 혼합 원본(문제 확인용): `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_LAB`
- RTOS 제거 순수 AI 프로젝트(최종): `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_AI`
- PC/보드 데모 소스 모음: `D:\github\mcu_ml\Day2-411\realtime_demo\`
  - `pc/pc_mnist_uart.py` : PC -> UART 이미지 전송/결과 표시
  - `board/app_x-cube-ai.c` : 보드 측 실시간 추론 코드(교체용)
  - `board/main_hook_snippet.c` : main 연결 참고
  - `README.md`

## 4. F411_AI 프로젝트 구성(최종)

### 4.1 CubeMX/ioc 설정
- `F411_AI.ioc`
  - FreeRTOS 없음
  - USART2 활성화 (PA2/PA3)
  - X-CUBE-AI Core 활성화, 모델=`mnist_int8_quantized.tflite`(network)
  - Device Application은 CubeMX에서 `Validation`으로 생성되어 있었음(아래 5.1 참고)
  - 생성 함수 순서: `MX_GPIO_Init` -> `MX_USART2_UART_Init` -> `MX_X_CUBE_AI_Init` -> `MX_X_CUBE_AI_Process`

### 4.2 main.c (RTOS 제거, 순수 폴링 루프)
핵심 포인트: UART2를 먼저 초기화하고, AI init 후 while(1)에서 계속 process.

```c
#include "main.h"
#include "app_x-cube-ai.h"

UART_HandleTypeDef huart2;

int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_X_CUBE_AI_Init();
  /* USER CODE BEGIN 2 */
  MX_USART2_UART_Init();   /* 중요: X-CUBE-AI/printf/UART 수신 전에 초기화 */
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

  MX_X_CUBE_AI_Process();
    /* USER CODE BEGIN 3 */
  }
  /* USER CODE END 3 */
}
```

실제 파일: `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_AI\Core\Src\main.c`

## 5. 핵심 문제와 수정

### 5.1 "Validation 앱"과 "커스텀 실시간 앱" 혼동 (가장 중요)
- 증상: PC 스크립트(`pc_mnist_uart.py`) 실행 시 `resp : ������` 같은 깨진 응답.
- 원인: `F411_AI`가 CubeMX에서 X-CUBE-AI Device Application=`Validation`으로 생성됨.
  - `app_x-cube-ai.c`가 `aiValidationInit()/aiValidationProcess()` 기반(ai_runner 바이너리 프로토콜).
  - PC 스크립트는 커스텀 프로토콜(`0xAA 0x55 + 784바이트`)을 보냄 -> 프로토콜 불일치.
- 확인 근거:
  - `F411_AI.ioc`: `STMicroelectronics.X-CUBE-AI.10.2.1.ApplicationCcDeviceJjApplication=Validation`
  - `F411_AI/X-CUBE-AI/App/`에 `aiValidation.c`, `aiPbMgr.c`, `stm32msg.pb.c` 등 Validation 구성 파일 존재.
- 해결: `X-CUBE-AI/App/app_x-cube-ai.c`를 커스텀 실시간 추론 코드로 교체.
  - (대안) ST ai_runner/Validation을 그대로 쓰려면 보드는 Validation 펌웨어 유지 + PC는 ai_runner/STM32CubeAI validation 프로토콜 사용. 단, ST 제공 `mnist/test.py`는 float32 MNIST 입력을 보내므로 현재 int8 모델과 입력 형식이 안 맞을 수 있음.

### 5.2 USART2 미초기화
- 증상/위험: 커스텀 앱은 `huart2`로 직접 수신/송신하는데 main에서 `MX_USART2_UART_Init()` 호출이 빠져 있었음.
- 해결: `main.c`에 `MX_USART2_UART_Init();` 추가 (`MX_X_CUBE_AI_Init()` 전에).

### 5.3 RTOS 혼합 버전(F411_LAB)에서의 UART 충돌
- 증상:
  - `resp : D,26054,879,1,0` (Ultrasonic 태스크 출력)
  - `resp : TH,26312,250,370,1,0` (DHT 태스크 출력)
  - `resp : 040,879,1,2` (AI 응답 프레임이 다른 printf와 섞여 깨짐)
- 원인: 같은 USART2를 AI 프로토콜과 Ultrasonic/DHT `printf`가 동시 사용.
- 해결: F411_AI로 분리(근본 해결). 임시로는 F411_LAB에서 Ultrasonic/DHT 태스크 생성/초기화/printf를 비활성화.

### 5.4 "첫 번째만 성공, 이후 무응답/깨진 응답"
- 증상:
  - 첫 실행 후 다음 실행: `resp : (no response)`
  - 또는 `resp : NIST realtime inference ready` (부팅 배너 일부가 읽힘)
- 원인:
  1. PC가 COM 포트 open 시 DTR/RTS 토글 -> ST-LINK VCP를 통해 MCU 리셋/타이밍 흔들림.
  2. MCU 부팅 배너 printf가 UART 버퍼를 오염.
  3. 2바이트 헤더를 한 번에 읽는 단순 동기화라 바이트 스트림이 어긋나면 재동기 실패.
- 해결:
  - PC: DTR/RTS 비활성화, open 후 input/output buffer clear, 짧은 대기 후 프레임 전송.
  - MCU: 배너 printf 제거, `0xAA 0x55`를 **1바이트씩 슬라이딩 방식으로 재동기**.
  - MCU: LD2로 상태 표시(Ready/Busy)하여 전송 타이밍 확인.

### 5.5 F411_LAB에서 겪은 빌드 오류(참고)
- CubeMX Validation 재생성 후 USER CODE에 이전 템플릿 코드가 섞여 컴파일 오류:
  - `implicit declaration of function 'ai_boostrap'`
  - `expected expression before ')' token` (`if ()`)
  - `acquire_and_process_data/ai_run/post_process/ai_log_err` 미정의
- 링크 오류:
  - `undefined reference to MX_USART2_UART_Init` (app_x-cube-ai.c에서 `MX_UARTx_Init()` 호출 -> bsp_ai.h가 `MX_USART2_UART_Init`로 매핑되지만 main.c에서 static 정의)
- 해결:
  - 깨진 USER CODE 블록 정리(Validation 흐름 유지 시 `aiValidationInit/Process`만 남김).
  - `MX_UARTx_Init()` 호출 제거(USART2는 main에서 이미 초기화).
  - `StartDefaultTask` 루프에서 `MX_X_CUBE_AI_Process()` 호출 연결.

## 6. 최종 보드 코드 (실시간 추론, app_x-cube-ai.c)

파일: `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_AI\X-CUBE-AI\App\app_x-cube-ai.c`
(동일본: `D:\github\mcu_ml\Day2-411\realtime_demo\board\app_x-cube-ai.c`)

### 6.1 동작/프로토콜
- PC -> MCU: `0xAA 0x55` + `784 bytes int8` (28x28, row-major, 이미 양자화된 값)
- MCU -> PC: `R,<digit>,<score_x1000>\r\n` (성공)
- MCU -> PC: `E,timeout\r\n` (payload 수신 타임아웃)
- 상태 LED: LD2 ON=Ready, LD2 OFF=수신/추론 중(Busy)

### 6.2 핵심 로직
```c
// 입력 양자화(PC에서 수행, 모델과 동일 파라미터)
// q = round((pixel/255.0) / 0.003921568859368563 + (-128))

static int acquire_and_process_data(ai_i8* data[])
{
  static uint8_t last = 0;
  uint8_t b;
  if (uart_read_exact(&b, 1, 20) != 0) return 1;          // 바이트 없으면 대기
  if (!(last == 0xAA && b == 0x55)) { last = b; return 1; } // 1바이트 슬라이딩 재동기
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
  int score_x1000 = (int)((((int)best_v) + 128) * 3.90625f); // 대략적 dequant score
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

### 6.3 CubeMX 재생성 주의
- CubeMX/X-CUBE-AI 코드 생성 시 `app_x-cube-ai.c`가 덮어써질 수 있음.
- 재생성 후에는 다시 `D:\github\mcu_ml\Day2-411\realtime_demo\board\app_x-cube-ai.c`를 복사하거나 USER CODE/로직을 복구해야 함.
- `MX_USART2_UART_Init()` 호출도 main.c 재생성 시 확인 필요.

## 7. PC 코드 (pc_mnist_uart.py)

파일: `D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py`

핵심:
- MNIST 테스트 샘플 또는 이미지 파일을 28x28 grayscale로 준비.
- 모델 입력과 동일하게 quantize: `q = round((pixel/255) / 0.003921568859368563 - 128)`, int8 clamp.
- UART open 시 DTR/RTS 끔(보드 리셋 방지), 버퍼 flush 후 `0xAA55 + 784B` 전송.
- 응답 `R,<digit>,<score_x1000>` 파싱.

실행 예:
```bat
pip install pyserial pillow numpy tensorflow
python D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py --port COM10 --random --show
python D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py --port COM10 --index 123
python D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py --port COM10 --image mydigit.png --show --invert
```

## 8. 빌드/플래시/실행 절차 (F411_AI)
1. STM32CubeIDE에서 `F411_AI` 빌드 (Debug).
2. ST-LINK로 플래시.
3. 보드의 LD2가 켜지면 Ready 상태.
4. PC에서 실행:
   ```bat
   python D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py --port COM10 --random --show
   ```
5. 같은 명령을 반복 실행해 연속 추론 확인(리셋 불필요).

## 9. 최종 성공 테스트 결과 (실제 로그)

```text
(base) D:\github\mcu_ml\Day2-411\realtime_demo>python D:\github\mcu_ml\Day2-411\realtime_demo\pc\pc_mnist_uart.py --port COM10 --random --show
... (tensorflow oneDNN/MessageFactory 경고는 환경 경고, 동작과 무관) ...

              .:.
             .*@#
             :@@#
           .-%@@=
          -#@@@+
        -#@@%%@-
      -#@@%: %@-
    :#@@#-   %@.
  :*@@#-     %@.
 :%@@=.      #@:
 -==:        %@-
             @@.
            =@%
           :@@:
           %@=
          *@+
        .#@#
       :%@%
      -@@*.
     =@@=
    =@@:
   +@#
  =@*

source: MNIST test idx (label=5)
pred : 5 (score~0.996)  pc_roundtrip=4.8ms
label: 5  OK
```

해석:
- `pred : 5`, `label : 5`, `OK` => MCU 추론 결과가 정답과 일치.
- `score~0.996` => 출력 int8 최대값을 대략 dequant한 점수(정확 확률이 아니라 참고용 점수).
- `pc_roundtrip=4.8ms` => PC에서 프레임 전송 후 응답 수신까지 왕복 시간(USB-UART/MCU 처리 포함).

## 10. 실패 로그와 원인 매핑

| 관찰된 응답/증상 | 원인 | 조치 |
|---|---|---|
| `resp : ������` | 보드가 Validation(ai_runner) 바이너리 프로토콜로 동작 중, PC는 커스텀 AA55 프로토콜 전송 | 보드 `app_x-cube-ai.c`를 실시간 데모 코드로 교체 또는 PC를 ai_runner/Validation에 맞춤 |
| `runtime ... is not connected (error=E801 Invalid firmware)` | ST ai_runner가 붙었지만 보드 펌웨어가 Validation 앱이 아님 | CubeMX Device Application=Validation으로 빌드/플래시 |
| `D,26054,879,1,0` / `TH,26312,...` 섞임 | Ultrasonic/DHT 태스크가 같은 USART2로 printf | RTOS 데모 태스크 비활성화, AI 전용 프로젝트 분리 |
| `resp : NIST realtime inference ready` | 부팅 배너가 UART 버퍼에 남아 응답으로 읽힘 | 배너 제거, DTR/RTS 제어, LD2 Ready 확인 후 전송 |
| 첫 회만 성공 후 무응답 | COM open 시 리셋/DTR 토글 + 헤더 재동기 취약 | PC DTR/RTS off, MCU 1바이트 슬라이딩 헤더 동기화 |
| `Descriptors cannot be created directly` (ai_runner) | Anaconda protobuf 버전과 ST 생성 pb 코드 불일치 | `set PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python` (또는 protobuf 3.20.x venv) |

## 11. 학습 포인트
- X-CUBE-AI의 "Validation" 앱은 편리하지만 **고정된 바이너리 프로토콜**을 사용한다. 커스텀 UART 프로토콜과 동시에 쓸 수 없다.
- MCU 추론 자체보다 **입력 전처리/양자화 일치**가 정확도에 결정적이다.
  - 학습/평가와 동일한 정규화(`pixel/255`) 후 TFLite input quantization(scale/zp) 적용.
- UART 단일 채널을 여러 태스크/printf가 공유하면 바이너리 프로토콜이 쉽게 깨진다.
- 실시간 디버깅 시 "Ready LED(LD2)" 같은 비-UART 상태 표시가 매우 유용하다.
- ST-LINK VCP는 포트 open 시 DTR/RTS에 의해 보드 리셋/부팅 로그가 섞일 수 있으므로 PC 측 시리얼 설정을 명시해야 한다.

## 12. 다음 확장 아이디어
- PC에서 OpenCV 카메라 프레임을 받아 28x28 이진화/중앙정렬 후 연속 전송.
- MCU 응답에 추론 시간(ms, `HAL_GetTick`)을 포함.
- 버튼(B1) 누를 때만 1회 추론하거나, 결과를 LCD/OLED에 표시.
- `Validation on target`(CubeMX)과 커스텀 앱을 별도 빌드 구성/프로젝트로 분리해 목적별 사용.
