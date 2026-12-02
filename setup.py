from pathlib import Path
from setuptools import find_packages, setup


README = Path(__file__).parent / "README.md"

setup(
    name="wow_tello",
    version="2.0.1",
    description="WOW Tello library",
    long_description=README.read_text(encoding="utf-8"),
    long_description_content_type="text/markdown",
    author="wowsystem, nobu",
    author_email="contact@wowsystem.co.kr",
    url="https://github.com/WOWSYSTEM/",
    install_requires=["WOW_H264", "opencv-python"],
    packages=find_packages(include=["wowtello*"]),
    keywords=["wowsystem", "Drone", "Tello", "Tello Edu", "Tello TT", "DJI"],
    python_requires=">=3.8,<3.16",
    zip_safe=False,
    classifiers=[
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Programming Language :: Python :: 3.15",
    ],
)
