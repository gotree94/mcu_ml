# MCU 기반 TinyML 확장 아이템 정리

## A. 응용 아이템

### 1. 예지보전(PdM)
* 모터 전류(MCSA) 고장 분류: 전류 1D 윈도우 → 1D CNN/MLP
* 센서 퓨전: 진동+온도+전류 멀티채널 입력
* 이상탐지: 정상 데이터만 학습(Autoencoder), 재구성오차로 이상 판정

### 2. 모션/IMU
* 제스처/자세/HAR/낙상 감지
* 가속도·자이로(6축) 윈도우 → 1D CNN

### 3. 음향
* 키워드 스팟팅(KWS)
* 설비 이상음 감지: 파형 또는 MFCC/스펙트로그램 → 소형 CNN

### 4. 헬스/환경
* PPG 부정맥/신호품질(SQI) 판정
* 가스/CO2/압력/전력 시계열 이상탐지

### 5. 비전(경량)
* 사람/물체 유무, 간단 불량검출
* F411은 RAM/Flash 제한 큼 → STM32H7/N6 또는 외부메모리 권장

### 6. 시스템/배포 확장
* 전처리: FFT/RMS/Crest/MFCC 온디바이스 처리
* 최적화: int8 PTQ/QAT, 지연·RAM·Flash·정확도 측정
* 운용: 저전력 wake-on-event, confidence/unknown/drift 처리
* 운영: SD/UART 로깅, 모델 버전관리/교체

## B. 데이터셋/파이프라인 확장

### 7. 진동 1D 윈도우 (현재 Day4 파이프라인 재사용)
* CWRU(현재 archive): ball 추가, normal/inner/outer/ball, DE/FE/BA 채널 비교, 고장 직경/하중별 분류 (CWRU_MAP/--classes 수정)
* MFPT: 정상/내륜/외륜, 구조 단순(.mat/.csv → 256 윈도우)
* MaFaulDa: 정상/불균형/정렬불량/베어링 등 다중 결함(진동+음향)
* Paderborn(KAt): 인공+실제 손상, 실전형(라벨/용량 정리 필요)

### 8. Run-to-failure (예지보전 심화)
* NASA IMS: 시간 경과 열화 데이터 → 정상/주의/고장 단계 분류 또는 이상탐지
* XJTU-SY: 다조건 열화 데이터 → 상태분류/RUL 전단계 학습

### 9. 다른 센서 (같은 TinyML 흐름)
* AI4I 2020(UCI): 온도/토크/회전수 탭형 데이터 → 소형 MLP 고장예측
* MIMII DG / ToyADMOS2: 설비 이상음 → 1D 파형 또는 MFCC+CNN
* Kaggle Pump Sensor: 펌프 시계열 → 이상탐지/윈도우 분류



