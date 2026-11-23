# ros/manipulator — FR5 실물 매니퓰레이터 전용 폴더

실물 FR5(Fairino) 로봇과 통신·측정하는 도구를 모아 두는 곳이다. **로봇과 통신하는 코드는 모두 C++로 작성한다.**
시뮬레이션은 `ros/sim/fr5_mujoco/`, ROS 패키지(`glr_arm` 등)는 `ros/src/`에 있고, 이 폴더는 그 사이의 **실물 연결·시험용**이다.

## 연결 정보

| 항목 | 값 |
|---|---|
| 로봇 컨트롤러 IP | 소스에 쓰지 않고 `--ip` 또는 환경 변수 `FR5_IP`로 받는다 (현재 장비는 `192.168.57.2`) |
| 이 PC 유선 포트 | `192.168.57.78/24` (공유기에 로봇 LAN 선 연결) |
| 컨트롤러 | FR5-V1-002(V6.0), 소프트웨어 v3.9.7 |
| SDK | Fairino C++ SDK `libfairino` 2.3.7 (`include/`와 `lib/`가 든 폴더) |

**로봇에는 한 명만 접속할 수 있다.** 팀원이 접속해 있으면 핑은 되지만 상태 수신 포트(20005)가 막혀 연결이 실패한다. 실행 전에 팀 채널에서 확인한다.

## 도구

| 실행 파일 | 하는 일 | 로봇이 움직이나 |
|---|---|---|
| `connect_test` | SDK·컨트롤러 버전, 관절 각도, 손끝 위치 읽기 | 아니오 (읽기 전용) |
| `state_monitor` | 통신·상태·비상정지·에러·관절·손끝·DI/DO를 N회 읽기 | 아니오 (읽기 전용, DO도 안 바꿈) |

`src/fr5_conn.hpp`는 연결·인자 처리 공통 코드다.

## 빌드와 실행

SDK는 저장소에 넣지 않는다(개인 폴더에 설치). `FAIRINO_SDK_DIR`로 `libfairino` 폴더를 알려 준다.

```bash
cd ros/manipulator
cmake -S . -B build -DFAIRINO_SDK_DIR=~/fairino_course/ros2_ws/src/frcobot_ros2/fairino_hardware_v3_9_7/libfairino
cmake --build build

export FR5_IP=192.168.57.2        # 또는 실행할 때마다 --ip 로 지정
./build/connect_test
./build/state_monitor --count 5 --interval 1.0
```

SDK 폴더의 `libfairino.so`, `libfairino.so.2`가 심볼릭 링크가 아니라 글자만 든 파일이면 링크 오류가 난다. CMake가 실제 라이브러리(`libfairino.so.X.Y.Z`)를 찾아 `build/sdklib/`에 링크를 새로 만들어 쓰므로 SDK 폴더는 고치지 않아도 된다.

## Unity에서 실물 관절 움직임 보기

FR5에 접속할 수 있는 ROS 2 PC에서 위 SDK 경로를 사용해 ROS 브리지를 빌드한다.

```bash
source /opt/ros/humble/setup.bash
cmake -S . -B build -DBUILD_FR5_ROS_BRIDGE=ON -DFAIRINO_SDK_DIR=~/fairino_course/ros2_ws/src/frcobot_ros2/fairino_hardware_v3_9_7/libfairino
cmake --build build --target fr5_joint_state_publisher
./build/fr5_joint_state_publisher --ip 192.168.57.2
```

브리지는 실물 관절 각도를 읽어 `/fr5/joint_states`에 `sensor_msgs/msg/JointState`로 발행한다. 관절 이름은 Unity URDF와 같은 `j1`~`j6`이고 위치 단위는 라디안이다.

`SampleScene`의 `fr5v6`는 Unity가 연결한 ROS-TCP-Endpoint를 통해 이 토픽을 구독한다. 엔드포인트를 LIMO에서 실행하고 브리지를 별도 PC에서 실행한다면 양쪽이 같은 ROS 도메인에 있고 `ROS_LOCALHOST_ONLY`가 0이거나 설정되지 않아야 한다. ROS에서 `ros2 topic echo /fr5/joint_states --once`로 발행을 확인하고, Unity Play 모드에서 `FR5: first joint state received` 로그를 확인한다.

## 규칙

- 로봇과 통신하는 코드는 C++로 쓴다 (Python 금지).
- 이동·출력 명령(MoveJ, MoveL, ServoJ, SetDO 등)을 보내는 도구는 파일 이름 앞에 `move_`를 붙이고, 파일 맨 위에 어떤 명령을 보내는지 적는다.
- 읽기 전용 도구에는 이동·출력 명령을 넣지 않는다.
