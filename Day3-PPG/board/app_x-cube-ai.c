<<<<<<< HEAD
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
=======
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
>>>>>>> 0036160eb22d8e0a6358a6479adf738273167faf
