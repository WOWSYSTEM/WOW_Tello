"""Tello 카메라 영상을 OpenCV 창에 표시하는 예제입니다."""

import time

import cv2

from wowtello.wowtello import Tello


DRONE_IP = "192.168.10.1"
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
    stream_on_requested = False

    try:
        wait_for_connection(tello)

        # 스트림을 켜기 전에 영상 수신 소켓을 준비합니다.
        tello.start_to_video_stream()
        stream_on_requested = True
        tello.stream_on()

        print("영상을 표시합니다. q 또는 Esc를 누르면 종료합니다.")
        while True:
            frame = tello.get_frame()
            if frame is not None:
                # get_frame()은 cv2.imshow()에 사용할 BGR 프레임을 반환합니다.
                cv2.imshow("WOW Tello Video", frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
    finally:
        try:
            if stream_on_requested and tello.is_connected():
                tello.stream_off()
        finally:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
