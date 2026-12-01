# 이미지 일괄 변환기 (Image Batch Converter)

폴더 단위로 이미지를 한꺼번에 변환하는 Windows용 GUI 프로그램입니다.
아이폰 HEIC 사진을 JPG로 바꾸는 용도에 맞춰 만들었으며, 모든 처리는 PC 안에서만 이루어집니다(외부 전송 없음).

작성자: **SHINK777**

## 주요 기능
- 입력 형식: HEIC/HEIF, JPG, PNG, BMP, GIF, TIFF, WEBP
- 출력 형식: JPG, PNG, WEBP, BMP, TIFF
- 하위 폴더 포함 / 폴더 구조 유지 / HEIC만 선택 변환
- 화질 조절(50~100), 긴 변 기준 크기 줄이기
- 촬영정보(EXIF) 유지, 사진 방향 자동 보정
- 같은 이름 파일 처리: 새 이름 저장 / 건너뛰기 / 덮어쓰기
- 진행률 표시, 중지, 완료 후 결과 폴더 열기

## 실행 방법
| 파일 | 설명 |
|---|---|
| `실행.bat` | Python으로 바로 실행 (필요 라이브러리 설치 여부를 먼저 물어봄) |
| `exe_만들기.bat` | PyInstaller로 단일 exe 빌드 → `dist\ImageBatchConverter.exe` |
| `image_batch_converter.py` | 프로그램 본체 |

직접 실행:
```
pip install pillow pillow-heif
python image_batch_converter.py
```

## 라이선스
개인·사내 자유 사용.
