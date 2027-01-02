# 要望・不具合管理表

公開承認済みの [v4.8.1](https://github.com/ultramanatoji-afk/kickbase-3d/tree/v4.8.1) と [公開用試験](https://github.com/ultramanatoji-afk/kickbase-3d/actions/workflows/tests.yml?query=branch%3Arelease%2Fv4.8.1)。検証先は [独立検証環境](https://kickbase-v4-lab.energeticgoldfinch256.chatgpt.site/)。過去版の公開と今回の実機確認を区別する。試験名は tests/ 以下を指す。

|修正要望|対象コード|実装状況|自動テスト状況|実機確認状況|公開状況|残存課題|対応コミット|
|---|---|---|---|---|---|---|---|
|[ストライク説明の重複](pocket/README.md)|highlight・startPitchDemo・drawPitch|位置、コース、接地回数を分離|tutorial・lesson_walk・lesson_layout 合格|未確認|正式版 v4.8.1|実機で接地回数の読みやすさを確認|8c3a729|
|[タイル上の空洞単打と強調位置](pocket/README.md)|pocketBounds・updateBall・recordLane|両壁の間の開口部と既存の停止条件を共用|pocket 17件・outcomes・live 合格|未確認|正式版 v4.8.1|実機で開口部の見え方を確認|8c3a729|
|チュートリアル変更後の試験用チームの変化|lesson_match.py|試験だけで編成直前の乱数を固定|旧版と同じ171球・8対3で完了|対象外|テストのみ|選手生成本体は変更なし|cc7c412|
|[4章の構成と練習](tutorial/README.md)|index.html titleLearn・show・exit|31ページと任意の再挑戦|tutorial・lesson_walk・lesson_layout 合格|未確認|正式版 v4.8.1|実機での読みやすさ|c2bd6c2|
|練習の反復時に走者の形状が残る|index.html releaseModels・exit|練習用の形状と材質を解放|tutorial の反復試験合格|未確認|正式版 v4.8.1|長時間の端末負荷|develop/tutorial-four|
|投球の重なりとバウンド実演|delivery・drawPitch|中央・外・靴、横から2回と3回|tutorial・tile_alignment 合格|未確認|正式版 v4.8.1|実機での見え方|c2bd6c2|
|空洞と植栽の強調、走塁アウトのタイミング|settledInPocket・recordLane・drawLane|成立条件を共用、対象を水色に統一|tutorial 合格|未確認|正式版 v4.8.1|実機の縦横切り替え|c2bd6c2|
|走塁だけの反復練習|setupRun・tickThrow|進塁・帰塁・回避|pitch_run・lesson_match 合格|未確認|正式版 v4.8.1|実機での回避の操作感|c2bd6c2|
|[攻守全員を裸足にする](barefoot/README.md)|index.html makePlayer3D・bareFoot|共通モデルで対応|barefoot・400打席比較合格|未確認|正式版 v4.8.1|実機での見え方|develop/barefoot|
|[G キッカー視点の靴の見切れ](kicker/README.md)|index.html #gameHud・#stage|キッカー用配置を共通化|Chromium・WebKit・Firefox 480条件合格|未確認|正式版 v4.7.3|実機の縦横・拡大設定|f71672f|
|A 速度と予測の重なり|index.html pitchSettings・pitchForecast|3行に分離|合格 pitch_layout・pitch_ui|未確認|正式版 v4.7.2|端末の文字設定とセーフエリア|25941fd / da27752|
|B 最高速の表示|releaseSpeed・refreshForecast|投手と選択球種の上限を100%表示|合格 pitch_layout・pitch_flight・pitch_ai|未確認|正式版 v4.7.2|実際の操作感|25941fd|
|C 安打後のアウト上書き|finishPlate・scoreField・holdBall|記録と表示を分離|合格 scoring・outcomes|未確認|正式版 v4.7.2|両画面で第三アウトを確認|25941fd|
|D 二塁横の空洞|finishStoppedHit・updateBall・finishHitResult|成立した空洞単打を優先|合格 outcomes・再生比較|未確認|正式版 v4.7.2|自然な打球で確認|25941fd|
|E 演出と常時表示の不一致|CALL_TEXT・callText・flash・updateHud|判定表記を共通化|合格 outcomes・dodge・rooms|未確認|正式版 v4.7.2|端末ごとの表示時間|25941fd|
|F 説明と練習の差|titleLearn・resultCaption|既存ページ内を更新|合格 tutorial・lesson_walk|未確認|正式版 v4.7.2|実機で通し確認|25941fd|
|別 VM の招待再試行で編成画面を見落とす|tests/remote.py|有効な再試行だけを選択|検証サイトで参加順を逆転して開始・退出を確認|未確認|試験のみ|CIの結果を各 SHA で確認|[変更履歴](https://github.com/ultramanatoji-afk/kickbase-3d/commits/develop/quality-v4.7.2/tests/remote.py)|
|旧キャッシュが残る|sw.js・profile.mjs|シェル版と参照版を更新|合格 browser・quality_upgrade|未確認|正式版 v4.7.2|実機の既存インストールを確認|25941fd / da27752|

## 過去の不具合と回帰監視

|修正要望|対象コード|実装状況|自動テスト状況|今回の実機確認|旧版の公開状況|残存課題|対応コミット|
|---|---|---|---|---|---|---|---|
|CPU試合開始時の認証失敗|prepareCpuRecords・lineupStart|維持|合格 start_ui・compat・cpu_full_ui|未確認|公開済|端末のオフライン起動|1be8167|
|通信断の片側進行・招待共有|connectionPaused・openNetwork|維持|合格 reconnect・live・remote|未確認|公開済|実回線の移動|c2b0386 / 6257dd1|
|試合終了・途中退出・二重送信|gameSet・spark.mjs|維持|合格 records_browser・team.test|未確認|公開済|本番データは検証に使わない|5fa86b3|
|回避・帰塁・WALK表示|changeRun・stepRunner・finalizeCall|維持|合格 dodge・scoring|未確認|公開済|端末のタッチ感|3bfa58c|
|配球の緩急・予測値|launchPitch・previewPitch|維持|合格 pitch_rates・pitch_ai|未確認|公開済|配球別の長期傾向|d060809|
|投手の偏り・10マス境界|makeTeams・classifyPitch|維持|合格 pitcher_pool・strike_zone・tile_alignment|未確認|公開済|端末での視認性|3ec932e / cc77ed0|
|ゲストの動きと復帰|fixedStep・renderOnline・restoreState|維持|合格 network・motion・defense|未確認|公開済|障害重畳時の一時的な位置差は旧版と同じ|667bb1a / 25941fd|

## 保留・対象外

- データ引き継ぎと部屋番号検索は保留。安全な本人確認とプライバシー保護の設計を別途要する。
- 個人成績・打席履歴の復活、オリジナル選手、魔法カード、イベントモードは対象外。新規仕様の承認なしに追加しない。
- 正式版の配信状況は [Pages のビルド](https://github.com/ultramanatoji-afk/kickbase-3d/actions/workflows/pages/pages-build-deployment) と配信ファイルで確認する。実機結果は自動検証と区別する。
