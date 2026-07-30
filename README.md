# KBO Cardnews AI Agent — LOCAL IMAGE 

처리 흐름:

```text
KBO 결과 수집
→ 로컬 파일의 이미지를 이용하여 선수·구장·조명 배경 생성 (각 폴더에 이미지들은 랜덤 선택)
→ Python이 날짜·팀명·점수·취소 문구를 정확하게 합성
→ 1080×1920 PNG 저장
```

## 1. 설치

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## 2. 실행

### 화면으로 생성하기 (권장)

`run_app.bat` 파일을 더블클릭하거나 아래 명령을 실행합니다.

```powershell
python app.py
```

화면에서 결과 날짜를 입력해 이미지를 생성할 수 있습니다. 팀별 카드 배경, 전체 배경, 취소 배경과 팀 로고도 화면에서 추가할 수 있습니다.

팀 로고는 각 팀 폴더의 `rogo.png`로 저장되며, 카드 배경 선택 대상에서는 자동으로 제외됩니다.

### 명령어로 생성하기

```powershell
# 샘플 경기 데이터 + Gemini 이미지 생성 + 최종 합성
python app.py build --input data/manual.json

# 당일 KBO 결과 자동 수집
python app.py build

# 특정 날짜의 KBO 결과 수집
python app.py build --date 2026-07-29

# API 호출 없이 프롬프트 확인
python app.py prompt --input data/manual.json

# 기존 배경 이미지에 정확한 경기 정보만 다시 합성
python app.py compose --input data/manual.json --background assets/background.png
```

## 3. 결과 파일

```text
output/20260722/
├── result.json
├── prompt.txt
├── ai-background.png
└── KBO_RESULT_20260722.png
```

## 4. KBO 수집 관련

KBO 공식 공개 JSON API가 아니라 웹페이지 HTML을 읽는 방식입니다. 사이트 구조가 변경되면 `src/kbo_cardnews/collectors/kbo_html.py` 선택자를 수정해야 할 수 있습니다.


## 5. 배경 이미지 폴더 구조 (`assets/backgrounds/`)

기존 무작위 단일 폴더 방식에서 **전체 배경**, **경기 취소**, **승리팀별** 세분화된 폴더 구조로 변경되었습니다.

```text
assets/
└── backgrounds/
    ├── fullbackground/   # [전체 바탕] 메인 카드뉴스 1080x1920 바탕 이미지
    ├── cancel/           # [경기 취소] 우천/경기 취소 시 카드 영역 이미지
    ├── KIA/              # [승리팀] KIA 승리 시 카드 영역 이미지
    ├── 삼성/              # [승리팀] 삼성 승리 시 카드 영역 이미지
    ├── LG/               # [승리팀] LG 승리 시 카드 영역 이미지
    ├── 두산/             # [승리팀] 두산 승리 시 카드 영역 이미지
    ├── KT/               # [승리팀] KT 승리 시 카드 영역 이미지
    ├── SSG/              # [승리팀] SSG 승리 시 카드 영역 이미지
    ├── 롯데/              # [승리팀] 롯데 승리 시 카드 영역 이미지
    ├── 한화/              # [승리팀] 한화 승리 시 카드 영역 이미지
    ├── NC/               # [승리팀] NC 승리 시 카드 영역 이미지
    ├── 키움/              # [승리팀] 키움 승리 시 카드 영역 이미지
    └── default/          # [백업] 이미지가 없거나 매칭 실패 시 기본 이미지   
```


### 권장 이미지 규격 가이드 

| 구분 | 추천 해상도 | 비율|
|----|----|---------|
|메인 전체 배경| 1080 × 1920 px |9 : 16 |
|각 경기 카드 배경 (승리팀 / cancel)|900 × 240 px|약 15 : 4 (가로형)|

*Tip: 각 경기 카드 배경 이미지는 16:9 또는 가로로 길쭉한 횡단형 이미지를 넣어주시면 왜곡 없이 가장 예쁘게 잘려 들어갑니다.

## 6. Windows 작업 스케줄러

자동 생성은 GUI가 아닌 기존 명령어 경로를 사용합니다. 작업 스케줄러에서 **프로그램/스크립트**를 `scripts\run_daily.bat`으로 지정하고, 원하는 실행 시간을 등록하면 됩니다.

배치 파일은 프로젝트의 가상환경이 있으면 해당 Python을 사용하고, 없으면 시스템 Python으로 `python app.py build`를 실행합니다. 경기 종료 이후 시간으로 등록하는 것을 권장합니다.

## 7. EXE 및 배포 ZIP 만들기

Windows에서 `scripts\build_exe.bat`를 실행하면 필요한 빌드 도구를 설치하고, EXE와 배포용 ZIP을 한 번에 만듭니다.

```text
dist/
├── KBO-CardNews/       # EXE 실행 폴더
│   ├── KBO-CardNews.exe
│   ├── assets/         # 사용자가 추가·교체할 배경과 로고
│   ├── config.yaml
│   └── run_daily.bat   # 작업 스케줄러용
└── KBO-CardNews.zip    # 다른 사용자에게 전달할 파일
```

다른 사용자는 ZIP을 풀고 `KBO-CardNews.exe`를 실행하면 됩니다. Python 설치는 필요하지 않습니다. 자동 실행은 압축을 푼 폴더의 `run_daily.bat`를 Windows 작업 스케줄러에 등록하면 됩니다.

## 8. AI 유료 API 사용시 

Google AI Studio에서 API 키를 발급한 뒤 `.env`에 입력합니다.

```env
GEMINI_API_KEY=발급받은_API_KEY
```

config.yaml 파일에서 아래 부분 활성화
```yaml
image:
  provider: gemini
  # AI Studio에서 현재 사용 가능한 이미지 생성 모델로 변경 가능
  model: gemini-2.5-flash-image
  aspect_ratio: "9:16"
  image_size: "2K"
```
