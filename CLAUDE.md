# CLAUDE.md

이 파일은 이 리포에서 작업하는 Claude Code가 가장 먼저 읽는 안내서다.
현재 작업 주제는 **LIMO 트랙 주행**이다. 참고 자료와 접근 방법 조언은 [`docs/limo-track-driving.md`](docs/limo-track-driving.md)에 있다. 트랙 주행 작업을 시작하기 전에 읽는다.

## 1. 지금 하는 일

- LIMO가 **바닥의 트랙 선만 따라** 주행한다. 표지판 같은 다른 인식 대상은 없다.
- 주행 중 **트랙 안에 객체가 감지되면 정지**하고, 객체가 사라지면 다시 주행한다.
- 로봇의 실제 환경(ROS 버전, 토픽, 이미 설치된 패키지, 센서)은 이 리포 문서에 적혀 있지 않다. **추측하지 말고 사람에게 확인한다.**

## 2. 문서 우선순위

1. 사람이 대화에서 직접 지시한 내용
2. `docs/limo-track-driving.md` (참고 자료, 권장 접근 방법, 주의점)
3. `CONVENTIONS.md`, `COMMIT_RULES.md` (네이밍·Git 규칙, 팀 합의)
4. `docs/*.docx` 계획안·시나리오 명세 (전체 프로젝트 설계. 이번 작업과 겹치는 부분만 따른다)
5. `README.md`

문서끼리 어긋나면 **스스로 정하지 말고 사람에게 묻는다.**
docx는 바이너리라 직접 읽히지 않는다. 텍스트가 필요하면 `pandoc docs/<파일>.docx -t plain`을 쓰거나 python `zipfile`로 `word/document.xml`을 읽는다.

## 3. 반드시 지킬 안전 규칙 (사람 검토 없이 변경 금지)

- **정지가 항상 최우선이다.** `/cmd_vel`을 만드는 곳에서는 주행 명령을 계산한 뒤, 정지 조건이면 마지막에 0으로 덮어쓴다.
- **시작 상태는 정지다.** 노드가 뜨자마자 차가 움직이면 안 된다.
- **입력이 끊기면 멈춘다(워치독).** 트랙 결과·객체 검출·LiDAR 중 필요한 입력이 정해진 시간 동안 안 오면 속도 0을 낸다.
- `/cmd_vel`을 발행하는 노드는 **하나만** 둔다.
- 다음은 사람의 명시적 승인 없이 바꾸지 않는다.
  - 정지 판정 로직
  - 정지 우선순위
  - 워치독 시간
  - 기본 속도 상한
  - 객체 정지 영역 기준
- 실차 주행 명령(`ros2 launch`로 실제 모터를 돌리는 것)은 Claude Code가 직접 실행하지 않는다. 실행 방법만 안내하고, 실행과 관찰은 사람이 한다.

## 4. 리포 규칙 요약

전문은 `COMMIT_RULES.md`, `CONVENTIONS.md`를 본다.

- `main`, `dev`에 직접 커밋·푸시 금지. `dev`에서 `feature/<GitHub아이디>-<기능>` 브랜치를 따서 작업하고, PR의 base는 `dev`로 한다.
- 커밋 메시지는 `<type>(<scope>): <한글 subject>` 형식이고 마침표를 붙이지 않는다.
  - type: `feat|fix|docs|test|refactor|chore`
  - 예: `feat(line): TensorRT 트랙 추종 노드 추가`
- PR 하나에는 기능 하나만 담는다.
- 새 ROS 패키지 이름은 `glr_` 접두로 짓는다. `limo_` 접두는 AgileX 공식 패키지와 겹쳐 금지다.
- 노드·토픽·파라미터는 `snake_case`, 클래스는 `PascalCase`로 쓰고, 이름에 한글을 넣지 않는다. 한글은 주석·문서에만 쓴다.
- 파라미터 이름에는 단위를 넣는다. 예: `base_speed_mps`, `line_timeout_sec`.
- **경로·IP·임계값 하드코딩 금지.** 전부 launch 파라미터나 yaml로 뺀다. 실물과 시뮬레이션 값은 `real.yaml`, `sim.yaml`로 나눈다.
- 다음은 커밋하지 않는다(`.gitignore` 참고).
  - 학습 데이터, `*.pt`, `*.engine`, `*.onnx`, `*.h5`
  - rosbag(`*.db3`, `*.mcap`)
  - `build/`, `install/`, `log/`
- 리포 최상위에 새 폴더를 만들지 않는다. ROS 코드는 `ros/`, 문서는 `docs/`, 시험 스크립트는 `scenarios/`에 둔다.

## 5. 검사 명령

`make check`는 계획에만 있고 아직 없다. 지금 쓸 수 있는 검사는 다음과 같다.

```bash
# 손동작 라이브러리 단위 테스트 (gesture/ 를 건드렸을 때)
cd gesture && python -m pytest -q tests

# ROS 패키지 빌드 (ROS 2가 설치된 PC 또는 LIMO에서)
cd ros && colcon build --symlink-install --packages-select <패키지> && source install/setup.bash

# 실행 중인 시스템 확인 (사람이 띄운 뒤)
ros2 topic list
ros2 topic hz <토픽>
ros2 topic echo <토픽> --once
ros2 node info <노드>
```

- 새 Python 노드에는 하드웨어 없이 도는 단위 테스트(pytest)를 함께 만든다. 예: 트랙 안 판정 함수, 히스테리시스, 워치독.
- 로직은 ROS와 분리된 순수 함수·클래스로 두고 노드는 얇게 감싸야 테스트할 수 있다.

## 6. 작업 방식

- 작게 나눠 단계적으로 진행한다(참고 노트 4.2절). 단계마다 사람이 동작을 확인한 뒤 다음으로 넘어간다.
- 수정 후에는 관련 테스트·빌드를 돌린다. **같은 기준이 3번 연속 실패하면 멈추고** 사람에게 상황과 가설을 보고한다.
- LIMO에서만 확인할 수 있는 것은 "사람이 실행할 명령"과 "확인할 값"을 구체적으로 적어 넘긴다. 확인할 값은 토픽, 기대 값, 정상과 비정상의 예를 담는다.
- 모르는 것(예: 로봇에 있는 노드의 동작, ROS 배포판, 카메라 해상도)은 추측해서 코드에 박지 않는다. 먼저 사람에게 확인 명령을 요청한다.
