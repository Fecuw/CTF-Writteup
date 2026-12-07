# SimpleMaze

クソでか迷路の画像 `d4rkmaze.png` が渡される

![alt](./d4rkmaze.png)

手で解くのはだるすぎるので、そこらへんに落ちてた[迷路ソルバ](https://handasse.blogspot.com/2009/10/python-2.html)に投げる

...解けない

迷路の外側の白い余白（START / FINISH の文字とか下の説明文があるとこ）も道扱いになってて、外をぐるっと回られるっぽい

しゃーないので探索範囲を迷路の枠の中だけに絞れるようにして、白いピクセルだけBFSで辿るやつに書き直した → `maze_solver_fixed.py`

```bash
python3 maze_solver_fixed.py d4rkmaze.png \
  -s 20 441 \
  -g 3101 441 \
  --bounds 12 12 3106 455 \
  -o solve.png
```

![alt](./solve.png)

ルートが文字になってる `D4RK HOW WAS THE MAZE`

下に `d4rk hello world` は `d4rk{hello_world}` って書いてあるのでそれに合わせる

# flag
```
d4rk{HOW_WAS_THE_MAZE}
```
