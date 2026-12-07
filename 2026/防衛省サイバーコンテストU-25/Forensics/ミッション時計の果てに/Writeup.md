# ミッション時計の果てに

衛星管制システム「ひもろぎ」に backdoor が紛れ込んでて、ミッション時計が上限に達したときだけ動くらしい
上限まで待つとか無理なので静的解析で中身を出す

配布は `himorogi`（ELF, static, stripped）と exe　中身は同じっぽい

動かすと管制画面が出て MISSION CLOCK が毎秒カウントアップする

```
 TLM-SEQ          : 0xfaa4
 MISSION CLOCK    : 0x00000000054a2fb4
```

## カウンタ探し

`0x%016lx` のフォーマット文字列から辿ると、カウンタはグローバル変数 `0x4a50d8`

```asm
4017af:  mov   0x4a50d8(%rip),%rax
4017b6:  add   $0x1,%rax
4017ba:  mov   %rax,0x4a50d8(%rip)
4017c1:  mov   0x4a50d8(%rip),%rax
4017c8:  cmp   $0xffffffffffffffff,%rax
4017cc:  jne   0x401740              ; -1 になるまでループ
```

ループの手前にショートカットもある

```asm
40172f:  mov   0x4a50d8,%rax
401736:  cmp   $-1,%rax
40173a:  je    0x4017d2              ; 上限なら backdoor 直行
```

`0x4017d2` からが復号処理で、`0x4a50d0`（TLM-SEQ）を鍵にして `.rodata` の暗号文（`0x47dda0`, 0xd4 バイト）を復号してる

じゃあ時計を `0xffffffffffffffff` にして飛ばせば終わり...と思ったら化ける

## 鍵が毎tick変わってる

TLM-SEQ も毎 tick 更新されてるので、上限に着いた時点の値じゃないとダメ　だるい

更新処理（`0x401780`〜`0x4017a8`）はビット置換して XOR するだけ

```
f(x) = bit_permute(x) ⊕ K
  bit i → bit perm[i]   (perm は 0x47de80 の 64 バイト表)
  K = 0x3d61108f81f034e3
```

| | 値 |
|---|---|
| TLM-SEQ 初期値 | `0x1e30cbb2d857f90b` |
| MISSION CLOCK 初期値 | `0x054a2fb1` |

回数は `N = 0xffffffffffffffff − 0x054a2fb1` でほぼ 2^64
ループで回すのは無理

でも置換 + XOR なので GF(2) 上のアフィン写像
行列の繰り返し二乗で log N 回で済む

```python
perm=[31,23,48,46,43,37,12,14,57,44,24,4,55,16,8,56,62,27,63,26,25,59,21,17,
      51,39,61,3,41,11,47,33,54,38,58,9,35,7,29,19,34,2,60,0,40,22,50,5,13,32,
      36,30,1,20,18,6,45,10,42,28,52,53,15,49]
K  = 0x3d61108f81f034e3
x0 = 0x1e30cbb2d857f90b
N  = (1<<64)-1 - 0x54a2fb1

P=[0]*64
for i in range(64): P[perm[i]] |= (1<<i)
def matvec(M,x):
    y=0
    for j in range(64):
        if bin(M[j]&x).count("1")&1: y|=1<<j
    return y
def matmul(A,B):
    R=[0]*64
    for j in range(64):
        acc=0; a=A[j]; k=0
        while a:
            if a&1: acc^=B[k]
            a>>=1; k+=1
        R[j]=acc
    return R

I=[1<<j for j in range(64)]
M,c=I[:],0
bM,bc=P[:],K
n=N
while n:
    if n&1:
        c=matvec(bM,c)^bc; M=matmul(bM,M)
    bc=matvec(bM,bc)^bc; bM=matmul(bM,bM)
    n>>=1
print(hex(matvec(M,x0)^c))   # 0x7e32aacd8b4db88f
```

到着時の TLM-SEQ は `0x7e32aacd8b4db88f`

## 復号は angr に丸投げ

復号ルーチンを読むのはだるいので、鍵だけ入れて angr で `0x4017d2` → `0x4018fa` まで走らせてバッファを読む

```python
import angr
proj = angr.Project("./himorogi", auto_load_libs=False)
proj.hook(0x40b490, angr.SIM_PROCEDURES['stubs']['ReturnUnconstrained']())

state = proj.factory.blank_state(addr=0x4017d2,
        add_options={angr.options.ZERO_FILL_UNCONSTRAINED_MEMORY,
                     angr.options.ZERO_FILL_UNCONSTRAINED_REGISTERS})
state.mem[0x4a50d0].uint64_t = 0x7e32aacd8b4db88f

simgr = proj.factory.simulation_manager(state)
simgr.explore(find=0x4018fa)
s = simgr.found[0]
print(s.solver.eval(s.memory.load(s.regs.r13, 0xd4), cast_to=bytes).split(b"\x00")[0].decode())
```

ZERO_FILL 付けないと未初期化レジスタがシンボリックになって詰まる　ここでちょっとハマった

```
>> 受信指令 [優先度: 最上位]
>>   1. 全送信系を停止せよ
>>   2. 地上局認証鍵を消去せよ
>>   3. 姿勢制御を無効化せよ
>> 認証符号: FLAG{predictable_state_breaks_the_key}
```

物騒

# flag
```
FLAG{predictable_state_breaks_the_key}
```
