"""YOLO와 WOW_Tello로 사람을 화면 중앙에 유지하는 비행 예제.

준비 및 실행 (인터넷이 되는 환경에서 먼저 설치):
	python -m pip install wow_tello ultralytics opencv-python
	python examples/tracking_person_with_yolo/tracking_person_with_yolo.py

처음 실행할 때 Ultralytics가 yolov8n.pt 가중치를 다운로드하므로, Tello
Wi-Fi에 연결하기 전에 인터넷에 연결해 가중치를 미리 다운로드해 두세요.
	python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
설치 후 PC를 Tello Wi-Fi에 연결합니다. OpenCV 영상 창이 표시되는 GUI
환경이 필요합니다. 영상 창에서 q 또는 Esc를 누르면 정지 후 착륙합니다.

YOLO의 person 검출 중 가장 큰 인식 박스를 대상으로 삼으므로
사람이 여러 명이면 대상이 바뀔 수 있습니다. yaw로 사람을 화면 중앙에
맞추고 pitch로 인식 박스의 상대적인 가로 폭이 목표 범위에 가깝도록 움직입니다.

!!주의!! 충돌 회피 및 실제 거리 측정 기능은 없습니다. 인식 박스 크기는 사람의
자세, 가림, 카메라와 검출 오류에 따라 변하므로 안전거리를 보장하지
못합니다. 사람과 충분히 떨어진 장애물 없는 넓은 공간, 높은 천장 및
보호망을 확보하고 조종자가 비행과 착륙을 감시하세요. 주변 환경이
불안전하면 실행하지 마세요. 통신/프로세스 장애 시 정지나 착륙 요청이
전달된다는 보장은 없습니다.
"""

import threading
import time

import cv2
import numpy as np
from ultralytics import YOLO

from wowtello.wowtello import Tello


DRONE_IP = "192.168.10.1"  # 텔로 드론의 IP 주소
MODEL_PATH = "yolov8n.pt"  # 사용할 YOLO 모델 가중치 경로
CONNECTION_TIMEOUT_SECONDS = 30  # 드론 연결을 기다릴 최대 시간(초)
VIDEO_TIMEOUT_SECONDS = 5  # 첫 카메라 프레임을 기다릴 최대 시간(초)
FRAME_STALE_SECONDS = 1.0  # 새 프레임이 없다고 판단할 시간(초)
CONTROL_STALE_SECONDS = 1.0  # 오래된 제어 명령을 정지로 바꿀 시간(초)
MIN_BATTERY_PERCENT = 40  # 이륙을 허용할 최소 배터리 잔량(%)
ASCENT_CM = 80  # 이륙 후 추가 상승 높이(cm)
CONFIDENCE = 0.5  # YOLO 사람 검출의 최소 신뢰도(0~1)

# 사람 검출 상자의 가로 폭 / 영상의 가로 폭
TARGET_WIDTH_RATIO = 0.3  # 환경에 맞게 조정할 경험적 목표값
WIDTH_DEADBAND = 0.005     # 목표 폭 근처에서 pitch 정지
YAW_DEADBAND = 0.025  # 화면 중앙으로 볼 수 있는 수평 오차 범위
MAX_YAW = 40  # yaw 조종 입력의 절댓값 상한
MAX_PITCH = 30  # pitch 조종 입력의 절댓값 상한


def wait_for_connection(tello):
	"""tello: 연결 상태를 확인할 Tello 객체."""
	deadline = time.monotonic() + CONNECTION_TIMEOUT_SECONDS  # 연결 대기 종료 시각
	while time.monotonic() < deadline:
		if tello.is_connected():
			return
		time.sleep(0.1)
	raise TimeoutError("Tello에 연결되지 않았습니다. Wi-Fi와 IP를 확인하세요.")


def calculate_control(box, frame_width, frame_height):
    """사람 상자의 가로 폭으로 pitch, 수평 위치로 yaw를 계산합니다."""
    x1, y1, x2, y2 = box

    # 화면 오른쪽에 있으면 시계 방향으로 회전합니다.
    x_error = ((x1 + x2) / 2 - frame_width / 2) / (frame_width / 2)
    yaw = 0 if abs(x_error) <= YAW_DEADBAND else round(
        max(-MAX_YAW, min(MAX_YAW, x_error * MAX_YAW))
    )

    # 거리가 멀면 전진하고, 가까우면 정지합니다.
    width_ratio = (x2 - x1) / frame_width
    pitch = MAX_PITCH
    if width_ratio >= TARGET_WIDTH_RATIO: # 너무 가까우면 pitch 0으로 설정
        pitch = 0

    return pitch, yaw


