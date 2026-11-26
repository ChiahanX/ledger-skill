#!/usr/bin/env python3
"""把一笔消费追加进记账表（CSV）。只用 Python 标准库。

用法：
    python3 add_expense.py [--file expenses.csv] [--force] < entry.json

entry.json 字段：date time category amount currency merchant item payment source note
最后一行输出 `RESULT {json}`，status 为 OK / INVALID / DUPLICATE。
"""
import csv
import datetime as dt
import json
import os
import re
import sys

FIELDS = ["date", "time", "category", "amount", "currency", "merchant", "item", "payment", "source", "note"]
CATEGORIES = ["饮食", "日用", "服饰", "交通", "娱乐", "健康", "居住", "工作", "订阅", "其他"]
SOURCES = ["小票", "付款截图", "账单"]
EXIT = {"OK": 0, "INVALID": 2, "DUPLICATE": 3}


def result(status, **kw):
    print("RESULT " + json.dumps({"status": status, **kw}, ensure_ascii=False))
    return EXIT[status]


def normalize(raw):
    e = {k: ("" if raw.get(k) is None else str(raw.get(k)).strip()) for k in FIELDS}
    errs = []
    try:
        d = dt.date.fromisoformat(e["date"])
        if d > dt.date.today() + dt.timedelta(days=1):
            errs.append(f"date {d} 在未来")
    except ValueError:
        errs.append("date 必须是 YYYY-MM-DD")
    if e["time"] and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", e["time"]):
        errs.append("time 必须是 24 小时制 HH:MM（没有就留空）")
    if e["category"] not in CATEGORIES:
        errs.append(f"category 只能是 {'/'.join(CATEGORIES)}")
    try:
        amt = float(e["amount"].replace(",", ""))
        if amt <= 0:
            raise ValueError
        e["amount"] = f"{amt:.2f}"
    except ValueError:
        errs.append("amount 必须是大于 0 的数字")
    e["currency"] = e["currency"].upper()
    if not re.fullmatch(r"[A-Z]{3}", e["currency"]):
        errs.append("currency 必须是三位代码，如 HKD / CNY / USD")
    if e["source"] and e["source"] not in SOURCES:
        errs.append(f"source 只能是 {'/'.join(SOURCES)}")
    for k in ("payment", "note", "item", "merchant"):
        if re.search(r"\d{8,}", e[k].replace(" ", "").replace("-", "")):
            errs.append(f"{k} 里有长串数字（卡号 / 订单号？），卡只写尾号 4 位，订单号不写")
    return e, errs


def read_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def find_duplicates(e, rows):
    """同一天、同金额、同币种，且（时间相同，或没时间时商户相同 / 有一边没写商户）→ 疑似重复。"""
    out = []
    for r in rows:
        if (r.get("date"), r.get("amount"), r.get("currency")) != (e["date"], e["amount"], e["currency"]):
            continue
        if e["time"] and r.get("time"):
            same = e["time"] == r["time"]
        else:
            a, b = e["merchant"].lower(), (r.get("merchant") or "").lower()
            same = not a or not b or a == b
        if same:
            out.append(r)
    return out


def append(path, e):
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    if not new:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            header = next(csv.reader(fh), [])
        if header != FIELDS:
            raise SystemExit(f"{path} 的表头不是 {','.join(FIELDS)}，不往里写")
    with open(path, "a", encoding="utf-8-sig" if new else "utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(e)


def main(argv):
    path = os.environ.get("EXPENSE_CSV", "expenses.csv")
    force = "--force" in argv
    if "--file" in argv:
        path = argv[argv.index("--file") + 1]
    try:
        raw = json.load(sys.stdin)
    except json.JSONDecodeError as ex:
        return result("INVALID", message=f"输入不是合法 JSON：{ex}")
    e, errs = normalize(raw)
    if errs:
        return result("INVALID", message="；".join(errs))
    rows = read_rows(path)
    dups = find_duplicates(e, rows)
    if dups and not force:
        return result("DUPLICATE", message="同一天已有同金额的记录，可能是同一笔", existing=dups[:3])
    append(path, e)
    if len(read_rows(path)) != len(rows) + 1:                # 写后读回校验
        return result("INVALID", message="写入后读回行数不对，请检查记账表")
    return result("OK", row=e, file=os.path.abspath(path),
                  reply=f"已记：{e['date']} {e['category']} {e['amount']} {e['currency']} {e['merchant']}".rstrip())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
