# KICKBASE 開発手順

## 着手と公開

- 作業前に `git fetch origin --tags`、`git status -sb`、`git diff origin/main --stat` を確認する。公開元は main。配信版、リリースタグ、最新の main が異なる場合は差分を調べ、復元用のコミットを記録する。
- [開発記録](docs/online-engine-progress.md) と [要望・不具合管理表](docs/quality/tracker.md) を確認する。古い作業ブランチを現在の公開版とみなさない。専用ブランチで進め、進行中の修正を失わないようにする。
- 実装、自動試験、実機確認、正式公開を別々に記録する。修正には最新の期待動作を再現するテストを追加する。失敗した試験を無効化したり、実装に合わせて条件を緩めたりしない。
- 独立検証サイトと GitHub Pages の配信先を区別する。正式公開は実機確認とユーザーの明示承認後。履歴の強制上書き、許可のない Pages 設定変更、認証情報や対戦招待 URL の保存は禁止。
- HTML、モジュール参照、サービスワーカー、招待の版と対応テストを照合する。push 後は Actions の SHA、各ジョブ、実際に実行されたステップを確認する。公開時は配信ファイルとキャッシュの切り替えを確認する。

## 守る動作

- 3・5・7回制、延長、攻守交代、得点と判定、選手能力、打順と配置、AI、3球種、キック、走塁と回避、送球、ダブルプレー、タッチアップ、地形、画質、カメラ、スマホ操作、招待、PWA、CPU対戦を保つ。
- 打席記録と最後のプレー表示を区別する。安打確定後の走塁アウトで H を取り消さない。試合記録は正式終了時のみ確定する。実ユーザーデータや課金設定を変更しない。
- 正式な判定はホストが行う。受信処理で描画を進めない。結果の二重適用、別プレーの混入、時間倍率による追いつき、当たり判定の拡張を禁止する。チェックポイントに Three.js のシーングラフを保存しない。

## 検証

Node 24、Python 3、Playwright と Chromium を使用する。リポジトリ直下で実行する。依存ファイルはリポジトリ外に置く。

```sh
node --test --test-isolation=none
python -m pip install playwright
mkdir -p ../bench
cp vendor/three.*.js ../bench/
export CHROME="$(command -v chromium || command -v google-chrome)"
python tests/scoring.py
python tests/outcomes.py
python tests/tutorial.py
python tests/pitch_layout.py
python tests/network.py
python tests/browser.py
```

- 全ジョブと依存関係は [.github/workflows/tests.yml](.github/workflows/tests.yml) に従う。作業ブランチが push 対象か確認する。リリース比較には対象タグを含む履歴が必要。比較手順は [品質報告](docs/quality/README.md) を参照。
- ICE 候補を取得できる環境で RTC 試験を行う。成績の書き込み試験は demo-kickbase の Auth・RTDB エミュレーターに限定する。
- 実通信を許可された場合のみ、開発ブランチの push メッセージに `[live-room]` で一時ルームの切替試験、`[two-machines]` で別 VM 対戦を指定する。後者は通常チェックアウト版で、`[lab-pair]` を加えると独立検証サイト、`[stable-pair]` では正式サイトを使用する。先に配信版と tests/remote.py の期待版を照合する。
