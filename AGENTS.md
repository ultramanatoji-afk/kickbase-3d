# KICKBASE 開発手順

- 作業先は develop/online-engine-v4。main は公開版 v2.9.2。明示承認までマージ、Pages 設定変更、公開、正式版への昇格は禁止。v3.0.0 は基準にしない。
- 変更前に git fetch origin、git status -sb、git diff origin/main --stat で確認する。履歴の上書き、機密情報の追加、認証トークンや招待URLの記録は禁止。
- 7回制、延長、攻守交代、得点と判定、選手能力、打順・配置、AI、3球種、キック、走塁、送球、ダブルプレー、タッチアップ、地形・衝突、画質、カメラ、スマホ操作、招待、PWA、CPU対戦を保つ。
- 同期の正式決定権はホスト。受信処理で描画を進めない。結果の二重適用、過去プレーの混入、時間倍率による追いつき、当たり判定の拡張を禁止。チェックポイントに Three.js のシーングラフを保存しない。
- 不合格の試験を無効化・緩和しない。開発版は 4.0.0-dev。RC は必須実装・自動検証後。正式版は実機検証と承認後。HTML、通信、モジュールURL、SW、テストの版を合わせる。
- docs/online-engine-progress.md から再開し、設計、テスト記録、残課題を更新する。push 後は Actions の対象 SHA、ジョブとステップを確認する。

## テスト

Node 24、Python 3、Chromium、Playwright。リポジトリ直下で実行する。ブラウザ用ライブラリはリポジトリ外へ取得する。

```sh
node --test --test-isolation=none
python -m pip install playwright
mkdir -p ../bench
for file in three.module.js three.core.js; do
  curl --retry 3 -fsSL "https://cdn.jsdelivr.net/npm/three@0.187.0/build/$file" -o "../bench/$file"
done
export CHROME="$(command -v chromium || command -v google-chrome)"
python tests/browser.py
python tests/network.py
python tests/compare.py
```

compare.py は e5c19ce の履歴が必要。browser.py の RTC はローカル ICE 候補を得られる環境で実行。tests/firebase.py は実サービスに匿名ログインし新規ルームを作成・削除する手動統合試験。実サービスの試験を許可された場合だけ実行し、常設CIには入れない。
