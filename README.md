# いしかわ鉄道すごろく

石川県だけを舞台にした、鉄道すごろくのボードゲーム。ブラウザで遊べる。

**遊ぶ → https://sora3141.github.io/ishikawa-sugoroku/**

- 石川県内の実在の地名 341 駅・1578 マス。駅をタップすると、その土地の説明と物件が見られる
- サイコロで進んで物件を買い、目的地に一番乗りすると援助金がもらえる
- 雪の妖怪「ふぶき小僧」がいたずらをしにくる
- 盤面は Three.js で作ったジオラマ。季節で景色が変わる

## 地図の作り直し

駅のデータは `places/*.json`（地名・読み・市町・説明・物件）。
位置は国土地理院の住所検索で確かめている。

```bash
python3 tools/buildmap.py   # places/*.json → map.js
```

## 使っているもの

- [three.js](https://threejs.org/)（MIT License、`vendor/three-LICENSE.txt`）
