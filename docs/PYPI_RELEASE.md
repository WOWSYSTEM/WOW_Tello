# PyPI 배포 및 Python별 wheel 관리

## 배포 구조

`wow_tello`는 순수 Python 패키지이므로 Python 버전마다 별도의 wheel을 만들 필요가 없습니다. `wow_tello` wheel은 `py3-none-any` 형식으로 배포하고, C++ 확장 모듈은 `WOW_H264`라는 별도 배포물로 Python 및 플랫폼별 wheel을 배포합니다. 이 배포물이 제공하는 Python import 모듈 이름은 계속 `h264decoder`입니다.

`WOW_H264`는 별도 PyPI 프로젝트로 먼저 배포합니다. h264decoder wheel을 `wow_tello` 패키지 안에 넣어도 pip가 내부 wheel을 자동 설치하지 않으므로, 두 배포물을 각각 업로드해야 합니다. `wow_tello`의 메타데이터는 `WOW_H264` 의존성을 선언하며, pip가 현재 환경에 맞는 wheel을 선택합니다. PyPI는 이름을 정규화하므로 `WOW_H264`와 `wow-h264`는 같은 프로젝트 이름으로 취급됩니다.

기존 h264decoder 소스 프로젝트의 `setup.py`에서 distribution 이름을 `WOW_H264`로 지정해 빌드합니다. 확장 모듈 이름 `h264decoder`는 유지해야 코드의 `import h264decoder`가 동작합니다. PyPI 프로젝트는 해당 이름으로 첫 배포 파일을 업로드할 때 만들어집니다.

## 현재 지원 범위

`setup.py`의 `python_requires`는 `>=3.6,<3.16`이고, classifiers에는 Python 3.6~3.15를 등록했습니다. 실제 사용을 위해서는 대상 Python 버전과 Windows x64에 맞는 h264decoder wheel이 각각 필요합니다.

현재 빌드 로그에서 사용한 pybind11 3.0.1은 Python 3.8 이상을 요구합니다. 따라서 그 빌드 구성을 그대로 쓰면 Python 3.6·3.7 wheel을 만들 수 없습니다. 해당 버전에서는 호환되는 pybind11을 사용해야 하며, Python 3.15도 pybind11, FFmpeg 및 컴파일러 조합이 지원되는지 확인해야 합니다. 메타데이터만 넓혀서는 확장 모듈이 호환되는 것은 아닙니다.

Windows x64용 `WOW_H264` wheel은 아래 CPython ABI별로 준비합니다.

| Python | wheel tag 예시 |
| --- | --- |
| 3.6 | `cp36-cp36m-win_amd64` |
| 3.7 | `cp37-cp37m-win_amd64` |
| 3.8 | `cp38-cp38-win_amd64` |
| 3.9 | `cp39-cp39-win_amd64` |
| 3.10 | `cp310-cp310-win_amd64` |
| 3.11 | `cp311-cp311-win_amd64` |
| 3.12 | `cp312-cp312-win_amd64` |
| 3.13 | `cp313-cp313-win_amd64` |
| 3.14 | `cp314-cp314-win_amd64` |
| 3.15 | `cp315-cp315-win_amd64` |

예를 들어 distribution 이름이 `WOW_H264`, 버전이 `0.1.0`인 Python 3.10 wheel의 파일명은 `wow_h264-0.1.0-cp310-cp310-win_amd64.whl` 형태입니다.

wheel 파일의 이름과 태그가 실제로 빌드한 Python ABI 및 아키텍처와 일치해야 합니다. distribution 이름은 `WOW_H264`로 시작하지만 wheel 내부의 확장 모듈은 `h264decoder`로 남겨야 합니다. 기존 h264decoder 소스의 `setup.py`에서 distribution `name`을 `WOW_H264`로 설정하고, `CMakeExtension("h264decoder")`는 바꾸지 않습니다. Python 지원 범위를 추가하거나 바꿀 때는 이 저장소의 [setup.py](../setup.py)에 있는 `python_requires`와 classifiers를 함께 수정하고 해당 버전용 `WOW_H264` wheel도 준비합니다. `pyproject.toml`은 Python 3.6에서 사용할 수 있는 setuptools 버전을 선택하도록 빌드 의존성을 설정합니다.

## 업로드 순서

1. h264decoder 소스의 `setup.py`에 PyPI distribution 이름 `WOW_H264`, 릴리스 버전, `python_requires`를 설정합니다. `CMakeExtension("h264decoder")` 이름은 유지합니다.
2. Conda 환경을 Python 3.6~3.15의 각 minor 버전으로 만들고, 호환되는 빌드 도구로 Windows x64 wheel을 각각 빌드합니다.
3. 해당 버전별 `WOW_H264` wheel을 `WOW_H264` PyPI 프로젝트의 동일한 릴리스에 업로드합니다. 각 wheel의 ABI tag가 다르므로 같은 릴리스 버전에 여러 wheel을 올릴 수 있습니다.
4. 이 저장소에서 `wow_tello`의 wheel과 source distribution을 한 번 빌드합니다. 이 패키지는 순수 Python이므로 Python별로 따로 빌드하지 않습니다.

   ```powershell
   python -m pip install --upgrade build twine
   python -m build --outdir dist/wow_tello-release
   ```

5. `WOW_H264` 배포가 완료된 뒤 `wow_tello` 배포물을 PyPI에 업로드합니다.

   ```powershell
   python -m twine upload dist/wow_tello-release/*
   ```

6. 깨끗한 환경에서 `pip install wow_tello`를 실행해 `WOW_H264`가 함께 설치되고 `import h264decoder`가 동작하는지 확인합니다.

`WOW_H264` wheel이 PyPI에 올라오기 전에 `wow_tello`를 업로드하면 새 환경에서 의존성을 설치할 수 없습니다. 배포 전 두 프로젝트의 버전과 지원 Python 범위를 맞춰 확인합니다.

이미 PyPI에 업로드한 `wow_tello` 버전은 다시 업로드할 수 없으므로, 배포 전에 `setup.py`의 `version` 값을 새 버전으로 올립니다.
