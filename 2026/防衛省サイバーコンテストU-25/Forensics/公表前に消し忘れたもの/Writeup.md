# 公表前に消し忘れたもの

公表前の Word 文書 `training_report.docx` から消し忘れた情報を探せ

docx はただの zip なので解凍

```bash
unzip training_report.docx -d training_report
ls training_report/word
_rels  comments.xml  document.xml  fontTable.xml  numbering.xml  settings.xml  styles.xml  ...
```

`comments.xml` がある　コメント残ってんじゃん

```
この段落、まだ修正が反映されていない気がします。公表前に、内部限定の記載が残っていないか確認してください。
```

露骨すぎる　コメントが付いてる段落を `document.xml` で見る

```xml
<w:commentRangeStart w:id="0"/>
<w:r><w:t>今回の教育訓練には、多数の隊員及び車両が参加し、実践的な技能の向上を図った。</w:t></w:r>
<w:r><w:rPr><w:vanish/></w:rPr>
  <w:t>(内部メモ: 本訓練の内部呼称コードはU0lMRU5UX1BIT0VOSVg=。対外資料では出さないこと。差し替え漏れに注意。)</w:t></w:r>
<w:commentRangeEnd w:id="0"/>
```

`<w:vanish/>` で隠し文字にしてるだけ　Wordで開いても見えないけど中には普通に残ってる

最後の段落にも隠し文字で `(メモ: IRON CRANE、記入者: 広報班、9/21)` があるけど、コメントが指してるのは上の方なのでこっちはたぶんダミー

base64 っぽいのでデコード

```bash
echo U0lMRU5UX1BIT0VOSVg= | base64 -d
SILENT_PHOENIX
```

# flag
```
FLAG{SILENT_PHOENIX}
```
