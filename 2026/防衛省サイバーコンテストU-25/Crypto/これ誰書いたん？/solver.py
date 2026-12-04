#!/usr/bin/env python3
"""Solver for "これ誰書いたん？" (ぎょぎょぎょAI watermark).

鍵を知らないまま Kirchenbauer 方式 (green-list) 透かしを見破り Flag を復元する。

アイデア:
  配布された samples.txt (100 件) は *すべて* 透かし入りの正規出力。
  透かしは直前トークン prev だけに依存する (h=1) ので、
  サンプルから各遷移 (prev->next) の経験的透かし分布 P_wm(next|prev) を
  推定できる。base モデルは公開されており P_base(next|prev) は完全に再現可能。

  各ターゲット行について対数尤度比
        LLR = Σ log( P_wm(b|a) / P_base(b|a) )
  を取ると、透かし入り(P_wm 由来)は大きく、base 由来は小さくなる。
  P_wm は base へ向けて Dirichlet 平滑化 (擬似カウント k) してゼロ割れを防ぐ。
  平滑化 k=3/10/30 のいずれでも 160 件のスコアに明確なギャップが現れ、
  同一の 79/81 分割になる(平滑化に対して頑健)。

  上位(=LLR 大) を透かし入り=bit1、残りを base=bit0 とし、
  i 行目 -> Flag の i ビット目、8bit/byte・各バイト上位ビットから、で復元。

実行:
    python3 solver.py            # 配布ファイルと同じディレクトリで
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

V = 512
BASE_SEED = 20260925
BASE_SIGMA = 2.0


def load_words(name):
    path = os.path.join(HERE, name)
    return open(path, encoding="utf-8").read()


def main():
    vocab = load_words("vocab.txt").split()
    assert len(vocab) == V, f"vocab.txt must have {V} words"
    index = {w: i for i, w in enumerate(vocab)}

    def encode(line):
        return [index[w] for w in line.split()]

    def load_texts(name):
        return [encode(l) for l in load_words(name).splitlines() if l.strip()]

    samples = load_texts("samples.txt")   # 全て透かし入り
    targets = load_texts("targets.txt")   # 分類対象

    # --- 公開 base モデル P_base(next|prev) を完全再現 ---
    logits = np.random.default_rng(BASE_SEED).normal(0, BASE_SIGMA, (V, V))

    def softmax(x):
        x = x - x.max(axis=-1, keepdims=True)
        e = np.exp(x)
        return e / e.sum(axis=-1, keepdims=True)

    base_probs = softmax(logits)

    # --- サンプルから遷移カウント -> 経験的透かし分布 ---
    counts = np.zeros((V, V))
    for ids in samples:
        for a, b in zip(ids, ids[1:]):
            counts[a, b] += 1
    n_prev = counts.sum(axis=1, keepdims=True)

    def classify(k):
        """平滑化擬似カウント k での LLR 分類。bit 列とスコアを返す。"""
        p_wm = (counts + base_probs * k) / (n_prev + k)
        log_ratio = np.log(p_wm / base_probs)
        scores = [sum(log_ratio[a, b] for a, b in zip(ids, ids[1:])) for ids in targets]
        # 最大ギャップで 2 群に分割
        order = sorted(range(len(scores)), key=lambda i: scores[i])
        gap, at = max(
            (scores[order[i + 1]] - scores[order[i]], i) for i in range(len(scores) - 1)
        )
        thr = (scores[order[at]] + scores[order[at + 1]]) / 2
        bits = [1 if s > thr else 0 for s in scores]
        return bits, scores

    bits, scores = classify(10.0)
    # 平滑化に対する頑健性チェック
    for k in (3.0, 30.0):
        assert classify(k)[0] == bits, f"分割が k={k} で不一致"

    # --- bit 列 -> バイト列 -> Flag ---
    flag = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for j in range(8):
            byte = (byte << 1) | bits[i + j]
        flag.append(byte)

    print(f"透かし入りと判定: {sum(bits)} / {len(bits)} 件")
    print("FLAG:", flag.decode("ascii"))


if __name__ == "__main__":
    main()
