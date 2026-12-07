import requests
import time

BASE_URL = "https://pointeroverflowctf.com"
TOKEN = "NCMtKEMaC6u6RpHSGBMXqkc3JPVe21kg"

URL = f"{BASE_URL}/challenges/consulting-room/oracle"
BLOCK_SIZE = 16

session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
})


def is_valid_padding(c_mod: bytes, c_target: bytes) -> bool:
    record = (c_mod + c_target).hex()

    backoff = 1
    while True:
        response = session.post(URL, json={"record": record}, timeout=10)

        if response.status_code == 429:
            time.sleep(60)
            continue

        if response.status_code >= 500:
            # 一時的なサーバーエラー。指数バックオフしつつリトライ
            time.sleep(backoff)
            backoff = min(backoff * 2, 30)
            continue

        # 400でも {"padding": "invalid"} が返ってくる実装なので、
        # ステータスコードでは判定せず、まずJSONとしてパースを試みる
        try:
            data = response.json()
        except ValueError:
            # 空ボディ・非JSONなど → 一時的な異常とみなしてリトライ
            time.sleep(backoff)
            backoff = min(backoff * 2, 30)
            continue

        backoff = 1  # 成功したらバックオフをリセット

        padding = data.get("padding")
        if padding not in ("valid", "invalid"):
            raise ValueError(f"Unexpected response: {response.status_code} {response.text}")

        return padding == "valid"
    
def decrypt_block(c_prev: bytes, c_target: bytes, is_valid_padding) -> bytes:
    """1ブロック分の平文を復元する（PKCS#7想定・学習用）"""
    intermediate = bytearray(BLOCK_SIZE)

    for pad in range(1, BLOCK_SIZE + 1):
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
            raise ValueError(f"位置 {idx} の中間値を特定できませんでした")
        intermediate[idx] = found

    return bytes(intermediate[i] ^ c_prev[i] for i in range(BLOCK_SIZE))


def strip_pkcs7(data: bytes) -> bytes:
    pad_len = data[-1]
    if pad_len < 1 or pad_len > BLOCK_SIZE:
        raise ValueError("不正なパディングです")
    if data[-pad_len:] != bytes([pad_len]) * pad_len:
        raise ValueError("パディングが一致しません")
    return data[:-pad_len]


def decrypt_ciphertext(ciphertext: bytes, is_valid_padding) -> bytes:
    """IVを含む暗号文全体（16byte区切り）を復号する"""
    if len(ciphertext) % BLOCK_SIZE != 0 or len(ciphertext) < 2 * BLOCK_SIZE:
        raise ValueError("暗号文の長さが不正です（IV+1ブロック以上が必要）")

    blocks = [ciphertext[i:i + BLOCK_SIZE] for i in range(0, len(ciphertext), BLOCK_SIZE)]

    plaintext = b""
    for i in range(1, len(blocks)):
        c_prev = blocks[i - 1]
        c_target = blocks[i]
        plaintext += decrypt_block(c_prev, c_target, is_valid_padding)

    return strip_pkcs7(plaintext)


if __name__ == "__main__":
    # ここに実際の暗号文(hex)を入れる。
    # 取得方法はチャレンジ側の仕様次第（例: ログイン時の Cookie、
    # 別エンドポイントからの GET レスポンスなど）。
    ciphertext_hex = "1ce0201d6da0b089b61a46a071f7c6587a462cf98ae09717b7f7fadf5abb3ef65046a721d7140b208d0f26aecdd27a9fd0e7334a3ca2ca90dc429be9a641d9b68e39a0d0c4316abf68456555713261f0"
    ciphertext = bytes.fromhex(ciphertext_hex)

    plaintext = decrypt_ciphertext(ciphertext, is_valid_padding)
    print(plaintext)