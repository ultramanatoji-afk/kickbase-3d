# 3部版の説明と進行
復元タグ backup-guide-f5f726e。正式公開は実機承認待ち。個人用Cloudプレビューを使用。共有ラボの更新にはSitesの安全な認証環境が必要。

## 表示
[旧文言](results/guide/before.txt)・[新しい説明](results/guide/after.txt)
- 進塁順に排水溝と壁面を表示。壁面の色はタッチ位置の目印。通常の走者の到達点や当たり判定は変更しない。
- classifyPitch の幅と靴の優先判定、foulOutside の球半径を反映。前方の床を1タイル16分割で色分け。球の中心に応じた静的な目安で、後方打球やフェア確定後の履歴は図に含まない。三塁柱は衝突面を別表示。
- updateHitZones に対応する芝と葉を別表示。壁・柱・天井は同一ページで2.6秒ごとに巡回。最後に俯瞰する。
- 説明は停止し次へで送る。練習中は次へを無効化。終了時に色・追加メッシュ・イベントを解除。投球と守備、キックと走塁の処理は従来どおり。

## 検証
- node --test --test-isolation=none 24件成功。
- python tests/tutorial.py で16ページ順序、ボタン位置、停止、再試行、色復元、送球、帰塁、CPU復帰を確認。[テスト記録](results/guide/operations.txt)
- python tests/lesson_walk.py で Chromium 844×390 の実操作を確認。[塁とゾーン](results/guide/field.jpg)・[壁から練習まで](results/guide/play.jpg)
- 実機のSafari・タッチ操作は未確認。GitHub Actionsは該当コミットで確認する。
