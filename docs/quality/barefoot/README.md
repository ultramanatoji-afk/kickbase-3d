# 裸足の選手モデル

v4.7.3（ed69e0e）から、選手全員の靴・靴下を外した。足首、甲、かかと、左右それぞれの指を共通モデルに描き、膝の動きに追従させる。キック判定用の基準点 `shoeG` とフィールドのクロックスは従来どおり。比較画像は Chromium でゲーム内のモデルに撮影用カメラを近づけたもの。通常プレイの視点は変えていない。

|変更前|変更後|
|---|---|
|![キッカーの変更前](before-bat.png)|![キッカーの変更後](after-bat.png)|
|投手の足元|野手|
|![投手](after-front.png)|![野手](after-field.png)|
|キック中|走者|
|![キック](after-kick.png)|![走者](after-run.png)|

## 比較方法

`python tests/barefoot.py` で攻守、オンライン用の走者、チュートリアル用のモデルを計12体確認。チームの全能力値、乱数の状態、キック動作の121時点で左右の接触基準点と蹴り足の速度が一致した。以下の試験でも同じ乱数を用い、10条件各40打席の全記録がバイト単位で一致した。

```sh
python tests/balance.py v4.7.3 40 /tmp/before.jsonl
python tests/balance.py current 40 /tmp/after.jsonl
cmp /tmp/before.jsonl /tmp/after.jsonl
```
