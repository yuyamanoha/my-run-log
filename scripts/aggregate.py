#!/usr/bin/env python3
"""食事とお酒の集計。Python 3 だけで動きます（追加のインストールは不要）。

  python3 scripts/aggregate.py                              最新の日の合計
  python3 scripts/aggregate.py --day 2027-01-10             その日の合計
  python3 scripts/aggregate.py --range 2027-01-04 2027-01-10  期間の集計
  python3 scripts/aggregate.py --month 2027-01              月の集計
  python3 scripts/aggregate.py --add 2027-01-10 昼 "親子丼" 30 700 --memo "推定"
  python3 scripts/aggregate.py --add 2027-01-10 お酒 "ビール 500ml" 2 200 --alcohol 20
"""
import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

# ---- 自分の数字に書き換えるのはここだけ（使わない項目は None） ----
PROTEIN_MIN = None       # 1日のたんぱく質の目安(g)。例: 90
ALCOHOL_WEEK_MAX = None  # 1週間の純アルコールの目安(g)。例: 140
DRY_DAYS_MIN = None      # 1週間の飲まない日の目安。例: 2
# ------------------------------------------------------------------

CSV_PATH = Path(__file__).resolve().parent.parent / "logs" / "meals.csv"
DATE, KIND, ITEM, PROTEIN, KCAL, ALCOHOL, MEMO = COLUMNS = [
    "日付", "区分", "内容", "たんぱく質g", "カロリーkcal", "純アルコールg", "メモ"]


def number(value, where):
    value = (value or "").strip()
    if not value:
        return 0.0
    try:
        return float(value)
    except ValueError:
        sys.exit(f"{where} の数字が読めません: {value}")


def a_date(value):
    try:
        return dt.datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError(f"日付は 2027-01-10 の形で書いてください: {value}")


def a_month(value):
    try:
        return dt.datetime.strptime(value, "%Y-%m").strftime("%Y-%m")
    except ValueError:
        raise argparse.ArgumentTypeError(f"月は 2027-01 の形で書いてください: {value}")


def load():
    days = {}
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for n, row in enumerate(csv.DictReader(f), 2):
            date = (row.get(DATE) or "").strip()
            if not date:
                continue
            try:
                date = a_date(date)
            except argparse.ArgumentTypeError as e:
                sys.exit(f"meals.csv {n}行目: {e}")
            day = days.setdefault(date, {"rows": [], "p": 0.0, "kcal": 0.0, "alc": 0.0, "drank": False})
            day["rows"].append(row)
            day["p"] += number(row[PROTEIN], f"meals.csv {n}行目")
            day["kcal"] += number(row[KCAL], f"meals.csv {n}行目")
            day["alc"] += number(row[ALCOHOL], f"meals.csv {n}行目")
            if row[KIND].strip() == "お酒":
                day["drank"] = True
    return dict(sorted(days.items()))


def add(date, kind, item, protein, kcal, alcohol, memo):
    for value in (protein, kcal, alcohol):
        number(value, "追記する行")
    with open(CSV_PATH, "a", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\r\n").writerow([a_date(date), kind, item, protein, kcal, alcohol, memo])
    print(f"追記しました: {date} {kind} {item}")


def show_day(days, date):
    if date not in days:
        print(f"{date}: 記録なし")
        return
    day = days[date]
    print(f"■ {date}")
    for r in day["rows"]:
        print(f"  {r[KIND]} {r[ITEM]}  たんぱく質{r[PROTEIN] or 0}g / {r[KCAL] or 0}kcal")
    line = f"  合計 たんぱく質{day['p']:.1f}g / {day['kcal']:.0f}kcal"
    if day["drank"]:
        line += f" / 純アルコール{day['alc']:.1f}g"
    print(line)
    if PROTEIN_MIN:
        rest = PROTEIN_MIN - day["p"]
        print(f"  目安{PROTEIN_MIN}gまで あと{rest:.1f}g" if rest > 0 else f"  目安{PROTEIN_MIN}gに到達")


def show_period(days, keys, label):
    if not keys:
        print(f"{label}: 記録なし")
        return
    n = len(keys)
    print(f"■ {label}  記録{n}日")
    print(f"  1日平均 たんぱく質{sum(days[k]['p'] for k in keys) / n:.1f}g / {sum(days[k]['kcal'] for k in keys) / n:.0f}kcal")
    if PROTEIN_MIN:
        print(f"  たんぱく質{PROTEIN_MIN}g以上の日 {sum(days[k]['p'] >= PROTEIN_MIN for k in keys)}/{n}日")
    total = sum(days[k]["alc"] for k in keys)
    dry = sum(not days[k]["drank"] for k in keys)
    print(f"  純アルコール 合計{total:.0f}g（週あたり{total / n * 7:.0f}g）"
          + (f" 目安は週{ALCOHOL_WEEK_MAX}g以内" if ALCOHOL_WEEK_MAX is not None else ""))
    print(f"  飲まなかった日 {dry}日（週あたり{dry / n * 7:.1f}日）"
          + (f" 目安は週{DRY_DAYS_MIN}日以上" if DRY_DAYS_MIN is not None else ""))
    print("  ※記録のない日は計算に入れていません")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", type=a_date)
    ap.add_argument("--range", nargs=2, type=a_date, metavar=("開始日", "終了日"))
    ap.add_argument("--month", type=a_month)
    ap.add_argument("--add", nargs=5, metavar=("日付", "区分", "内容", "たんぱく質", "kcal"))
    ap.add_argument("--alcohol", default="")
    ap.add_argument("--memo", default="")
    a = ap.parse_args()
    if a.add:
        try:
            add(*a.add, a.alcohol, a.memo)
        except argparse.ArgumentTypeError as e:
            ap.error(str(e))
        return
    days = load()
    if a.day:
        show_day(days, a.day)
    elif a.range:
        lo, hi = a.range
        show_period(days, [k for k in days if lo <= k <= hi], f"{lo}〜{hi}")
    elif a.month:
        show_period(days, [k for k in days if k.startswith(a.month + "-")], a.month)
    elif days:
        show_day(days, max(days))
    else:
        print("まだ記録がありません")


if __name__ == "__main__":
    main()
