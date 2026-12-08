#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
내 용돈 기입장 - Python CLI 버전
Python 3.9+ / 외부 패키지 없이 실행
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

DATA_FILE = Path(__file__).with_name("allowance_data.json")
DEFAULT_CATEGORIES = {
    "expense": ["간식", "교통", "문구", "놀이", "저축"],
    "income": ["용돈"],
}


def load_data() -> dict[str, Any]:
    if not DATA_FILE.exists():
        return {"transactions": [], "monthly_budgets": {}, "categories": DEFAULT_CATEGORIES.copy()}
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        data.setdefault("transactions", [])
        data.setdefault("monthly_budgets", {})
        data.setdefault("categories", DEFAULT_CATEGORIES.copy())
        return data
    except (json.JSONDecodeError, OSError):
        print("저장 파일을 읽지 못했습니다. 새 데이터로 시작합니다.")
        return {"transactions": [], "monthly_budgets": {}, "categories": DEFAULT_CATEGORIES.copy()}


def save_data(data: dict[str, Any]) -> None:
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def won(amount: int) -> str:
    return f"{amount:,}원"


def valid_date(value: str) -> str:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise argparse.ArgumentTypeError("날짜는 YYYY-MM-DD 형식이어야 합니다.") from exc


def add_transaction(data: dict[str, Any], kind: str, amount: int,
                    category: str, memo: str, day: str) -> None:
    if amount <= 0:
        raise ValueError("금액은 1원 이상이어야 합니다.")
    if kind not in ("income", "expense"):
        raise ValueError("유형은 income 또는 expense여야 합니다.")
    if not category.strip():
        raise ValueError("분류를 입력해 주세요.")
    item = {
        "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "date": valid_date(day),
        "type": kind,
        "category": category.strip(),
        "amount": int(amount),
        "memo": memo.strip(),
    }
    data["transactions"].append(item)
    categories = data.setdefault("categories", DEFAULT_CATEGORIES.copy())
    if category.strip() not in categories.setdefault(kind, []):
        categories[kind].append(category.strip())
    save_data(data)
    print("기록을 저장했습니다.")


def filtered_transactions(data: dict[str, Any], month: str | None = None,
                          kind: str | None = None, keyword: str = "") -> list[dict[str, Any]]:
    rows = data["transactions"]
    if month:
        rows = [x for x in rows if x["date"].startswith(month)]
    if kind:
        rows = [x for x in rows if x["type"] == kind]
    if keyword:
        key = keyword.casefold()
        rows = [x for x in rows if key in x.get("memo", "").casefold()
                or key in x.get("category", "").casefold()]
    return sorted(rows, key=lambda x: (x["date"], x["id"]), reverse=True)


def show_transactions(rows: list[dict[str, Any]]) -> None:
    if not rows:
        print("표시할 기록이 없습니다.")
        return
    print(f"{'날짜':<12} {'유형':<6} {'분류':<10} {'금액':>14}  메모")
    print("-" * 66)
    for item in rows:
        label = "수입" if item["type"] == "income" else "지출"
        sign = "+" if item["type"] == "income" else "-"
        print(f"{item['date']:<12} {label:<6} {item['category']:<10} "
              f"{sign}{won(item['amount']):>13}  {item.get('memo', '')}")


def monthly_summary(data: dict[str, Any], month: str) -> None:
    rows = filtered_transactions(data, month=month)
    income = sum(x["amount"] for x in rows if x["type"] == "income")
    expense = sum(x["amount"] for x in rows if x["type"] == "expense")
    budget = int(data["monthly_budgets"].get(month, 0))
    print(f"\n[{month} 용돈 요약]")
    print(f"수입 합계 : {won(income)}")
    print(f"지출 합계 : {won(expense)}")
    print(f"수입-지출 : {won(income - expense)}")
    if budget:
        remaining = budget - expense
        print(f"월 예산   : {won(budget)}")
        print(f"남은 예산 : {won(remaining)}")
        print(f"사용률    : {expense / budget * 100:.1f}%")
    else:
        print("월 예산   : 미설정")
    by_category: dict[str, int] = {}
    for x in rows:
        if x["type"] == "expense":
            by_category[x["category"]] = by_category.get(x["category"], 0) + x["amount"]
    if by_category:
        print("분류별 지출:")
        for category, total in sorted(by_category.items(), key=lambda x: x[1], reverse=True):
            print(f"  - {category}: {won(total)}")


