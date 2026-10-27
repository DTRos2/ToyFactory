# gesture-logistics-robot

손동작으로 제어하는 물류 로봇 (AgileX LIMO) - MediaPipe, ROS, Unity 시뮬레이션

## 폴더 구조

```
gesture-logistics-robot/
├── README.md
├── .gitignore
├── Makefile                      # make check (정적 분석 + 테스트 + 시나리오 판정), make analyze        [예정]
│
├── gesture/                      # 손동작 인식 (PC 3) - MediaPipe + 랜덤 포레스트                     [진행 중]
│   ├── collect_data.py           #   1단계: 손동작 데이터 수집
│   ├── train_model.py            #   2단계: 분류기 학습 (회차 단위 교차 검증)
│   ├── realtime_test.py          #   3단계: 실시간 확인
│   ├── requirements.txt
│   ├── hand_gesture/             #   패키지 (ROS 노드에서 그대로 import)
│   │   ├── config.py             #     설정값
│   │   ├── labels.py             #     손동작 라벨, 상태 머신 명령
│   │   ├── camera.py             #     웹캠 입력, 재연결
│   │   ├── detector.py           #     MediaPipe 손 랜드마크 검출
│   │   ├── filters.py            #     One Euro 필터 (떨림 제거)
│   │   ├── features.py           #     특징값 (손바닥 좌표계, 관절 각도)
│   │   ├── classifier.py         #     랜덤 포레스트 학습·저장·예측
│   │   ├── confirm.py            #     10프레임 다수결 확정
│   │   ├── pipeline.py           #     프레임 → 명령 전체 과정
│   │   ├── dataset.py            #     수집 데이터 CSV
│   │   ├── collection.py         #     수집 진행 상태
│   │   ├── evaluation.py         #     교차 검증, 하이퍼파라미터 탐색
│   │   ├── visualize.py          #     화면 표시
│   │   ├── errors.py             #     예외
│   │   └── cli.py                #     실행 스크립트 공통
│   ├── tests/                    #   단위 테스트 (웹캠 없이 실행)
│   ├── data/                     #   수집 데이터 (git 제외)
│   └── models/                   #   MediaPipe 모델, 학습한 분류기 (git 제외)
│
├── ros/                          # ROS 패키지 (PC 2, PC 3, LIMO)                                     [예정]
│   ├── glr_msgs/                 #   커스텀 메시지·서비스
│   │   ├── msg/                  #     HandAction, CargoEvent, LineError, StationMarker, Detection(Array),
│   │   │                         #     Obstacle(Array), StateEvent, RobotStatus, PerceptionStats, ArmCommand,
│   │   │                         #     ArmStatus, VoiceEvent, SafetyGateStatus, ConveyorCommand, ConveyorStatus
│   │   └── srv/                  #     Unity 시뮬레이션 제어 (SimReset, SetLimoPose, SpawnObject, RemoveObject,
│   │                             #     SetLight, SetLineVisible, MoveMarker, SetItem)
│   ├── glr_bringup/              #   실행 파일과 설정 (코드 없음)
│   │   ├── launch/               #     limo / pc2 / pc3 / sim .launch.py
│   │   └── config/               #     sim.yaml, real.yaml, zones.yaml, layout.yaml (Unity도 읽음)
│   ├── glr_state_machine/        #   두뇌 (C++) - 상태 전이, 우선순위, 음성 안내 반복 제한
│   │   ├── include/ src/ config/ test/
│   ├── glr_drive_control/        #   주행 제어 라이브러리 (C++, 노드 없음) - PID, 속도 프로파일, 서행 구역
│   ├── glr_line_tracer/          #   라인 검출 (C++ component) - 압축 영상 디코드, error·found·fail_ratio
│   ├── glr_station/              #   ArUco 인식 (C++ component) - 탐색/추적 모드, x·y·yaw 추정, 카메라 캘리브레이션
│   ├── glr_lidar/                #   라이다 경로 검사, YOLO + 라이다 결합 (C++)
│   ├── glr_safety_gate/          #   LIMO 안전 관문 (C++) - 워치독 0.3초, 근접 정지, 속도를 줄이기만 함
│   ├── glr_arm/                  #   로봇팔 적재 (C++) - MoveIt / RL(ONNX Runtime) 방식 선택, 집기·놓기, A↔B 왕복
│   │   └── models/               #     reach_policy.onnx (ML-Agents 학습 결과)
│   ├── glr_conveyor/             #   컨베이어 (C++, Unity 전용) - 실물용 fake_item_ready 포함
│   ├── glr_gesture/              #   손동작·하역 노드 (Python) - gesture/ 패키지를 감싸 /hand_action 발행
│   │   └── glr_gesture/          #     gesture_node.py, cargo_tracker.py, stats.py
│   ├── glr_yolo/                 #   안전 인식 (Python) - 사람·장애물·정지 표지판, 경로 영역 판정
│   │   └── models/               #     가중치 (git 제외)
│   └── glr_voice/                #   음성 안내 (C++) - 이벤트별 WAV를 aplay로 재생, TTS로 WAV 미리 생성
│
├── unity/                        # Unity 6.6 시뮬레이션 (PC 1)                                       [예정]
│   ├── Assets/
│   │   ├── Scripts/              #   LIMO 주행, 카메라 발행, 로봇팔 구동, 시뮬레이션 제어 서비스 (C#)
│   │   ├── Scenes/               #   주행 맵, 강화학습 전용 장면
│   │   └── URDF/                 #   LIMO, 로봇팔 URDF
│   └── ml-agents/                #   로봇팔 손 뻗기 강화학습 설정 (PPO), 학습 결과 ONNX
│
├── scenarios/                    # 자동 회귀 테스트                                                  [예정]
│   ├── run_scenario.py           #   시나리오 실행 + rosbag 기록
│   ├── evaluate.py               #   정지 지연, 위치 오차, 완주 여부 판정
│   └── fake_publishers/          #   /hand_action, /cargo_event 가짜 퍼블리셔
│
├── analysis/                     # 실패 원인 분석 (rosbag 요약 + 로컬 LLM)                           [예정]
│   ├── bag_reader.py             #   rosbag → 표
│   ├── summarize.py              #   표 → 요약 JSON
│   ├── prompt.py                 #   요약 + 프롬프트 템플릿
│   ├── llm_client.py             #   Ollama 호출
│   ├── validate.py               #   LLM 응답 근거 검사
│   ├── report.py                 #   analysis.json, analysis.md 저장
│   └── prompts/                  #   프롬프트 템플릿 (cause.md)
│
└── docs/                         # 계획안, 시스템 구조도, 클래스·시퀀스 다이어그램                   [예정]
```

## PC 구성

| PC | 역할 | 실행하는 것 |
| --- | --- | --- |
| PC 1 | 시뮬레이션·학습·분석 | Unity, ML-Agents, Ollama |
| PC 2 | ROS 제어 | 상태 머신, 라인·마커 인식, MoveIt, rosbag, 시나리오 판정 |
| PC 3 | 인식 | 손동작(`gesture/`), YOLO, 웹캠 |

## 손동작

| 손동작 | 명령 |
| --- | --- |
| 손가락 1~3개 | 목적지 선택 |
| 손 펴기 | 출발 |
| 주먹 | 정지 |

손동작 인식 실행 방법은 [`gesture/README.md`](gesture/README.md)를 참고하세요.
