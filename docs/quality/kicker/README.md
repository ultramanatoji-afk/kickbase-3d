# G キッカー視点の配置

基準は v4.7.2（879dc42）。検証版は [v4.7.3-dev](https://kickbase-v4-lab.energeticgoldfinch256.chatgpt.site/)。

通常の縦画面では、左下のパネルを139×88から111×68 CSS pxに縮小。横画面の小型端末では129×82から111×68に縮小した。判定は13px、BSOは12px、ランプは直径10pxを維持する。ダイヤモンドと3行の余白を整理し、短い画面では操作パッド手前の余白を使う。スペースが足りない場合は左上へ退避する。キック練習も同じパネルを使い、フィールド説明と投球練習には表示しない。

背の高い端末では、パネルを消しても左右のクロックスが見切れていた。キッカー画面の描画領域の高さに画面幅の115%という上限を設定し、余白を上下に配分した。画角・カメラの位置や向き・3Dモデル・物理判定は変更していない。毎フレームの処理は追加していない。

## 実際のゲーム画面

PlaywrightのChromiumで撮影した。実機の撮影結果とは区別する。

|CSS px|v4.7.2|検証版|キック練習|
|---|---|---|---|
|320x568|[変更前](cpu-320x568-before.png)|[変更後](cpu-320x568-after.png)|—|
|375x667|[変更前](cpu-375x667-before.png)|[変更後](cpu-375x667-after.png)|[練習](lesson-375x667-after.png)|
|390x844|[変更前](cpu-390x844-before.png)|[変更後](cpu-390x844-after.png)|[練習](lesson-390x844-after.png)|
|844x390|[変更前](cpu-844x390-before.png)|[変更後](cpu-844x390-after.png)|[練習](lesson-844x390-after.png)|
|430x932|[変更前](cpu-430x932-before.png)|[変更後](cpu-430x932-after.png)|—|
|932x430|[変更前](cpu-932x430-before.png)|[変更後](cpu-932x430-after.png)|—|
|768x1024|[変更前](cpu-768x1024-before.png)|[変更後](cpu-768x1024-after.png)|—|
|1024x768|[変更前](cpu-1024x768-before.png)|[変更後](cpu-1024x768-after.png)|[練習](lesson-1024x768-after.png)|
|820x1180|[変更前](cpu-820x1180-before.png)|[変更後](cpu-820x1180-after.png)|—|
|1180x820|[変更前](cpu-1180x820-before.png)|[変更後](cpu-1180x820-after.png)|—|

## 検査

リポジトリのルートで `python tests/kicker_layout.py --compare` を実行する。v4.7.2のタグが必要。初回と同じランダムシードの試合画面を再描画し、投球前に撮影する。各ブラウザで、スマートフォン11サイズとタブレット6サイズの縦横およびブラウザのツールバーなどを考慮した6サイズ、計40サイズを検査する。

左右のモデルの外接箱と10マスの判定帯の四隅を実際のカメラで投影し、これらすべてを囲う矩形とUIの間隔を測る。判定の文字領域・BSO・走者ランプ・ゲージ・パッドの重なりも検出する。ローカルChromiumの旧版CPU戦で矩形とパネルの重なりが7条件、靴の外接箱の見切れが8条件。変更後はCPU戦・練習・オンライン両役の画面、計160条件でどちらも0件。パネルとの最小間隔は9.8px、画面端との最小間隔は12.8pxだった。

オンラインの配置検査は通信を模擬して各役の表示を確認する。実通信の試験、WebKitとFirefoxを含む回帰結果は[開発ブランチのActions](https://github.com/ultramanatoji-afk/kickbase-3d/actions/workflows/tests.yml?query=branch%3Adevelop%2Fkicker-hud)を参照。iPhone・iPadの実機でのセーフエリアや文字拡大設定の確認は未実施。
