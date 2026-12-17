# 💰 용돈기입장 — 타입 힌트로 입출력 계약 지키기

8개 화면짜리 가계부 앱(거래 추가 · 거래내역 · 검색 · 월별 요약 · 예산 · 카테고리 · 수정·삭제 · 가져오기·내보내기)을 **파이썬 콘솔 프로그램**으로 옮긴 프로젝트입니다.
이 저장소는 그중 **타입 힌트**에 집중합니다. 함수가 무엇을 받고 무엇을 돌려주는지(입출력 계약)를 코드에 적어 두면 어떤 이점이 생기는지 실제 코드와 실행 결과로 보여 줍니다.

> 이 문서의 출력은 모두 Python 3.13 · mypy 2.3.1 · pytest 9.1.1 로 직접 실행해서 복사한 결과입니다.

---

## 목차

1. [한눈에 보기](#1-한눈에-보기)
2. [계약이 적힌 곳 — 계층별 타입 힌트](#2-계약이-적힌-곳--계층별-타입-힌트)
3. [실험: 새 기능을 붙이다 한 실수 5개](#3-실험-새-기능을-붙이다-한-실수-5개)
4. [고친 코드](#4-고친-코드)
5. [`type: ignore` 없애기 — 경계 함수와 ParamSpec](#5-type-ignore-없애기--경계-함수와-paramspec)
6. [타입 힌트가 못 하는 일](#6-타입-힌트가-못-하는-일)
7. [실행 방법](#7-실행-방법)
8. [폴더 구조](#8-폴더-구조)

---

## 1. 한눈에 보기

| 이점 | 이 프로젝트에서의 예 |
|---|---|
| **실행 전에 버그 발견** | 실수 5개 전부 `mypy --strict` 가 실행 없이 찾아냄 (§3) |
| **드물게 실행되는 경로까지 검사** | 예산이 없는 달에만 터지는 `None - int` 를 테스트 데이터 없이 발견 |
| **조용한 버그 차단** | 예외 없이 화면이 한 글자씩 깨지는 버그(`str` ↔ `list[str]`)를 발견 |
| **리팩터링 안전망** | 저장소 계약을 `save_all` → `rewrite` 로 바꾼 뒤 잊힌 가짜 저장소를 발견 |
| **문서 역할** | `add(..., type_: TxType, amount: int) -> Transaction` 한 줄이 사용법 설명서 |
| **경계를 분명하게** | "바깥 글자(str) → 안쪽 타입(int, TxType)" 변환을 한 곳에 모음 (§5) |

```mermaid
flowchart LR
    U["사용자 입력 · CSV<br/>(전부 str)"] -->|"parse_amount → int<br/>parse_type → TxType"| CLI["CLI 계층<br/>handle(line) → list[str]"]
    CLI -->|"add(date: str, type_: TxType,<br/>category: str, amount: int)"| S["서비스 계층<br/>LedgerService"]
    S -->|"→ Transaction<br/>→ MonthSummary"| CLI
    S -->|"TransactionRepository<br/>(Protocol)"| R["저장소 계층<br/>Jsonl / Memory"]
    R -->|"Iterator[Transaction]"| S
    S --> M["모델 계층<br/>Transaction · MonthSummary<br/>__post_init__ 런타임 검증"]
```

화살표마다 붙은 타입이 계층 사이의 **계약**입니다. mypy는 화살표 양쪽이 이 계약을 지키는지 실행 전에 검사합니다.

---

## 2. 계약이 적힌 곳 — 계층별 타입 힌트

### 모델: 허용되는 값 자체를 타입으로

```python
# ledger/models.py
TxType = Literal["income", "expense"]          # str 이 아니라 "이 두 글자만"

@dataclass
class Transaction:
    id: int
    date: str                     # YYYY-MM-DD
    type: TxType
    category: str
    amount: int                   # 1 이상의 정수(원)
    memo: str = ""
    tags: str = ""

@dataclass
class MonthSummary:
    month: str
    income: int
    expense: int
    top3: list[tuple[str, int, float]]      # (카테고리, 금액, 비율%)
    budget: int | None                      # 예산을 안 정한 달은 None
```

`budget: int | None` 한 줄이 "예산이 없을 수 있다"는 사실을 코드에 남깁니다. 이걸 쓰는 쪽이 `None` 처리를 잊으면 mypy가 알려 줍니다(§3 실수 4).

### 저장소: `Protocol` 로 "무엇을 할 수 있어야 하는지"만 약속

```python
# ledger/repository.py
Transform = Callable[[Iterator[Transaction]], Iterator[Transaction]]

class TransactionRepository(Protocol):
    """서비스가 아는 것은 이 약속뿐이다. (파일이든 메모리든 상관없음)"""
    def iter_all(self) -> Iterator[Transaction]: ...
    def append(self, tx: Transaction) -> None: ...
    def rewrite(self, transform: Transform) -> None: ...
```

`JsonlTransactionRepository` 는 이 클래스를 상속하지 않습니다. 메서드 세 개의 이름과 타입이 맞기만 하면 계약을 지킨 것으로 봅니다(구조적 타이핑). 그래서 테스트용 메모리 저장소도 같은 계약을 따를 수 있습니다.

### 서비스: 화면 하나 = 계약 하나

```python
# ledger/service.py — 화면 1: 거래 추가
@logged
@timed
def add(self, date: str, type_: TxType, category: str, amount: int,
        memo: str = "", tags: str = "") -> Transaction: ...

def month_summary(self, month: str) -> MonthSummary: ...     # 화면 4
def import_csv(self, path: str) -> ImportReport: ...         # 화면 8
```

### CLI: 사용자와 맞닿는 경계

```python
# ledger/cli.py
def parse_amount(text: str) -> int:              # "3,000원" → 3000
    digits = text.replace(",", "").replace("원", "")
    if not digits.isdigit():
        raise ValueError("금액은 숫자로 입력해 주세요")
    return int(digits)

@handle_errors
def handle(self, line: str) -> list[str]: ...    # 출력은 항상 "줄의 목록"
```

---

## 3. 실험: 새 기능을 붙이다 한 실수 5개

"빠른 추가"와 "예산 알림" 기능을 붙이면서 흔히 하는 실수 5개를 일부러 넣었습니다 → [`examples/feature_buggy.py`](examples/feature_buggy.py)

```python
# 실수 1: 테스트용 가짜 저장소를 예전 계약(save_all)대로 만들었다 — 지금 계약은 rewrite
class MemoryRepo:
    def iter_all(self) -> Iterator[Transaction]: ...
    def append(self, tx: Transaction) -> None: ...
    def save_all(self, txs: list[Transaction]) -> None: ...

def make_service(data_dir: str) -> LedgerService:
    return LedgerService(MemoryRepo(), JsonSettingsRepository(f"{data_dir}/settings.json"))

# 실수 2: input() 결과(str)를 그대로 금액에
def quick_add(service: LedgerService) -> Transaction:
    amount = input("금액: ")
    return service.add("2026-12-17", "expense", "식비", amount)

# 실수 3: 화면에 보이는 한국어 구분('지출')을 그대로 넘김
def add_lunch(service: LedgerService) -> Transaction:
    return service.add("2026-12-17", "지출", "식비", 3000)

# 실수 4: 예산을 정하지 않은 달(budget=None)도 있다는 걸 잊음
def budget_alert(service: LedgerService, month: str) -> str:
    s = service.month_summary(month)
    left = s.budget - s.expense
    return f"남은 예산 {left:,}원"

# 실수 5: CLI 명령은 list[str] 을 돌려줘야 하는데 str 을 돌려줌
def cmd_alert(service: LedgerService, args: list[str]) -> list[str]:
    return budget_alert(service, args[0])
```

### 타입 검사 결과 — 실행하지 않고 5개 전부 발견

```console
$ MYPYPATH=. mypy --strict examples/feature_buggy.py
examples/feature_buggy.py:28: error: Argument 1 to "LedgerService" has incompatible type "MemoryRepo"; expected "TransactionRepository"  [arg-type]
examples/feature_buggy.py:28: note: "MemoryRepo" is missing following "TransactionRepository" protocol member:
examples/feature_buggy.py:28: note:     rewrite
examples/feature_buggy.py:34: error: Argument 4 to "add" of "LedgerService" has incompatible type "str"; expected "int"  [arg-type]
examples/feature_buggy.py:39: error: Argument 2 to "add" of "LedgerService" has incompatible type "Literal['지출']"; expected "Literal['income', 'expense']"  [arg-type]
examples/feature_buggy.py:45: error: Unsupported operand types for - ("None" and "int")  [operator]
examples/feature_buggy.py:45: note: Left operand is of type "int | None"
examples/feature_buggy.py:51: error: Incompatible return value type (got "str", expected "list[str]")  [return-value]
Found 5 errors in 1 file (checked 1 source file)
```

### 타입 검사 없이 그냥 실행하면 — 사용자가 3000 을 입력했다고 가정

```console
$ PYTHONPATH=.:examples python examples/runtime_check.py
[실수 1 · 추가] 오류 없음 → 1
[실수 1 · 삭제] AttributeError: 'MemoryRepo' object has no attribute 'rewrite'
[실수 2 · 빠른 추가(3000 입력)] ValueError: 금액은 1 이상의 정수여야 해요
[실수 3 · '지출'] ValueError: 구분은 income 또는 expense 여야 해요
[실수 4 · 예산 있는 12월] 오류 없음 → '남은 예산 297,000원'
[실수 4 · 예산 없는 11월] TypeError: unsupported operand type(s) for -: 'NoneType' and 'int'
[실수 5 · CLI 출력 처음 6줄]
ledger> '남'
ledger> '은'
ledger> ' '
ledger> '예'
ledger> '산'
ledger> ' '
```

### 비교

| # | 실수 | 타입 검사 없이 실행하면 | mypy 가 알려 주는 것 | 얻는 이점 |
|---|---|---|---|---|
| 1 | 예전 계약의 가짜 저장소 | 추가는 **잘 됨**. 삭제를 눌러야 비로소 `AttributeError` | 어떤 계약의 **어떤 메서드**(`rewrite`)가 빠졌는지 | 리팩터링 안전망 |
| 2 | `str` 금액 | 3000 을 입력했는데 "1 이상의 정수여야 해요" — **엉뚱한 안내** | 4번째 인자가 `str`, 필요한 건 `int` | 원인 위치를 정확히 |
| 3 | `"지출"` 전달 | 실행해야 `ValueError` | 허용되는 값 목록 `'income' \| 'expense'` | `Literal` = 오타 방지 |
| 4 | `None` 처리 누락 | 12월은 **정상**, 예산 없는 11월에만 `TypeError` | 왼쪽이 `int \| None` | 드문 경로까지 검사 |
| 5 | `str` 반환 | **예외 없음.** 화면이 한 글자씩 깨짐 | 반환 `str`, 필요한 건 `list[str]` | 조용한 버그 차단 |

실수 2·3은 런타임 검증(§6)이 막아 주긴 했지만 실행해 봐야 알 수 있었고, 실수 2는 안내까지 틀렸습니다.
실수 1·4는 **특정 버튼이나 특정 달**에서만 드러나서 테스트를 빠뜨리기 쉽고, 실수 5는 예외조차 나지 않습니다. 타입 검사는 다섯 개 모두를 **같은 시점(코드를 저장한 직후)**에 같은 방식으로 찾아 줍니다.

---

## 4. 고친 코드

→ [`examples/feature_fixed.py`](examples/feature_fixed.py)

```python
class MemoryRepo:                                             # 수정 1: 현재 계약(rewrite)대로
    ...
    def rewrite(self, transform: Transform) -> None:
        self.items = list(transform(self.iter_all()))

def quick_add(service: LedgerService) -> Transaction:
    amount = parse_amount(input("금액: "))                     # 수정 2: 경계에서 str -> int
    return service.add("2026-12-17", "expense", "식비", amount)

def add_lunch(service: LedgerService) -> Transaction:
    return service.add("2026-12-17", parse_type("지출"), "식비", 3000)   # 수정 3: 화면 글자 -> TxType

def budget_alert(service: LedgerService, month: str) -> str:
    s = service.month_summary(month)
    if s.budget is None:                                      # 수정 4: None 먼저 처리
        return f"{month} 예산이 아직 없어요"
    return f"남은 예산 {won(s.budget - s.expense)}"           # 여기서 s.budget 은 int 로 좁혀짐

def cmd_alert(service: LedgerService, args: list[str]) -> list[str]:
    return [budget_alert(service, args[0])]                   # 수정 5: list[str] 로
```

수정 4의 `if s.budget is None: return ...` 뒤에서는 mypy가 `s.budget` 을 `int` 로 **좁혀서(narrowing)** 봅니다. 그래서 뺄셈 줄에 더 이상 오류가 나지 않습니다.

```console
$ mypy                      # pyproject.toml 설정: strict, ledger + main.py + 예제 + 테스트
Success: no issues found in 9 source files

$ echo 3000 | PYTHONPATH=. python examples/feature_fixed.py
금액: quick_add → Transaction(id=1, date='2026-12-17', type='expense', category='식비', amount=3000, memo='식비', tags='')
add_lunch → Transaction(id=2, date='2026-12-17', type='expense', category='식비', amount=3000, memo='식비', tags='')
delete(1) 후 남은 거래 수: 1
ledger> 남은 예산 297,000원
ledger> 2026-11 예산이 아직 없어요
```

---

## 5. `type: ignore` 없애기 — 경계 함수와 ParamSpec

처음 버전에는 `# type: ignore` 가 네 군데 있었습니다. "여기는 검사하지 마"라는 표시이므로, 계약에 **구멍**이 네 개 있었던 셈입니다. 지금은 0개입니다.

```console
$ grep -rn "type: ignore" ledger main.py
(결과 없음)
```

### ① CLI·CSV 의 구분 값 → `parse_type()` 경계 함수

**전** — 딕셔너리 값이 그냥 `str` 이라 `TxType` 자리에 넣으려면 검사를 꺼야 했습니다.

```python
TYPE_KO = {"수입": "income", "지출": "expense", ...}               # dict[str, str]
t = self.service.add(a[1], TYPE_KO[a[0]], ...)  # type: ignore[arg-type]
self._add(row["date"], row["type"], ...)        # type: ignore[arg-type]   (CSV 가져오기)
```

**후** — "아무 `str` 이나 받아서, 통과하면 반드시 `TxType`"이라는 계약을 가진 함수 하나로 모았습니다.

```python
# ledger/models.py
TYPE_ALIASES: dict[str, TxType] = {"수입": "income", "지출": "expense",
                                   "income": "income", "expense": "expense"}

def parse_type(text: str) -> TxType:
    """경계 함수: 아무 str 이나 받아서, 통과하면 반드시 TxType 을 돌려준다."""
    t = TYPE_ALIASES.get(text.strip())
    if t is None:
        raise ValueError("구분은 수입/지출(income/expense) 중 하나여야 해요")
    return t
```

```python
t = self.service.add(a[1], parse_type(a[0]), a[2], parse_amount(a[3]), ...)            # CLI
self._add(row["date"], parse_type(row["type"]), row["category"], amount, ...)          # CSV
```

덤으로 사용자 안내도 좋아졌습니다.

```console
ledger> add 지츨 2026-12-10 식비 3000
ledger> [오류] 구분은 수입/지출(income/expense) 중 하나여야 해요
ledger> add 지출 2026-12-10 식비 3,000원 붕어빵
ledger> 저장했어요:
  #9   2026-12-10  식비   붕어빵           -3,000원
```

### ② 데코레이터 → `ParamSpec` 으로 원래 계약 보존

`@logged`, `@timed` 는 모든 서비스 메서드를 감쌉니다. 데코레이터의 타입을 대충 적으면 **감싼 순간 원래 함수의 계약이 사라집니다.**

```python
# 타입을 대충 적은 데코레이터
def bad(func: Callable[..., Any]) -> Callable[..., Any]:
    return func

@bad
def add(amount: int) -> int:
    return amount

add("3000")      # 명백한 실수인데…
```

```console
$ mypy --strict bad_decorator.py
Success: no issues found in 1 source file      ← 못 잡는다
```

`ParamSpec`(인자 목록 전체)과 `TypeVar`(반환 타입)로 "받은 함수와 **똑같은** 계약의 함수를 돌려준다"고 적으면 `type: ignore` 도 필요 없고 계약도 지켜집니다.

```python
# ledger/decorators.py
P = ParamSpec("P")   # 감싸는 함수의 "인자 목록" 전체
R = TypeVar("R")      # 감싸는 함수의 "반환 타입"

def logged(func: Callable[P, R]) -> Callable[P, R]:
    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        ...
        result = func(*args, **kwargs)
        ...
        return result
    return wrapper
```

```console
$ mypy --strict reveal.py          # reveal_type(LedgerService.add) — 모듈 경로는 줄여 표기
note: Revealed type is "def (self: LedgerService, date: str, type_: Literal['income'] | Literal['expense'],
      category: str, amount: int, memo: str =, tags: str =) -> Transaction"
```

데코레이터를 두 개 씌운 뒤에도 `add` 의 계약이 그대로 남아 있습니다. §3 의 실수 2·3을 잡을 수 있었던 이유가 이것입니다.

---

## 6. 타입 힌트가 못 하는 일

타입 힌트는 **코드와 코드 사이의 약속**입니다. 파이썬은 실행 중에 이 약속을 강제하지 않습니다.

| | 타입 힌트 (mypy) | 런타임 검증 |
|---|---|---|
| 언제 | 실행 **전** (저장·커밋·CI) | 실행 **중** |
| 무엇을 | 함수끼리 주고받는 값의 **종류** | 사용자 입력·CSV·JSON 같은 **바깥 데이터의 실제 값** |
| 여기서는 | `amount: int`, `TxType`, `int \| None`, `Protocol` | `parse_amount`, `parse_type`, `Transaction.__post_init__` |
| 못 하는 것 | `amount=0`, 존재하지 않는 날짜, CSV 4행의 빈 금액 | 실행하지 않은 경로의 실수 |

그래서 둘 다 둡니다. 모델 검증은 어떤 경로로 거래가 만들어지든 마지막에 한 번 더 막아 줍니다.

```python
# tests/test_contracts.py
def test_model_still_guards_runtime_data() -> None:
    # 타입 힌트는 실행 중에 강제되지 않는다 → 모델 검증이 마지막 방어선
    with pytest.raises(ValueError, match="1 이상의 정수"):
        Transaction(1, "2026-12-17", "expense", "식비", "3000")  # type: ignore[arg-type]
```

CSV 가져오기(화면 8)의 금액 0 행도 타입이 아니라 런타임 검증이 걸러 냅니다.

```console
ledger> import backup-2026-11.csv
ledger> 총 5행 → 저장 3건 · 중복 1건 · 오류 1건
  4행: 금액은 1 이상의 정수여야 해요
```

그 밖에 알아 둘 점:

- `Any` 는 검사를 끕니다. JSONL을 읽는 `Transaction.from_dict(d: dict[str, Any])` 는 타입 검사가 보장하지 못하는 구간이고, 그래서 `__post_init__` 검증을 지나가게 했습니다.
- 테스트 파일의 `# type: ignore[arg-type]` 는 **일부러** 틀린 값을 넣어 런타임 검증을 시험하는 곳이라 남겨 두었습니다.

---

## 7. 실행 방법

```bash
pip install mypy pytest

# 타입 검사 (pyproject.toml 의 strict 설정 사용)
mypy

# 테스트
pytest -q

# 실수 5개 — 타입 검사 / 그냥 실행
MYPYPATH=. mypy --strict examples/feature_buggy.py
PYTHONPATH=.:examples python examples/runtime_check.py

# 고친 버전
echo 3000 | PYTHONPATH=. python examples/feature_fixed.py

# 가계부 앱 실행 (data/ 폴더에 저장)
python main.py
```

```console
$ mypy
Success: no issues found in 9 source files
$ pytest -q
.....                                                                    [100%]
5 passed in 0.02s
```

`.github/workflows/typecheck.yml` 은 push·PR 때마다 `mypy` 와 `pytest` 를 돌리도록 적어 둔 설정입니다. 계약을 어긴 코드는 합쳐지기 전에 걸러집니다.

---

## 8. 폴더 구조

```text
ledger-type-contracts/
├── ledger/
│   ├── models.py        # TxType · Transaction · MonthSummary · parse_type   (모델)
│   ├── repository.py    # TransactionRepository(Protocol) · Jsonl 구현         (저장소)
│   ├── service.py       # LedgerService — 화면 8개의 기능                       (서비스)
│   ├── cli.py           # parse_amount · 명령 처리 → list[str]                  (CLI)
│   └── decorators.py    # logged · timed · handle_errors (ParamSpec)
├── examples/
│   ├── feature_buggy.py   # 실수 5개
│   ├── feature_fixed.py   # 고친 버전
│   └── runtime_check.py   # 타입 검사 없이 실행했을 때
├── tests/test_contracts.py
├── backup-2026-11.csv   # 가져오기 예제 (중복 1행 · 금액 0 행 포함)
├── main.py              # 조립: 저장소 → 서비스 → CLI
├── pyproject.toml       # mypy strict · pytest 설정
└── .github/workflows/typecheck.yml
```
