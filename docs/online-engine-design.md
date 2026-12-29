# オンライン対戦の設計と原因分析

最新版は [RC 検証記録](rc-verification.md) を参照。以下は開発途中の記録。

対象は GitHub の v2.9.2（e5c19ce）。指定添付HTMLは作業環境に存在しなかった。既存のテスト基盤は b2fdf00。

## 旧実装で確認した処理

|関数|同期への影響|
|---|---|
|animate|CPUとホストは各描画フレームで updateBall、updateRelay、updateRunning、updateMatch を呼んだ。ゲストは早期 return により updateGuestVisuals だけで運動を再構成。60FPSでも新しい物理状態が毎回得られなかった。|
|sendSnapshot / sendNet|直接約32ms、中継約50msごとにボール、全関節、走者等を送信。最新値の上書きで途中経過が欠け得た。重要接触は別経路にも流れた。|
|receiveSnapshot / applySnapshot|到着時刻からバッファと時差を推定。最大90件の時系列を保持し、1フレームで複数の状態を適用し得た。接触と投球の間に描画用の異なる時刻基準が存在した。|
|predictGuestPitch / guestHitTail|ホスト側で処理する障害物、捕球、ルール確定を常に同じ分岐で予測できない。予測末端と次の受信点の差が速度変化を生む。|
|runnerMoving / forcedRunner|ゲストは受信した移動フラグを優先し、フォース判定を計算しなかった。守備・走塁とボールの表示が別々に補間された。|
|netAction / applyAction / startSwing|ゲストが見た入力Tickが欠落。ホスト到着時のボールと足で判定。シーケンス重複排除はあったがプレー境界まで識別しなかった。|

これらはコード上の発生経路。報告された実機現象の寄与率は未測定。

## 新実装

- index.html の animate から simulate を分離。CPU は従来の可変刻み。オンラインは engine.mjs の Clock で毎秒60回、ボールは1ステップ最大4msに細分。250msを超える停止分は積み上げない。描画とネットワークを同じ回数実行する必要はない。
- 重力、反発、回転、地面、壁、柱、天井、当たり判定、守備経路探索は元の同一関数を使用。チーム、守備順、打順、投球別32ビット乱数状態を共有する。CPU は Math.random を継続使用。
- Link の room が試合識別子。方向別の id、play、tick、kind、data を付ける。パケットの n は配送順、time と echo は往復遅延と端末時刻差の推定用。RTC・RTDB間で同じ受信連番を継続。連続ACKと先行受信済みIDを返す。未確認と先行受信は各128件まで。1回最大16件。RTDBの送信中は次の書き込みを最新1件に集約し、未確認イベントは個別に再送する。
- pitch が初期状態と投球設定を配送。release は初速ベクトル、位置、回転量、乱数状態。guest攻撃時は started を受けてホストが投球開始。guest守備時は投球前だけに最大8Tickの余裕を取る。運動中は再生速度を変更しない。
- action の swing に表示Tickと操作時刻を含める。壁時計は判定に使わない。ホストは25サンプルの投球履歴からRTTと揺らぎで制限した最大24Tickを復元。ボール、足、膝、関節を戻して未確定の投球だけ再計算する。接触確定後は過去に戻らない。contact は接触座標、姿勢、打球速度ベクトル、スイング情報を一緒に送る。予測差が0.01を超えれば正式値を使用。衝突半径は変更しない。
- field は保持者、追跡者、経路、カバー、選手速度、送球段階、進塁先、帰塁義務、退場、スコアと結果の変化を伝える。ゲストは同じ関数で予測し、ホストの指示で修正する。全経路を毎フレーム送らない。正式な試合終了はホストのみが決定。
- boundary はプレー終了、攻守交代、試合終了を確定する。投球と結果が一括配送された場合はゲストの該当Tickまで保留し、次プレーも順番を保つ。restoreState は正式状態を復元する。再読込による試合復元は対象外。30秒無応答時はエラー表示。
- 旧 sendSnapshot、receiveSnapshot、applySnapshot、updateGuestVisuals、queuePose、predictGuestPitch、guestHitTail、旧ポーズ補間、旧入力重複管理は削除。既存の招待、バージョン検査、匿名認証、シグナリングを維持。
- 開発時のみクエリに metrics=1 を指定。試合開始後に window.kickbaseMetrics で fps、frame、physics、render、sendMs、rtt、jitter、offset、tx/rx、sent/received、pending、queue、gaps、duplicates、stalls、underruns、corrections、positionError、contactError、jumps、play、tick、equal、route、switches を参照。gaps は連番の一時的な穴、underruns は投球開始確認待ちへの遷移、jumps は物理速度から見た1半径超の変位。通信量はゲームJSONのみ。常時の画面表示は追加していない。

## 守備の復元

fieldKey でプレーの段階、アウト数、保持者、送球先、走者状態を比較する。guest は最大約180Tickの履歴で遅れて届いた確認と照合する。一致した過去の確認によって新しい送球を取り消さない。fieldRecovery は守備段階が変化した時に必要な選手位置、役割、走者ID、得点済み・退場済みの集合、送球の始点・終点・残り進行に必要な値を保存する。repairField は差が出た時だけ参照関係と状態を復元する。大きな不一致があると視覚上の位置修正が発生し得る。

### 平蹴り
接触時に CPU・ホストの detectPlayerContact で足の速度と能力に応じて反発を減衰させる。既存の接触イベントを自動的に利用。ゲストで再判定しない。通信と物理積分の変更なし。チュートリアルを除外。

## v4.3.0
通信版とキャッシュを更新。両端の版が異なる招待は拒否する。既存の打席確定をCPU記録にも利用。実装の保存形式は [成績管理](team-records/README.md) と同じ。オンラインルーム規則は8277832と同一。アカウント引き継ぎは保留。
