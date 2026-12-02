"""기본 Tello 비행 동작을 짧게 확인하는 예제입니다.

각 이동은 지정한 거리(cm)만큼 움직입니다. 장애물이 없는 넓은 공간에서
실행하고, 주변 사람과 충분한 거리를 두세요.
"""

import time

from wowtello.wowtello import Tello


DRONE_IP = "192.168.10.1"
MOVE_DISTANCE_CM = 30
CONNECTION_TIMEOUT_SECONDS = 30


def wait_for_connection(tello):
    deadline = time.monotonic() + CONNECTION_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if tello.is_connected():
            return
        time.sleep(0.1)

    raise TimeoutError("Tello에 연결되지 않았습니다. Wi-Fi와 드론 IP를 확인하세요.")


def main():
    tello = Tello(DRONE_IP)

    try:
        wait_for_connection(tello)
        print("Tello 연결 완료")

        print("이륙합니다.")
        tello.takeoff()
        time.sleep(1)

        print("상승합니다.")
        tello.up(MOVE_DISTANCE_CM)

        print("하강합니다.")
        tello.down(MOVE_DISTANCE_CM)

        print("전진합니다.")
        tello.forward(MOVE_DISTANCE_CM)

        print("후진합니다.")
        tello.back(MOVE_DISTANCE_CM)
    finally:
        # 비행 중 예외가 발생해도 연결이 유지되어 있으면 착륙을 요청합니다.
        if tello.is_connected():
            print("착륙합니다.")
            tello.land()

    print("기본 비행 테스트가 끝났습니다.")


if __name__ == "__main__":
    main()
