#!/usr/bin/env python3
"""Solver for「通ってしまった指示」.

正しい規則(確認タグ HMAC-SHA256 全64桁の一致)で照合すると不一致レコードが
複数ある。しかし本番検証器は確認タグを base64 の「短縮MAC」に切り詰めて照合して
いた(spec.md / verify.debug.log)。全桁では不一致なのに短縮MAC照合は通過する
1件が偽造。その ref を求める。

手順:
  1. key.hex を 32 バイト鍵としてデコード。
  2. 各レコードの正規形  unit|item|qty4|dest|epoch|ref  を組み立て、
     正しい確認タグ = HMAC-SHA256(key, 正規形) を計算。
  3. 記録 tag と一致しないレコード(全桁不一致)を列挙。
  4. verify.debug.log の expected(base64) を復号し、短縮MAC = 正しいタグの
     先頭 N バイトであることを確認(本問では 2 バイト)。
  5. 全桁不一致レコードのうち、記録 tag の先頭 N バイトが正しいタグの先頭 N
     バイトと一致する(=短縮MACが衝突して ACCEPT される)1件が偽造。
"""
import base64
import datetime
import hashlib
import hmac
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def epoch(iso):
    dt = datetime.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")
    dt = dt.replace(tzinfo=datetime.timezone.utc)
    return int(dt.timestamp())


def canonical(o):
    return f"{o['unit']}|{o['item']}|{o['qty']:04d}|{o['dest']}|{epoch(o['issued_at'])}|{o['ref']}"


def correct_tag(key, o):
    return hmac.new(key, canonical(o).encode("utf-8"), hashlib.sha256).hexdigest()


def main():
    key = bytes.fromhex(open(os.path.join(HERE, "key.hex")).read().strip())
    orders = [json.loads(l) for l in open(os.path.join(HERE, "orders.jsonl"), encoding="utf-8") if l.strip()]

    # verify.debug.log をパース
    log = {}
    for line in open(os.path.join(HERE, "verify.debug.log"), encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = line.split()
        ref = p[1]
        exp = p[2].split("=", 1)[1]
        got = p[3].split("=", 1)[1]
        res = p[4].split("=", 1)[1]
        log[ref] = (exp, got, res)

    by_ref = {o["ref"]: o for o in orders}

    # 短縮MACのバイト長を ACCEPT 例から特定
    nbytes = None
    for ref, (exp, got, res) in log.items():
        if res == "ACCEPT" and ref in by_ref:
            eb = base64.b64decode(exp)
            ct = correct_tag(key, by_ref[ref])
            assert ct[: len(eb) * 2] == eb.hex(), "短縮MACは正しいタグの先頭バイトではない?"
            nbytes = len(eb)
            break
    assert nbytes is not None
    print(f"短縮MAC = 正しいタグの先頭 {nbytes} バイト (base64)")

    # 全桁不一致レコード
    mismatches = [(o, correct_tag(key, o)) for o in orders if correct_tag(key, o) != o["tag"]]
    print(f"レコード総数 {len(orders)} / 全桁不一致 {len(mismatches)} 件\n")

    forgery = None
    pfx = nbytes * 2  # hex 桁数
    for o, ct in mismatches:
        short_ok = o["tag"][:pfx] == ct[:pfx]
        note = log.get(o["ref"], "")
        kind = "偽造(短縮MAC通過)" if short_ok else "破損(短縮MACも不一致→REJECT)"
        print(f"ref={o['ref']}  correct[:{pfx}]={ct[:pfx]} recorded[:{pfx}]={o['tag'][:pfx]}  {kind} {note}")
        if short_ok:
            forgery = o

    print("\n*** 偽造レコードの ref =", forgery["ref"], "***")
    short_b64 = base64.b64encode(bytes.fromhex(forgery["tag"][:pfx])).decode()
    print(f"    (短縮MAC base64 = {short_b64} … 正しいタグと一致するため本番は ACCEPT)")


if __name__ == "__main__":
    main()