def export_data(data: dict[str, Any], path: str, fmt: str) -> None:
    target = Path(path)
    if fmt == "json":
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        with target.open("w", newline="", encoding="utf-8-sig") as fp:
            writer = csv.DictWriter(fp, fieldnames=["date", "type", "category", "amount", "memo"])
            writer.writeheader()
            for x in data["transactions"]:
                writer.writerow({
                    "date": x["date"], "type": x["type"],
                    "category": x["category"], "amount": x["amount"],
                    "memo": x.get("memo", ""),
                })
    print(f"내보내기 완료: {target.resolve()}")


def import_data(data: dict[str, Any], path: str, replace: bool) -> None:
    source = Path(path)
    if source.suffix.lower() == ".json":
        incoming = json.loads(source.read_text(encoding="utf-8"))
        rows = incoming.get("transactions", incoming.get("tx", []))
    else:
        with source.open("r", newline="", encoding="utf-8-sig") as fp:
            reader = csv.DictReader(fp)
            rows = list(reader)

    valid: list[dict[str, Any]] = []
    for row in rows:
        kind = str(row.get("type", "expense")).strip().lower()
        category = str(row.get("category", row.get("cat", "기타"))).strip() or "기타"
        try:
            day = valid_date(str(row.get("date", "")).strip())
            amount = int(float(str(row.get("amount", "0")).replace(",", "")))
        except (ValueError, argparse.ArgumentTypeError):
            continue
        if kind not in ("income", "expense") or amount <= 0:
            continue
        valid.append({
            "id": datetime.now().strftime("%Y%m%d%H%M%S%f") + str(len(valid)),
            "date": day, "type": kind, "category": category,
            "amount": amount, "memo": str(row.get("memo", "")),
        })
    if replace:
        data["transactions"] = []
    data["transactions"].extend(valid)
    save_data(data)
    print(f"{len(valid)}건을 가져왔습니다.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="나만의 용돈 기입장")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="수입 또는 지출 기록 추가")
    add.add_argument("--type", choices=["income", "expense"], required=True)
    add.add_argument("--amount", type=int, required=True)
    add.add_argument("--category", required=True)
    add.add_argument("--memo", default="")
    add.add_argument("--date", default=date.today().isoformat(), type=valid_date)

    listing = sub.add_parser("list", help="기록 목록 조회")
    listing.add_argument("--month", help="조회 월 (YYYY-MM)")
    listing.add_argument("--type", choices=["income", "expense"])
    listing.add_argument("--keyword", default="")

    summary = sub.add_parser("summary", help="월별 수입·지출 통계")
    summary.add_argument("--month", default=date.today().strftime("%Y-%m"))

    budget = sub.add_parser("budget", help="월 예산 설정")
    budget.add_argument("--month", default=date.today().strftime("%Y-%m"))
    budget.add_argument("--amount", type=int, required=True)

    export = sub.add_parser("export", help="JSON 또는 CSV 백업")
    export.add_argument("--format", choices=["json", "csv"], default="json")
    export.add_argument("--output", required=True)

    imp = sub.add_parser("import", help="JSON 또는 CSV 가져오기")
    imp.add_argument("--file", required=True)
    imp.add_argument("--replace", action="store_true", help="기존 거래 기록을 지우고 가져오기")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    data = load_data()

    if args.command == "add":
        try:
            add_transaction(data, args.type, args.amount, args.category, args.memo, args.date)
        except ValueError as exc:
            parser.error(str(exc))
    elif args.command == "list":
        show_transactions(filtered_transactions(data, args.month, args.type, args.keyword))
    elif args.command == "summary":
        monthly_summary(data, args.month)
    elif args.command == "budget":
        if args.amount < 0:
            parser.error("예산은 0원 이상이어야 합니다.")
        data["monthly_budgets"][args.month] = args.amount
        save_data(data)
        print(f"{args.month} 예산을 {won(args.amount)}으로 저장했습니다.")
    elif args.command == "export":
        export_data(data, args.output, args.format)
    elif args.command == "import":
        try:
            import_data(data, args.file, args.replace)
        except (OSError, json.JSONDecodeError, csv.Error) as exc:
            parser.error(f"가져오기에 실패했습니다: {exc}")


if __name__ == "__main__":
    main()
