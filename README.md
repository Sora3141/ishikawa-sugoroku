# いしかわ鉄道すごろく

石川県だけを舞台にした、鉄道すごろくのボードゲーム。ブラウザで遊べる。

**遊ぶ → https://sora3141.github.io/ishikawa-sugoroku/**

- 石川県内の実在の地名 341 駅・1975 マス（海の上の航路 4 本をふくむ）。駅をタップすると、その土地の説明と物件が見られる
- 既存のゲームや鉄道会社とは関係のない、非公式の個人制作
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

## 盤の模型

駅・木・町の家とビル・名所・マス・線路・湖岸・乗り物・鼓門・山々・ふぶき小僧は、Blender（画面なしの `blender -b`）で一から作った模型（`models/`）。
レシピは `tools/blender/<名前>_mini.py`。盤（`board3d.js`）がコードで作った形を、`models3d.js` があとから差しかえる（乗り物・ふぶき小僧は `board3d.js` の中）。読めなければコードの形のまま。
金沢駅の鼓門（`tsuzumimon_mini.py`）は本物の写真で形を確かめた：平たい板が右まわり・左まわりに斜めに交わる格子の柱 2 本（下が太い鼓の形）、柱の上に外へ広がる木のブロック 3 段、左右のはしが反り上がる格天井の屋根（上は金属板）、丸い石の台。もてなしドームは縦に高くして、ガラスが門の屋根のうしろにとどくようにした（`?tsuzumi=old` でコードの鼓門）。
山々（`mountains_mini.py`）は、起伏の地面を作るときに高さの表 `models/mountains/mountains_height.js` を使い、尾根と沢の細かい形を `mountains_mini.glb` でかぶせる（`board3d.js` の「起伏」の節。`?mountains=old` で前の丸い山）。
山はだの色は、まわりとの高さの差（へこみ具合）で尾根を明るく黄みに、谷を暗く青みにする。雪は画素ごとに雪線からの距離で決め、谷ほど下まで残す。山の模型はいつも格子の地面の上にのせる（`?ridges=old` で前のまま）。
平地の地面の絵（`flat_tex.py` → `models/flat/`）は草地（植毛した草のマット）・田んぼ・砂浜と湖岸の砂・海の波頭。灰色の絵に盤が季節の色をかける（`?flat=old` で前の絵）。
白米千枚田は海へ下る斜面に置く。場所を起伏より先に決め、扇のかなめを中心にした輪の坂（段の内側のふちを通る）と、かなめのうしろの森の丘を起伏に足す。模型は縦に 1.9 倍（`board3d.js` の `TANADA`。`?senmaida=old` で前の平らな場所）。
ふぶき小僧（`fubuki_mini.py`）は胴・頭・左右の腕を別の部品にし、それぞれの原点を回す軸にした（骨なし。動きは今のまま `board3d.js`）。顔は表情の絵を頭のまん中からの向きで貼る。`?fubuki=old` で前の模型。

```bash
blender -b --factory-startup --python tools/blender/landmarks_mini.py -- --out models/landmarks
```

## 音

BGM・ジングル・効果音は `tools/sound/` の Python で作って、音のファイル（`audio/`）に書き出す。楽譜は `tools/sound/songs/`（書き方は `tools/sound/score.py` の先頭）。
楽器は Logic・GarageBand の録音（ピアノ・弦・木管・金管・生ドラムなど。楽器の定義ファイル .exs を自分で読む）と、Apple の GM 音源。
パートごとに EQ・左右・残響をかけて混ぜ、全体を仕上げて（BGM -16・ジングル -14 LUFS、ピーク -1.5 dBTP）AAC にする。
BGM は前奏を1回鳴らしたあと、本編がくり返す（`audio/manifest.json` の `loopStart`）。ジングルは `duck` 秒まで BGM を小さくする。
ゲームは音のファイルを鳴らし、無い音・読めない音は `audio.js` の楽譜から Web Audio の合成音で鳴らす（前の版の旋律）。

```bash
python3 tools/sound/build.py                 # 全部つくる（Mac が要る。afconvert・swiftc・Logic / GarageBand の音源。Python は numpy・scipy）
python3 tools/sound/build.py spring coin     # 名前を選ぶ（BGM とジングルの両方にある storm は、ジングルを jingle/storm と書く）
python3 tools/sound/build.py --wav spring    # 確かめ用に WAV だけ（audio/ は書きかえない）
python3 tools/sound/check.py --notes spring  # 楽譜の検査（和音とぶつかる長い音・音域・録音がなくて鳴らない音）
```

`audio/midi/*.mid` は GarageBand で開ける（パートごとのトラック）。`tools/audition.html` は試聴の一覧（作業フォルダで `python3 -m http.server 8931 --bind 127.0.0.1` を動かして開く。作り直す前の音ともくらべられる）。
効果音（`tools/sound/songs/sfx.py`）は、Logic の効果音素材（Small Wood Sticks・Droplets・The Bell Tree）からの切り出しと、楽器の音と、金属・紙・風の合成を重ねて作る（素材そのものは入れていない）。

乗り物の曲は、急行の組（のと急行・かが特急・白山号＝`express`）と上の組（金箔ライナー・九谷流星号＝`liner`）の2曲で、カードで走るあいだだけ鳴る。
船の航路のマスの上では `sea`（8分の6拍子）が何より先に鳴る。切りかえは `game.js` の `fieldMusic`・`RIDE_BGM`。

## 使っているもの

- [three.js](https://threejs.org/)（MIT License、`vendor/three-LICENSE.txt`）
- 県境：[dataofjapan/land](https://github.com/dataofjapan/land)（japan.geojson）
- 湖の形：© [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors（ODbL、`tools/lakes.json`）