def main():
	# 모델 로딩 및 최초 추론을 비행 전에 수행합니다.
	model = YOLO(MODEL_PATH)  # 사람 검출에 사용할 YOLO 모델
	model.predict(np.zeros((480, 640, 3), dtype=np.uint8), classes=[0],
				conf=CONFIDENCE, verbose=False)
	tello = Tello(DRONE_IP)  # 연결할 드론 객체
	stream_requested = False  # 영상 스트림 종료 시도 여부
	takeoff_requested = False  # 이륙 명령을 보냈는지 나타내는 플래그

	try:
		wait_for_connection(tello)
		battery = tello.get_battery()  # 현재 배터리 잔량(%)
		print(f"현재 배터리 잔량: {battery}%")
		if battery < MIN_BATTERY_PERCENT:
			raise RuntimeError(f"배터리 부족 또는 측정 실패: {battery}%")

		# 수신 소켓을 먼저 준비하고 스트림을 켭니다.
		tello.start_to_video_stream()
		stream_requested = True
		tello.stream_on()
		
		deadline = time.monotonic() + VIDEO_TIMEOUT_SECONDS  # 첫 프레임 대기 종료 시각
		frame = tello.get_frame()  # 카메라에서 받은 첫 영상 프레임
		while frame is None and time.monotonic() < deadline:
			time.sleep(0.1)
			frame = tello.get_frame()
		if frame is None:
			raise TimeoutError("카메라 영상을 수신하지 못했습니다.")

		# 응답이 유실되더라도 이륙했을 수 있으므로 명령 전 플래그를 설정합니다.
		takeoff_requested = True
		tello.takeoff()
		tello.up(ASCENT_CM)

		last_frame = None  # 중복 영상 판별을 위한 이전 프레임
		last_new_frame_time = time.monotonic()  # 마지막으로 새 프레임을 받은 시각
		print("추적 중: 영상 창에서 q 또는 Esc를 누르면 착륙합니다.")

		while True:
			frame = tello.get_frame()  # 현재 카메라 프레임
			now = time.monotonic()  # 현재 단조 시각
			# get_frame()은 마지막 영상을 계속 반환하므로 동일한 픽셀이 오래 반복되면 영상 정지로 취급합니다.
			if frame is not None and (last_frame is None or
									not np.array_equal(frame, last_frame)):
				# 표시용 사각형을 그려도 원본 프레임 비교에 영향을 주지 않게 복사합니다.
				last_frame = frame.copy()  # 비교용으로 보관할 원본 프레임 복사본
				last_new_frame_time = now  # 마지막 새 프레임 수신 시각 갱신
				frame_height, frame_width = frame.shape[:2]  # 프레임의 세로 및 가로 크기
				result = model.predict(frame, classes=[0], conf=CONFIDENCE,
									verbose=False)[0]
				boxes = result.boxes.xyxy.cpu().numpy()  # 검출된 사람 상자 좌표 배열
				if len(boxes):
					# 가장 큰 검출 상자를 선택합니다. 사람 식별/재식별은 아닙니다.
					box = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))  # 가장 큰 사람 상자
					pitch, yaw = calculate_control(box, frame_width, frame_height)  # 계산된 전후/회전 입력
					x1, y1, x2, y2 = map(int, box)  # 화면에 그릴 정수 좌표
					cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
				else:
					pitch, yaw = 0, 0  # 대상이 없으면 이동하지 않음

				tello.rc(0, pitch, 0, yaw)
				cv2.imshow("WOW Tello YOLO", frame)
			elif now - last_new_frame_time > FRAME_STALE_SECONDS:
				raise TimeoutError("카메라 영상이 갱신되지 않아 비행을 종료합니다.")

			if cv2.waitKey(1) & 0xFF in (ord("q"), 27):  # q 또는 Esc 입력 여부
				break
			time.sleep(0.01)

	finally:
		# 어떤 단계에서 실패해도 가능한 범위에서 정지, 착륙, 스트림 종료를
		# 차례로 시도합니다. 통신이 끊겼다면 조종자가 직접 대응해야 합니다.
		try:
			if takeoff_requested:
				tello.land()
		finally:
			try:
				if stream_requested:
					tello.stream_off()
			finally:
				cv2.destroyAllWindows()

if __name__ == "__main__":
	main()
