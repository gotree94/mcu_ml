예지보전: 모터 전류(MCSA) 고장분류, 진동+온도+전류 센서퓨전, 정상 데이터만 학습하는 이상탐지(오토인코더)

모션/IMU: 제스처·자세·낙상·HAR(가속도/자이로 1D CNN)

음향: 키워드 스팟팅(KWS), 설비 이상음 감지(MFCC/스펙트로그램 + 소형 CNN)

헬스/환경: PPG 부정맥·신호품질 판정, 가스/CO2/압력/전력 시계열 이상탐지

비전(경량): 사람/물체 유무·간단 불량검출(F411은 RAM/Flash 제한, H7/N6 권장)

시스템 확장: FFT/RMS/MFCC 전처리, int8 PTQ/QAT·성능측정, 저전력 wake-on-event, confidence/unknown/drift 처리, SD/UART 모델 교체·로깅

1. 진동 1D 윈도우 파이프라인
* CWRU Bearing (현재 archive 확장): ball 추가(normal,inner,outer,ball), DE/FE/BA 채널 비교, 고장 직경/하중별 분류. 코드 수정 최소(CWRU_MAP/--classes).
* MFPT Bearing Fault Dataset: 정상/내륜/외륜, 구조 단순. .mat/.csv를 256윈도우로 잘라 동일 학습 가능.
* MaFaulDa (Machinery Fault Database): 정상/불균형/축정렬불량/베어링 등 다중 결함(진동+음향). “설비 고장 원인 분류” 예제로 좋음.
* Paderborn (KAt) Bearing Dataset: 인공+실제 베어링 손상, 조건 다양. 실전형으로 좋지만 라벨/용량 정리 필요.

2. Run-to-failure(예지보전 심화)
* NASA IMS Bearing: 시간에 따른 열화 데이터. 윈도우를 정상/주의/고장으로 라벨링해 이상탐지/건전성 단계 분류로 확장.
* XJTU-SY Bearing: 다조건 run-to-failure. 잔여수명(RUL) 전 단계의 상태분류 예제로 적합.

3. 다른 센서로 확장(같은 TinyML 흐름)
* AI4I 2020 Predictive Maintenance (UCI): 온도·토크·회전수 등 탭형 데이터 → 소형 MLP 고장예측.
* MIMII DG / ToyADMOS2 (음향): 설비 이상음 감지(1D 파형 또는 MFCC/스펙트로그램).
* Kaggle Pump Sensor Data: 펌프 센서 시계열 이상탐지(윈도우 분류/오토인코더).

