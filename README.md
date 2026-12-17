# 💰 용돈기입장 (Allowance Ledger)



```bash
python main.py              # 실행 (data/ 에 저장)
python examples/demo.py     # 시안과 같은 데이터로 전체 기능 시연
mypy && pytest -q           # 타입 검사(strict) · 테스트 13개
```

> 숫자는 모두 직접 실행한 결과입니다. 자세한 코드 설명과 전체 출력은 [docs/DETAILS.md](docs/DETAILS.md)에 있습니다.

---

## 1. 파일 기반 저장 · CRUD · 검색 · 요약 · 입출력

```mermaid
flowchart LR
    subgraph CMD["CLI 명령 (화면 1~8)"]
        A["add"] ~~~ L["list · search"] ~~~ S["summary · budget"] ~~~ E["edit · del · cat"] ~~~ IO["export · import"]
    end
    A -->|"Create: 끝에 한 줄 추가"| J
    L -->|"Read: 한 줄씩 읽으며 거르기"| J
    S -->|"한 번 훑으며 합계"| J
    E -->|"Update·Delete: 스트리밍 재작성"| J
    S -->|"예산 저장"| SET
    IO -->|"BOM 포함 쓰기 / 행마다 검증"| CSV
    J[("transactions.jsonl<br/>한 줄 = 거래 1건")]
    SET[("settings.json<br/>카테고리 · 예산 · next_id")]
    CSV[("*.csv<br/>엑셀 호환")]
```

| 결과 (`examples/demo.py`) | |
|---|---|
| 12월 요약 | 수입 300,000원 · 지출 284,900원 · **잔액 15,100원** · 예산 **95.0%** 사용 |
| CSV 가져오기 | 총 5행 → **저장 3건 · 중복 1건 · 오류 1건** (4행: 금액은 1 이상의 정수여야 해요) |
| 안전한 쓰기 | 임시 파일에 다 쓴 뒤 `os.replace` 로 교체 → 반쯤 쓰인 파일이 생기지 않음 |

## 2. 계층 구조 — 모델 · 저장소 · 서비스 · CLI

```mermaid
flowchart TB
    M0["main.py — 조립만"] --> C
    C["<b>CLI</b> · cli.py<br/>명령 해석 · '3,000원'→3000 · 출력 모양<br/><i>✗ 규칙 판단 · 계산 · 파일</i>"]
    C --> SV["<b>서비스</b> · service.py<br/>업무 규칙 · 검색 · 요약 · CSV<br/><i>✗ print/input · 파일 형식</i>"]
    SV --> R["<b>저장소</b> · repository.py<br/>모델 ↔ JSONL/JSON · 원자적 쓰기<br/><i>✗ 금액·카테고리 규칙</i>"]
    MD["<b>모델</b> · models.py<br/>데이터 모양 · 값 하나의 규칙<br/><i>✗ 파일 · 출력 · 관계 판단</i>"]
    C -.-> MD
    SV -.-> MD
    R -.-> MD
```

위 계층만 아래 계층을 압니다. 입력 검증도 그 값을 아는 계층에서 합니다.
- **글자 모양**("3,000원"이 숫자인가)은 CLI가 봅니다.
- **다른 데이터와의 관계**(카테고리가 있는가, 이미 있는 거래인가)는 서비스가 봅니다.
- **값 하나의 규칙**(금액 ≥ 1, 날짜 형식)은 모델이 봅니다.

## 3. `yield` 제너레이터 스트리밍

```mermaid
sequenceDiagram
    participant F as transactions.jsonl
    participant G as iter_all() (yield)
    participant D as drop() (yield)
    participant W as 임시 파일
    Note over G,D: 만든 직후에는 아무 줄도 읽지 않음
    loop 한 줄씩 (메모리엔 항상 1건)
        F->>G: 한 줄 읽기
        G->>D: Transaction 1건
        alt 삭제 대상
            D--xW: 버림
        else 나머지
            D->>W: 한 줄 쓰기
        end
    end
    W->>F: 끝까지 성공하면 os.replace (실패하면 임시 파일만 삭제)
```

| 30만 건 (37.2 MB) | 리스트로 전부 읽기 | 제너레이터 |
|---|---|---|
| 월별 요약 최대 메모리 | 123.45 MB | **0.05 MB** |
| 1건 삭제 최대 메모리 | 300.10 MB | **0.06 MB** |

