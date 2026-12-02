# 변경 이력

## Unreleased

- PyPI 패키지 메타데이터를 `setup.py` 한 곳에서 관리하도록 정리했습니다.
- 지원 Python 범위를 3.6~3.15로 설정했습니다.
- Python 3.6 빌드에 사용할 수 있도록 `pyproject.toml`의 setuptools 빌드 의존성을 Python 버전에 따라 나눴습니다.
- h264decoder 확장 모듈의 PyPI 배포 이름을 `WOW_H264`로 준비하고, Python import 이름 `h264decoder`는 유지했습니다.
- `WOW_H264`를 `wow_tello` 설치 의존성으로 선언했습니다.
- PyPI wheel 배포 순서와 Python별 호환성 관리 절차를 문서화했습니다.
