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

## 4. 보드 펌웨어 (실시간 추론 앱)

파일:
- `C:\Users\Administrator\STM32CubeIDE\workspace_2.2.0\F411_AI\X-CUBE-AI\App\app_x-cube-ai.c`

* 원본 소스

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
extern UART_HandleTypeDef huart2;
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
  int ok = ai_boostrap(data_activations0);
  /* Ready indicator: LD2 on = ready (no UART banner to avoid protocol noise) */
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, ok == 0 ? GPIO_PIN_SET : GPIO_PIN_RESET);
    /* USER CODE END 5 */
}

void MX_X_CUBE_AI_Process(void)
{
    aiValidationProcess();
    /* USER CODE BEGIN 6 */
  int res;
  if (network) {
    res = acquire_and_process_data(data_ins);
    if (res == 0) {
      uint32_t t0 = HAL_GetTick();
      res = ai_run();
      uint32_t dt = HAL_GetTick() - t0;
      if (res == 0) {
        (void)dt; /* timing available; post_process prints result */
        res = post_process(data_outs);
      } else {
        const char *msg = "E,infer\r\n";
        HAL_UART_Transmit(&huart2, (uint8_t*)msg, (uint16_t)strlen(msg), 100);
      }
    }
  }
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


- 수정할 코드 app_x-cube-ai.c

```c
/**
  ******************************************************************************
  * @file    app_x-cube-ai.c
  * @brief   MNIST realtime UART inference (PC image -> UART -> ai_run -> UART)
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
 * Protocol (binary, little-endian):
 *  PC -> MCU: 0xAA 0x55 + 784 bytes int8 (28x28, row-major, already quantized)
 *  MCU -> PC: "R,<digit>,<score>,<ms>\n"
 *  MCU -> PC: "E,<reason>\n" on error
 *
 * Quantization must match model input: q = round(x/0.003921568859368563 - 128)
 * where x is float pixel in [0,1].
 */
static int uart_read_exact(uint8_t *buf, uint16_t len, uint32_t timeout_ms)
{
  return (HAL_UART_Receive(&huart2, buf, len, timeout_ms) == HAL_OK) ? 0 : -1;
}

static int acquire_and_process_data(ai_i8* data[])
{
  static uint8_t last = 0;
  uint8_t b;
  if (uart_read_exact(&b, 1, 20) != 0) return 1; /* no byte yet */
  if (!(last == 0xAA && b == 0x55)) { last = b; return 1; } /* resync byte-by-byte */
  last = 0;
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET); /* busy */
  if (uart_read_exact((uint8_t*)data[0], AI_NETWORK_IN_1_SIZE_BYTES, 2000) != 0) {
    const char *msg = "E,timeout\r\n";
    HAL_UART_Transmit(&huart2, (uint8_t*)msg, (uint16_t)strlen(msg), 100);
    HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET); /* ready again */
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
  /* dequantize score roughly: (q - zp) * scale = (q + 128) * 0.00390625 */
  int score_x1000 = (int)((((int)best_v) + 128) * 3.90625f);
  char line[64];
  int n = snprintf(line, sizeof(line), "R,%d,%d\r\n", best, score_x1000);
  HAL_UART_Transmit(&huart2, (uint8_t*)line, (uint16_t)n, 100);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET); /* ready again */
  return 0;
}
/* USER CODE END 2 */

void MX_X_CUBE_AI_Init(void)
{
  /* USER CODE BEGIN 5 */
  int ok = ai_boostrap(data_activations0);
  /* Ready indicator: LD2 on = ready (no UART banner to avoid protocol noise) */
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
      uint32_t t0 = HAL_GetTick();
      res = ai_run();
      uint32_t dt = HAL_GetTick() - t0;
      if (res == 0) {
        (void)dt; /* timing available; post_process prints result */
        res = post_process(data_outs);
      } else {
        const char *msg = "E,infer\r\n";
        HAL_UART_Transmit(&huart2, (uint8_t*)msg, (uint16_t)strlen(msg), 100);
      }
    }
  }
  /* USER CODE END 6 */
}

#ifdef __cplusplus
}
#endif
```

### 4.1 중요한 전제: Validation 앱과 커스텀 앱은 다름
- CubeMX의 X-CUBE-AI `Validation` 앱은 ai_runner용 **바이너리 프로토콜**을 사용한다.
- 이 문서의 PC 스크립트(`pc_mnist_uart.py`)는 **커스텀 단순 프로토콜**(`0xAA55 + 784 bytes`)을 사용한다.
- 따라서 `pc_mnist_uart.py`를 쓰려면 `app_x-cube-ai.c`가 Validation이 아니라 아래 실시간 추론 코드여야 한다.
- CubeMX 재생성 시 `app_x-cube-ai.c`가 Validation 코드로 덮어써질 수 있으므로 다시 교체/복구해야 한다.

### 4.2 `app_x-cube-ai.c`에서 수정/교체할 부분

CubeMX가 X-CUBE-AI Application을 `Validation`으로 생성하면 `app_x-cube-ai.c`는 `aiValidationInit()/aiValidationProcess()` 기반(바이너리 프로토콜)으로 만들어진다. `pc_mnist_uart.py`(커스텀 UART 프로토콜)를 쓰려면 아래처럼 바꿔야 한다. 가장 안전한 방법은 `app_x-cube-ai.c`를 통째로 복사하는 것이다.

| 위치 | CubeMX Validation 기본 | 실시간 추론용으로 변경 |
|---|---|---|
| include | `bsp_ai.h`, `aiValidation.h`, `DEF_DATA_IN/OUT` 매크로 중심 | `network.h`, `network_data.h`, `extern UART_HandleTypeDef huart2;` 추가 |
| IO 버퍼 | `DEF_DATA_IN` / `DEF_DATA_OUT` | `AI_NETWORK_IN/OUT_*` 크기로 `data_in_1/data_out_1` 직접 선언 (`int8 784B / 10B`) |
| 네트워크 핸들 | Validation 내부가 관리 | `static ai_handle network = AI_HANDLE_NULL;` + `ai_network_create_and_init/inputs_get/outputs_get/run/get_error` 사용 |
| `MX_X_CUBE_AI_Init()` | `MX_UARTx_Init(); aiValidationInit();` | `ai_boostrap()` 호출 + LD2 ON(Ready) 표시. (`MX_UARTx_Init()`는 main에서 USART2 이미 초기화했으면 중복 호출 금지) |
| `MX_X_CUBE_AI_Process()` | `aiValidationProcess();` | `acquire_and_process_data()` -> `ai_run()` -> `post_process()` 순서로 1프레임 처리 |
| 입력 수신 | (Validation 내부) | UART에서 `0xAA 0x55` 헤더를 **1바이트 슬라이딩 동기화** 후 784바이트 payload 수신 |
| 결과 송신 | (Validation 내부) | `R,<digit>,<score_x1000>\r\n` 전송, 오류 시 `E,timeout`/`E,infer` |
| 상태 표시 | 없음 | LD2 ON=Ready, OFF=Busy (`HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, ...)`) |
| UART 출력 | 배너/printf 가능 | 바이너리/텍스트 프로토콜 혼선 방지를 위해 배너 `printf` 제거 |

빠른 적용(권장):
1. `app_x-cube-ai.c`를 `...\F411_AI\X-CUBE-AI\App\app_x-cube-ai.c`에 덮어쓴다.
2. `main.c`에 `MX_USART2_UART_Init();`가 `MX_X_CUBE_AI_Init();`보다 먼저 있는지 확인한다.
3. 빌드/플래시 후 LD2 ON(Ready) 확인.

직접 수정할 때 검색할 문자열(CubeMX 생성본 기준):
- `#include "aiValidation.h"` / `#include "bsp_ai.h"` / `DEF_DATA_IN` / `DEF_DATA_OUT`
- `MX_UARTx_Init();` , `aiValidationInit();` , `aiValidationProcess();`
- 위 항목들을 제거/교체하고, `network.h`/`network_data.h` 기반의 `ai_network_*` + UART 수신/응답 코드로 바꾼다.

### 4.3 UART 프로토콜
- PC -> MCU: `0xAA 0x55` + `784 bytes int8` (28x28, row-major, 양자화 완료 데이터)
- MCU -> PC: `R,<digit>,<score_x1000>\r\n`
- MCU -> PC(오류): `E,timeout\r\n`, `E,infer\r\n`
- LD2 상태:
  - ON: Ready (입력 프레임 대기)
  - OFF: Busy (프레임 수신/추론/응답 처리 중)

### 4.4 입력 양자화 (모델과 동일해야 함)
PC에서 이미지 픽셀(0~255)을 아래 식으로 int8로 변환:
```python
SCALE = 0.003921568859368563  # 1/255
ZP = -128
q = round((pixel/255.0) / SCALE + ZP)  # clamp to [-128,127]
```

### 4.5 보드 핵심 코드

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

파일: `pc_mnist_uart.py`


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

핵심 동작:
- MNIST 테스트 샘플 또는 이미지 파일을 28x28 grayscale로 준비
- 모델 입력 형식(int8, scale/zp 일치)으로 양자화
- COM 포트 open 시 DTR/RTS를 끔(보드 자동 리셋/타이밍 흔들림 방지)
- `0xAA55 + 784 bytes` 전송 후 `R,...` 응답 파싱

명령 예시:
```bat
pip install pyserial pillow numpy tensorflow
python pc_mnist_uart.py --port COM10 --random --show
python pc_mnist_uart.py --port COM10 --index 123
python pc_mnist_uart.py --port COM10 --image mydigit.png --show --invert
```

## 6. 실행 절차
1. `F411_AI` 빌드/플래시 (STM32CubeIDE + ST-LINK).
2. 보드 부팅 후 LD2 ON(Ready) 확인.
3. PC에서 `pc_mnist_uart.py` 실행.
4. 같은 명령을 반복 실행해 연속 추론 확인(리셋 불필요).

## 7. 실제 성공 로그 (최종)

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

```text
(base) C:\Users\Administrator>python pc_mnist_uart.py --port COM10 --random --show
2026-12-09 20:55:29.256134: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
2026-12-09 20:55:30.301370: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'




             :@+
             -@%
             -@%  :
             #@% .=
             %@+ :=
             %@. ==
            =@%  @=
            *@# :@=
            %@# =@=
            %@- =@=
           :@%   ==
           +@*
           #@=
          -@@
          *@*
          #@+   *.
          @@:   #@-
         +@%    #@=
         %@+    #@=
         :@:    :+:




source: MNIST test idx (label=1)
pred : 1 (score~0.531)  pc_roundtrip=4.8ms
label: 1  OK

(base) C:\Users\Administrator>python pc_mnist_uart.py --port COM10 --index 123
2026-12-09 20:55:43.486322: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
2026-12-09 20:55:44.498072: I tensorflow/core/util/port.cc:153] oneDNN custom operations are on. You may see slightly different numerical results due to floating-point round-off errors from different computation orders. To turn them off, set the environment variable `TF_ENABLE_ONEDNN_OPTS=0`.
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
AttributeError: 'MessageFactory' object has no attribute 'GetPrototype'
source: MNIST test idx (label=6)
pred : 6 (score~0.996)  pc_roundtrip=4.0ms
label: 6  OK

(base) C:\Users\Administrator>python pc_mnist_uart.py --port COM10 --image mnist_samples\sample_0_label_7.bmp --show







      -#*+:.
      %@@@@@########*:
      :=:=*%@%@@@@%@@+
            : :::: @@=
                  -@%
                  @@-
                 +@@.
                :@@:
                +@#
                %@:
               =@#
              :@@:
              %@*
             #@%.
            .@@-
           .%@=
           +@@:
          :@@@:
          =@@%.
          =@%

source: mnist_samples\sample_0_label_7.bmp
pred : 7 (score~0.996)  pc_roundtrip=4.6ms
```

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
- [ ] `main.c`에서 `MX_USART2_UART_Init()` -> `MX_X_CUBE_AI_Init()` 순서로 호출됨
- [ ] `app_x-cube-ai.c`가 실시간 추론 버전(AA55 프로토콜)임 (`aiValidation*` 호출이 남아있지 않음)
- [ ] `app_x-cube-ai.c`에서 `huart2`/`network.h`/`network_data.h` 포함 및 `ai_network_*` API 사용
- [ ] 부팅 배너 printf 제거됨, LD2 ON(Ready) 상태 확인 후 전송
- [ ] PC 스크립트 포트 번호(COMx) 정확함
- [ ] 이미지 전처리/양자화가 모델 scale/zp와 일치함 (`1/255`, zp=`-128`)

## 10. 확장 아이디어
- OpenCV 카메라 프레임을 28x28로 전처리해 연속 추론
- 응답에 추론 시간(ms) 추가
- 버튼(B1) 눌렀을 때만 1회 추론
- 결과를 LCD/OLED로 표시
- Validation(ai_runner)용 프로젝트와 실시간 데모용 프로젝트를 분리 운영


## 11. `app_x-cube-ai.c` 원본 대비 수정 내역 (CubeMX 생성본 -> 실시간 추론)

이 섹션은 `F411_AI`를 실시간 UART 추론용으로 만들 때, CubeMX/X-CUBE-AI가 생성한 `app_x-cube-ai.c`를 **어떤 이유로 어떻게 바꿨는지** 정리한 것이다. (위의 4.2/4.5와 같은 내용이 일부 겹치지만, 원본 대비 관점으로 추가 기록)

### 11.1 원본(생성본) 상태
- `F411_AI.ioc` 기준 X-CUBE-AI Device Application이 `Validation`으로 생성됨.
- 생성된 `app_x-cube-ai.c` 특징:
  - `#include "bsp_ai.h"`, `#include "aiValidation.h"`
  - `DEF_DATA_IN` / `DEF_DATA_OUT` 매크로 사용
  - `MX_X_CUBE_AI_Init()`에서 `MX_UARTx_Init(); aiValidationInit();`
  - `MX_X_CUBE_AI_Process()`에서 `aiValidationProcess();`
- 이 구조는 ST ai_runner/Validation 프로토콜(바이너리)용이다. 즉, PC가 보내는 데이터 형식/순서가 정해져 있고, 우리가 만든 `pc_mnist_uart.py`의 단순 프레임(`0xAA55 + 784 int8`)과 다르다.

### 11.2 왜 수정했는가
| 문제/목표 | 원본 상태 | 수정 이유 |
|---|---|---|
| PC 커스텀 스크립트와 통신 | Validation 바이너리 프로토콜 | `pc_mnist_uart.py`가 보내는 `AA55+784B` 프레임을 직접 받으려면 프로토콜이 맞아야 함. 불일치 시 `������` 같은 깨진 응답/무응답 발생 |
| 실시간 1장 추론 | Validation 배치/프로토콜 중심 | 버튼/카메라/PC 이미지 1장을 바로 추론하는 단순 루프가 필요 |
| UART 충돌 방지 | 배너 printf/Validation 출력 가능 | USART2는 데이터 채널로만 사용해야 프레임이 깨지지 않음 |
| 연결 타이밍 확인 | 상태 표시 없음 | 포트 open/DTR 토글 후 언제 보내야 하는지 보이도록 LD2 Ready/Busy 표시 필요 |
| 재동기 | 고정 프로토콜 파서 | 리셋/노이즈/부분 수신 시 바이트 스트림이 어긋날 수 있어 `0xAA 0x55` 재동기 필요 |

### 11.3 무엇을 어떻게 수정했는가

#### A. 헤더/의존성
- 제거/미사용: `bsp_ai.h`, `aiValidation.h` 중심 구조
- 추가:
  - `#include "network.h"`
  - `#include "network_data.h"`
  - `extern UART_HandleTypeDef huart2;`
- 이유: Validation 엔진 대신 생성된 네트워크 C API(`ai_network_*`)를 직접 호출하기 위해.

#### B. 입출력 버퍼/핸들
- 원본: `DEF_DATA_IN` / `DEF_DATA_OUT`
- 변경:
  - 입력 버퍼 `ai_i8 data_in_1[AI_NETWORK_IN_1_SIZE_BYTES]` (784B, int8)
  - 출력 버퍼 `ai_i8 data_out_1[AI_NETWORK_OUT_1_SIZE_BYTES]` (10B, int8)
  - `static ai_handle network = AI_HANDLE_NULL;`
- 이유: MNIST int8 모델의 실제 입출력 크기에 맞는 버퍼를 명시하고, 추론 호출에 사용할 네트워크 핸들을 보관.

#### C. 초기화 함수 (`MX_X_CUBE_AI_Init`)
- 원본:
  ```c
  MX_UARTx_Init();
  aiValidationInit();
  ```
- 변경:
  ```c
  int ok = ai_boostrap(data_activations0);
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, ok == 0 ? GPIO_PIN_SET : GPIO_PIN_RESET);
  ```
- 이유:
  - `MX_USART2_UART_Init()`는 `main.c`에서 이미 수행하므로 중복 초기화/링크 충돌 가능성을 피함.
  - Validation 대신 네트워크 생성/초기화(`ai_network_create_and_init`)를 수행.
  - 부팅 배너 printf를 없애고 LD2 ON으로 Ready를 표시해 UART 오염을 방지.

#### D. 처리 함수 (`MX_X_CUBE_AI_Process`)
- 원본:
  ```c
  aiValidationProcess();
  ```
- 변경:
  ```c
  acquire_and_process_data() -> ai_run() -> post_process()
  ```
- 이유: Validation 프로토콜 상태머신 대신, “프레임 1개 수신 -> 1회 추론 -> 1줄 응답”의 단순 실시간 루프로 바꾸기 위해.

#### E. UART 수신/동기화 (`acquire_and_process_data`)
- 추가 로직:
  - 1바이트씩 읽어 `0xAA 0x55` 헤더를 슬라이딩 방식으로 탐색
  - 헤더 확인 후 784바이트 payload 수신
  - 수신 시작 시 LD2 OFF(Busy), 타임아웃 시 `E,timeout` 후 LD2 ON
- 이유:
  - ST-LINK VCP open 시 리셋/쓰레기 바이트가 섞여도 재동기 가능.
  - 고정 길이(784B)라 단순하고 빠름.

#### F. 추론/응답 (`ai_run`, `post_process`)
- `ai_run()`:
  - `ai_network_run(network, ai_input, ai_output)` 호출
  - 오류 시 `ai_network_get_error()` 확인
- `post_process()`:
  - 출력 10개(int8) 중 최대값 인덱스를 digit으로 선택
  - 점수는 참고용으로 `((q + 128) * 0.00390625) * 1000` 형태의 근사값(`score_x1000`) 계산
  - UART로 `R,<digit>,<score_x1000>\r\n` 전송 후 LD2 ON
- 이유:
  - PC가 읽기 쉬운 텍스트 응답으로 결과를 즉시 확인.
  - 출력은 quantized int8이므로 완전한 softmax 확률은 아니고, 데모용 참고 점수로 표시.

### 11.4 수정 후 동작 요약
1. 보드 부팅 -> `MX_USART2_UART_Init()` -> `MX_X_CUBE_AI_Init()`(모델 init, LD2 ON)
2. PC가 `0xAA55 + 784B int8` 전송
3. MCU가 헤더 동기화 후 784B 수신
4. `ai_network_run()` 1회 실행
5. 최대 출력 클래스와 점수를 `R,<digit>,<score_x1000>`로 응답
6. LD2 ON 복귀, 다음 프레임 대기

### 11.5 적용 시 주의 (재생성/유지보수)
- CubeMX에서 X-CUBE-AI 코드 재생성 시 `app_x-cube-ai.c`가 다시 Validation 템플릿으로 덮어써질 수 있다.
- 덮어써진 경우 증상: `pc_mnist_uart.py` 응답이 `������` 또는 무응답.
- 빠른 복구: `D:\github\mcu_ml\Day2-411\realtime_demo\board\app_x-cube-ai.c`를 `...\F411_AI\X-CUBE-AI\App\app_x-cube-ai.c`에 덮어쓰기 후 재빌드.
- `main.c`도 재생성되면 `MX_USART2_UART_Init()` 호출 위치/유무를 다시 확인한다.