속도는 비슷합니다. 어차피 파일을 끝까지 읽기 때문입니다. 이점은 **파일 크기와 상관없이 메모리 사용량이 일정하다**는 것입니다. 15만 번째 줄에서 일부러 실패시켜도 원본 파일은 그대로였습니다(md5 동일).

## 4. 데코레이터로 공통 관심사 분리

```mermaid
flowchart LR
    U["사용자 입력"] --> HE
    subgraph CLI["CLI 경계"]
        HE["@handle_errors<br/>예외 → 사용자 문장<br/>프로그램은 계속"]
    end
    HE --> LG
    subgraph SVC["서비스 메서드마다 @ 한 줄"]
        LG["@logged<br/>→ 인자 / ← 결과"] --> TM["@timed<br/>≥200ms면 '느림' 경고"] --> BIZ["add() · month_summary() …<br/><b>업무 로직만</b>"]
    end
    LG -.-> LOG[("data/ledger.log")]
    TM -.-> LOG
    HE -.-> LOG
```

로그·시간 측정·예외 처리를 메서드마다 쓰면 업무 로직이 묻힙니다. 데코레이터로 빼면 **한 파일(decorators.py)에서 관리**할 수 있습니다.

실제 로그:
- `WARNING ⏱ LedgerService.month_summary 945.5ms (느림)` — 30만 건 요약
- `WARNING ✗ LedgerCLI.handle: 없는 카테고리예요: 간식`
- 손상된 JSONL 줄이 있어도 `[알 수 없는 오류] …` 를 보여 주고 다음 명령을 계속 받습니다.
<img width="1038" height="594" alt="image" src="https://github.com/user-attachments/assets/bc3be747-a033-45fa-94c6-2dd4e123f527" />

## 5. 타입 힌트로 입출력 계약 명확히 하기

```mermaid
flowchart LR
    IN["입력·CSV<br/>(전부 str)"] -->|"parse_amount → int<br/>parse_type → TxType"| CLI["CLI<br/>handle → list[str]"]
    CLI -->|"add(type_: TxType, amount: int)"| SV["서비스"]
    SV -->|"MonthSummary<br/>budget: int | None"| CLI
    SV -->|"TransactionRepository<br/>(Protocol)"| R["저장소"]
    R -->|"Iterator[Transaction]"| SV
    B1["① rewrite 빠진 가짜 저장소"]:::bug -.-> R
    B2["② 금액에 str"]:::bug -.-> SV
    B3["③ '지출' 그대로"]:::bug -.-> SV
    B4["④ None - int"]:::bug -.-> CLI
    B5["⑤ list[str] 대신 str"]:::bug -.-> CLI
    classDef bug fill:#FDECE9,stroke:#B93829,color:#B93829
```

| # | 그냥 실행하면 | `엄격 모드 타입 검사(mypy --strict)` (실행 전) |
|---|---|---|
| ① | 추가는 되고 **삭제할 때** AttributeError | 빠진 Protocol 멤버 `rewrite` 지목 |
| ② | 3000 입력에 "1 이상의 정수여야" — **엉뚱한 안내** | 인자 `str` → `int` 필요 |
| ③ | 실행해야 ValueError | 허용 값 `'income' \| 'expense'` 제시 |
| ④ | **예산 없는 달에만** TypeError | 왼쪽 피연산자가 `int \| None` |
| ⑤ | **예외 없이** 화면이 한 글자씩 깨짐 | 반환 `str` → `list[str]` 필요 |

`examples/feature_buggy.py` 의 실수 5개는 mypy가 실행 없이 모두 찾아냈습니다. 고친 버전은 `Success: no issues found` 로 통과합니다.
- 데코레이터는 `ParamSpec` 으로 타입을 적어, 감싼 뒤에도 원래 함수의 계약이 남게 했습니다.
- 타입 힌트는 실행 중에 강제되지 않습니다. 그래서 CSV의 금액 0 같은 **바깥 데이터는 모델 검증**(`__post_init__`)이 막습니다.

---

```text
ledger/  models.py · repository.py · service.py · cli.py · decorators.py
examples/  demo.py · stream_trace.py · stream_benchmark.py · feature_buggy.py · feature_fixed.py · runtime_check.py
tests/  test_ledger.py · test_contracts.py        docs/DETAILS.md  ← 상세 설명
```
