# いしかわ鉄道すごろく

石川県だけを舞台にした、鉄道すごろくのボードゲーム。ブラウザで遊べる。

**遊ぶ → https://sora3141.github.io/ishikawa-sugoroku/**

- 石川県内の実在の地名 341 駅・1975 マス（海の上の航路 4 本をふくむ）。駅をタップすると、その土地の説明と物件が見られる
- サイコロで進んで物件を買い、目的地に一番乗りすると援助金がもらえる
- 雪の妖怪「ふぶき小僧」がいたずらをしにくる
- 盤面は Three.js で作ったジオラマ。季節で景色が変わる

## 地図の作り直し

駅のデータは `places/*.json`（地名・読み・市町・説明・物件）。
位置は国土地理院の住所検索で確かめている。
県の輪郭と湖は本物の形から作る（東西だけ 1.4 倍、能登島と湖は見やすいように 1.4〜2.5 倍）。

```bash
XS=1.4 python3 tools/geoterrain.py   # 県境・湖の形 → tools/terrain.json
S=2.6 python3 tools/buildmap.py      # places/*.json と terrain.json → map.js
```

## 音

BGM・ジングルの楽譜は `audio.js` の先頭に文字で書いてある（効果音の楽譜は `tools/audio_build.mjs`）。
これを MIDI にして、GarageBand（Logic）の楽器の音と、Apple の GM 音源で音のファイル（`audio/`）に書き出す。
ゲームは音のファイルを鳴らし、無い音・読めない音は Web Audio の合成音で鳴らす。

```bash
node tools/audio_build.mjs                  # 全部つくる（Mac が要る。swiftc・afconvert・GarageBand の音源を使う）
node tools/audio_build.mjs title spring     # 曲名・効果音名を選ぶ
node tools/audio_build.mjs --stems title    # 楽器ごとの音の大きさ（バランス確認）
```

`audio/midi/*.mid` は GarageBand で開ける（楽器を替えて書き出し直せる）。`tools/audition.html` はブラウザで聴くための一覧。
音づくりのうち、楽器の割り当ては `tools/audio_build.mjs` の `DEFAULT`・`STYLE`、ドラムは `KITS`・`SONG_KIT`。
サイコロの音は Logic の効果音素材「Small Wood Sticks」から1打ずつ切り出して使う（`CLACK`。素材そのものは入れていない）。

乗り物の曲は、本家のように急行の組（のと急行・かが特急・白山号＝`express`）と上の組（金箔ライナー・九谷流星号＝`liner`）の2曲で、カードで走るあいだだけ鳴る。
船の航路のマスの上では `sea`（3拍子）が何より先に鳴る。切りかえは `game.js` の `fieldMusic`・`RIDE_BGM`。

## 使っているもの

- [three.js](https://threejs.org/)（MIT License、`vendor/three-LICENSE.txt`）
- 県境：[dataofjapan/land](https://github.com/dataofjapan/land)（japan.geojson）
- 湖の形：© [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors（ODbL、`tools/lakes.json`）
