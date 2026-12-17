# 나만의 용돈 기입장

HTML로 제공된 **내 용돈 기입장**을 바탕으로, 핵심 가계부 기능을 Python 명령줄(CLI) 프로그램으로 구현한 프로젝트입니다.

## 1. 프로젝트 소개

용돈을 받은 내역(수입)과 사용한 내역(지출)을 기록하고, 월별 합계와 예산 잔액을 확인하는 프로그램입니다. 데이터는 실행 파일과 같은 폴더의 `allowance_data.json`에 저장되어 다음 실행에도 유지됩니다.

## 2. 주요 기능

- 수입·지출 기록 추가 (날짜, 금액, 분류, 메모)
- 날짜·유형·키워드 기준 거래 내역 조회
- 월별 수입 합계, 지출 합계, 차액 확인
- 월 예산 설정 및 남은 예산·사용률 계산
- 분류별 지출 합계 확인
- JSON·CSV 파일 내보내기 및 가져오기
- Python 표준 라이브러리만 사용하여 별도 패키지 설치 불필요

## 3. 개발 환경

- Python 3.9 이상 권장
- Windows 10/11, macOS, Linux
- 외부 라이브러리 설치 불필요

## 4. 실행 방법

### ① 파일 준비

GitHub 저장소에 `README.md`와 `allowance_tracker.py`를 업로드합니다.

### ② 터미널 열기

저장소 폴더에서 터미널(Windows PowerShell 또는 명령 프롬프트)을 엽니다.

### ③ 도움말 확인

```bash
python allowance_tracker.py --help
```

Windows에서 `python` 명령이 작동하지 않으면 다음 명령을 사용해 보세요.

```bash
py allowance_tracker.py --help
```

## 5. 사용 예시

### 수입 기록

```bash
python allowance_tracker.py add --type income --amount 50000 --category 용돈 --memo 부모님 용돈
```

### 지출 기록

```bash
python allowance_tracker.py add --type expense --amount 4500 --category 간식 --memo 편의점 간식
```

### 이번 달 내역 조회

```bash
python allowance_tracker.py list
```

### 특정 월 내역 조회

```bash
python allowance_tracker.py list --month 2026-12
```

### 지출 내역만 조회

```bash
python allowance_tracker.py list --type expense
```

### 키워드 검색

```bash
python allowance_tracker.py list --keyword 간식
```

### 월별 통계 확인

```bash
python allowance_tracker.py summary --month 2026-12
```

월을 생략하면 현재 월을 기준으로 요약합니다.

### 월 예산 설정

```bash
python allowance_tracker.py budget --month 2026-12 --amount 200000
```

### JSON 백업

```bash
python allowance_tracker.py export --format json --output backup.json
```

### CSV 백업

```bash
python allowance_tracker.py export --format csv --output backup.csv
```

### 백업 파일 가져오기

```bash
python allowance_tracker.py import --file backup.json
```

기존 거래 내역을 비우고 가져오려면 `--replace`를 추가합니다.

```bash
python allowance_tracker.py import --file backup.csv --replace
```

## 6. 데이터 저장 구조

프로그램이 처음 실행되면 `allowance_data.json` 파일이 자동 생성됩니다.

```json
{
  "transactions": [
    {
      "id": "고유번호",
      "date": "2026-12-08",
      "type": "expense",
      "category": "간식",
      "amount": 4500,
      "memo": "편의점 간식"
    }
  ],
  "monthly_budgets": {
    "2026-12": 200000
  },
  "categories": {
    "expense": ["간식", "교통", "문구", "놀이", "저축"],
    "income": ["용돈"]
  }
}
```

실제 저장 파일은 사용자가 프로그램을 실행하면서 입력한 데이터로 생성됩니다. `allowance_data.json`에는 개인 소비 내역이 포함될 수 있으므로 공개 저장소에 올릴 때는 주의하세요.

## 7. 프로젝트 파일

| 파일 | 설명 |
|---|---|
| `README.md` | 프로젝트 소개 및 실행 안내 |
| `allowance_tracker.py` | 용돈 기입장 Python 프로그램 |
| `allowance_data.json` | 실행 시 자동 생성되는 개인 데이터 파일 |

