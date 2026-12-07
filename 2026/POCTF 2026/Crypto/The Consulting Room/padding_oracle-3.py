import requests
import time
import sys
import os
import json

BASE_URL = "https://pointeroverflowctf.com"
TOKEN = "NCMtKEMaC6u6RpHSGBMXqkc3JPVe21kg"

URL = f"{BASE_URL}/challenges/consulting-room/oracle"
BLOCK_SIZE = 16

PROGRESS_FILE = "progress.txt"          # 完了済みブロックの保存先（再開用）
BLOCK_PROGRESS_FILE = "block_progress.json"  # 現在解読中ブロックのバイト単位の途中経過

session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
})

# ---- 進捗計測用のグローバル状態 ----
_start_time = time.time()
_request_count = 0


def _log(msg: str):
    elapsed = time.time() - _start_time
    rate = _request_count / elapsed if elapsed > 0 else 0
    print(f"[{elapsed:7.1f}s | req={_request_count:5d} | {rate:5.1f} req/s] {msg}", flush=True)


def save_block_progress(block_index: int, intermediate: bytearray, pad_done: int):
    with open(BLOCK_PROGRESS_FILE, "w") as f:
        json.dump(
            {"block_index": block_index, "intermediate": list(intermediate), "pad_done": pad_done},
            f,
        )


def load_block_progress():
    if not os.path.exists(BLOCK_PROGRESS_FILE):
        return None
    with open(BLOCK_PROGRESS_FILE) as f:
        return json.load(f)


def clear_block_progress():
    if os.path.exists(BLOCK_PROGRESS_FILE):
        os.remove(BLOCK_PROGRESS_FILE)


def is_valid_padding(c_mod: bytes, c_target: bytes) -> bool:
    global _request_count
    record = (c_mod + c_target).hex()

    backoff = 1
    while True:
        response = session.post(URL, json={"record": record}, timeout=10)
        _request_count += 1

        if response.status_code == 429:
            _log("429 rate limited -> sleep 60s")
            time.sleep(60)
            continue

        if response.status_code >= 500:
            _log(f"{response.status_code} server error -> retry in {backoff}s")
            time.sleep(backoff)
            backoff = min(backoff * 2, 30)
            continue

        try:
            data = response.json()
        except ValueError:
            _log(f"non-JSON body (status={response.status_code}) -> retry in {backoff}s")
            time.sleep(backoff)
            backoff = min(backoff * 2, 30)
            continue

        backoff = 1

        padding = data.get("padding")
        if padding not in ("valid", "invalid"):
            raise ValueError(f"Unexpected response: {response.status_code} {response.text}")

        return padding == "valid"


def decrypt_block(c_prev: bytes, c_target: bytes, is_valid_padding, block_label: str = "",
                   block_index=None, intermediate=None, start_pad: int = 1) -> bytes:
    """1ブロック分の平文を復元する（PKCS#7想定・学習用）

    block_index / intermediate / start_pad を渡すと、前回バイト単位で
    保存した途中経過（block_progress.json）から再開できる。
    """
    if intermediate is None:
        intermediate = bytearray(BLOCK_SIZE)
    else:
        intermediate = bytearray(intermediate)

    for pad in range(start_pad, BLOCK_SIZE + 1):
        idx = BLOCK_SIZE - pad
        crafted_prev = bytearray(BLOCK_SIZE)

        for k in range(idx + 1, BLOCK_SIZE):
            crafted_prev[k] = intermediate[k] ^ pad

        found = None
        for guess in range(256):
            crafted_prev[idx] = guess
            if is_valid_padding(bytes(crafted_prev), c_target):
                if pad == 1 and idx - 1 >= 0:
                    test_prev = bytearray(crafted_prev)
                    test_prev[idx - 1] ^= 0xFF
                    if not is_valid_padding(bytes(test_prev), c_target):
                        continue
                found = guess ^ pad
                break

        if found is None:
            raise ValueError(f"{block_label} 位置 {idx} の中間値を特定できませんでした")

        intermediate[idx] = found
        partial_pt = bytes(intermediate[i] ^ c_prev[i] for i in range(idx, BLOCK_SIZE))
        _log(f"{block_label} byte {idx:2d}/15 done -> pad={pad:2d} guess=0x{found ^ pad:02x} "
             f"partial={partial_pt!r}")

        # バイト1つ特定するたびに保存。Ctrl+Cや落ちた場合もここまでは残る。
        if block_index is not None:
            save_block_progress(block_index, intermediate, pad)

    return bytes(intermediate[i] ^ c_prev[i] for i in range(BLOCK_SIZE))


