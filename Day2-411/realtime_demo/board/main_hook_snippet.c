/* main.c에 넣을 최소 훅 (USER CODE 영역에 추가) */

/* USER CODE BEGIN Includes */
#include "app_x-cube-ai.h"
/* USER CODE END Includes */

/* USER CODE BEGIN 2 */
// 기존 Ultrasonic/DHT printf 데모와 UART 충돌하므로, 실시간 MNIST 데모 시에는
// 아래 태스크 생성 2개를 주석 처리하고 defaultTask만 사용 권장.
/* USER CODE END 2 */

/* StartDefaultTask 루프를 아래처럼 교체 (USER CODE BEGIN 5) */
void StartDefaultTask(void *argument)
{
  /* USER CODE BEGIN 5 */
  MX_X_CUBE_AI_Init();
  for(;;)
  {
    MX_X_CUBE_AI_Process();
    osDelay(1);
  }
  /* USER CODE END 5 */
}

/* 주의:
 * - 현재 프로젝트는 main.c에서 MX_X_CUBE_AI_Init()을 이미 호출함(166행 부근).
 *   위처럼 defaultTask에서 다시 호출하려면 기존 호출을 제거하거나, 한 곳만 남기세요.
 * - 가장 덜 건드리는 방법: 기존 MX_X_CUBE_AI_Init()은 그대로 두고,
 *   StartDefaultTask의 for(;;) 안에 MX_X_CUBE_AI_Process(); osDelay(1); 만 추가.
 */