## 8. 학습한 내용

- 함수와 조건문을 이용한 기능 분리
- 리스트와 딕셔너리를 활용한 거래 데이터 관리
- JSON 파일을 이용한 데이터 저장 및 불러오기
- CSV 파일 입출력
- `argparse`를 이용한 명령줄 인자 처리
- 날짜 데이터 검증 및 월별 통계 계산

## 9. 현재 버전의 범위

이 Python 파일은 원본 HTML의 핵심 기능을 명령줄 환경에서 사용할 수 있도록 다시 구현한 버전입니다. 원본 HTML에 포함된 그래프, 모바일 화면, 다크 모드, 프로필, 화면 언어 변경 등의 UI 기능은 Python CLI 버전에 포함하지 않았습니다.

---
파일 기반 저장(JSONL/CSV)으로 데이터를 영구 저장하고, CRUD/검색/요약/입출력을 구현
파일 기반 저장의 핵심은 프로그램이 켜질 때 파일에서 읽고(load), 
데이터가 바뀔 때마다 파일에 다시 쓰는(save) 구조입니다.
이렇게 하면 프로그램을 껐다 켜도 데이터가 남습니다. 
아래는 전체 구조를 계층별로 나눈 그림입니다
<img width="1266" height="798" alt="image" src="https://github.com/user-attachments/assets/08f7e832-ea1b-455e-ae17-3dacc3bb7673" />
데이터 저장 형식으로 JSONL과 CSV를 비교하며 정리하는 중
<img width="1266" height="593" alt="image" src="https://github.com/user-attachments/assets/9ac5f34e-8f0e-41de-b48e-25f89a1080b9" />


콘솔 프로그램을 계층으로 나누는 기준은 "이 코드가 무엇을 알아야 하는가"
입니다. 앞에서 만든 책 기록 예제를 네 계층으로 나누면 아래와 같습니다.
<img width="1266" height="855" alt="image" src="https://github.com/user-attachments/assets/ea3a3bc4-87ea-4946-b269-edc443338357" />

<img width="1266" height="910" alt="image" src="https://github.com/user-attachments/assets/26e784ca-4839-442f-ad4b-68ceea56a4cd" />

<img width="1266" height="562" alt="image" src="https://github.com/user-attachments/assets/d7e5e28b-3c42-4295-b1c5-78c457363f59" />

모델: 데이터가 어떻게 생겼는지 정한다.
저장소: 데이터가 어디에 어떻게 저장되는지 숨긴다.
서비스: 무엇이 허용되는지 정한다.
CLI: 사람과 말을 주고받는다.

yield 기반 제너레이터로 대용량 파일도 스트리밍 처리하는 이유와 동작 방식
제너레이터의 장점은 메모리 사용량에서 가장 분명하게 드러납니다.
두 방식의 계산 결과는 같습니다(평균 2.9966).
그런데 최대 메모리는 약 4,000배 차이가 났습니다.
<img width="1138" height="582" alt="image" src="https://github.com/user-attachments/assets/e89deecd-e553-42b6-839a-e6a4a78ad363" />

데코레이터로 공통 관심사(로그/예외/시간 측정) 를 분리한 구조와 이유

<img width="1266" height="661" alt="image" src="https://github.com/user-attachments/assets/bcca08d3-361f-443b-8e82-8fe14c3df209" />

<img width="1266" height="787" alt="image" src="https://github.com/user-attachments/assets/8cc1fc35-0b21-48d5-86a2-114cc41e8b30" />
들어가는 순서: handle_errors → logged → timed → 본문
나오는 순서: 본문 → timed → logged → handle_errors

타입 힌트를 통해 입출력 계약을 명확히 했을 때 얻는 이점을 실제 코드 예

<img width="1266" height="759" alt="image" src="https://github.com/user-attachments/assets/921aca04-694f-4dea-9fe4-1e552689d60a" />

<img width="1264" height="607" alt="image" src="https://github.com/user-attachments/assets/87e18c0a-5f2e-43ee-b42b-2b4697fde068" />

## 10. 라이선스

학습 및 개인 프로젝트 용도로 자유롭게 수정·활용할 수 있습니다.