def strip_pkcs7(data: bytes) -> bytes:
    pad_len = data[-1]
    if pad_len < 1 or pad_len > BLOCK_SIZE:
        raise ValueError(f"不正なパディングです: {pad_len}")
    if data[-pad_len:] != bytes([pad_len]) * pad_len:
        raise ValueError("パディングが一致しません")
    return data[:-pad_len]


def decrypt_ciphertext(ciphertext: bytes, is_valid_padding) -> bytes:
    """IVを含む暗号文全体（16byte区切り）を復号する"""
    if len(ciphertext) % BLOCK_SIZE != 0 or len(ciphertext) < 2 * BLOCK_SIZE:
        raise ValueError("暗号文の長さが不正です（IV+1ブロック以上が必要）")

    blocks = [ciphertext[i:i + BLOCK_SIZE] for i in range(0, len(ciphertext), BLOCK_SIZE)]
    total_blocks = len(blocks) - 1

    # progress.txt が残っていれば読み込んで、解けていないブロックからだけ再開する
    plaintext_blocks = []
    start_i = 1
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "rb") as f:
            saved = f.read()
        n_saved_blocks = min(len(saved) // BLOCK_SIZE, total_blocks)
        if n_saved_blocks > 0:
            plaintext_blocks = [
                saved[j * BLOCK_SIZE:(j + 1) * BLOCK_SIZE] for j in range(n_saved_blocks)
            ]
            start_i = 1 + n_saved_blocks
            _log(f"resume: {n_saved_blocks}/{total_blocks} blocks は保存済み。"
                 f"block {start_i} から再開します")

    for i in range(start_i, len(blocks)):
        c_prev = blocks[i - 1]
        c_target = blocks[i]
        label = f"[block {i}/{total_blocks}]"

        # このブロックの途中経過(block_progress.json)が残っていれば、そこから再開
        intermediate = None
        start_pad = 1
        bp = load_block_progress()
        if bp is not None and bp.get("block_index") == i:
            intermediate = bp["intermediate"]
            start_pad = bp["pad_done"] + 1
            _log(f"{label} resume mid-block (pad={start_pad} から再開, "
                 f"{bp['pad_done']}/16 バイト済み)")

        _log(f"{label} start")
        block_pt = decrypt_block(
            c_prev, c_target, is_valid_padding, block_label=label,
            block_index=i, intermediate=intermediate, start_pad=start_pad,
        )
        plaintext_blocks.append(block_pt)
        _log(f"{label} done -> {block_pt!r}")

        # ブロックが完了したので、バイト単位の途中経過ファイルは不要になる
        clear_block_progress()

        # 完了済みブロックをファイルに保存（落ちても再開しやすいように）
        with open(PROGRESS_FILE, "wb") as f:
            f.write(b"".join(plaintext_blocks))

    return b"".join(plaintext_blocks)


if __name__ == "__main__":
    ciphertext_hex = (
        "1ce0201d6da0b089b61a46a071f7c6587a462cf98ae09717b7f7fadf5abb3ef"
        "65046a721d7140b208d0f26aecdd27a9fd0e7334a3ca2ca90dc429be9a641d9"
        "b68e39a0d0c4316abf68456555713261f0"
    )
    ciphertext = bytes.fromhex(ciphertext_hex)
    _log(f"ciphertext length: {len(ciphertext)} bytes ({len(ciphertext)//BLOCK_SIZE} blocks incl. IV)")

    try:
        raw_plaintext = decrypt_ciphertext(ciphertext, is_valid_padding)
    except Exception:
        _log("!! エラーで中断しました。progress.txt に途中結果まで保存済みです。")
        raise

    _log(f"raw plaintext (with padding): {raw_plaintext!r}")

    plaintext = strip_pkcs7(raw_plaintext)
    _log(f"plaintext: {plaintext!r}")
    try:
        print(f"[+] decoded: {plaintext.decode()}")
    except UnicodeDecodeError:
        pass
