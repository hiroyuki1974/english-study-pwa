# v1.1 revised release candidate — 2026-12-01
- Candidate SHA-256 28734905fa495ef475c15cfcab33af86d3280b9f1a854ed5b3eaecf40ed6fd43
- Obama continuous playback keeps the media element and prefetches at most the next local audio asset. No private material in CI.
- Verified shell cache response and controller-version handshake; ordinary root reload is mandatory in tests. No data deletion or schema change.
- Candidate only until both browser jobs pass.

# v1.1 candidate — 2026-12-01
- Obama listening UI: exact CD/track buttons immediately before corresponding English text; shared header and button factory; source-page pairing preserved.
- Candidate application ZIP SHA-256: 5f1a0d68c21b0f233a4207a78d84c86b8166cfd3625d37985fcc313761562ed7
- Real book generated-DOM comparison: Obama 198 reading/paper pages, 61 paired pages, 185 listening blocks preserved; CNN 137, Movie 206, Listening A+ 182, Advanced 490 unchanged; DUO reader files byte-identical. Actual books are NOT included in this repository or CI.
- Prepublication browser gate uses entirely synthetic data. Device hardware testing remains separate.

# 英語教材PWA v1.0 — 公開・保守記録
- v1.0 は公開前検査に合格したアプリZIPそのものを配布。SHA-256 f5db0a345ec12672f7d2c3fdb2eab8f9f8723ec5ba76e5d748e6d740c15068e3、202168 bytes。旧v0.9は4c0dff588c7c091906737ef4626afa08fa4f3fa0。URL・データベース・教材登録形式・学習記録は変更しない。
- 公開前検査 https://github.com/hiroyuki1974/english-study-pwa/actions/runs/46425434989 ：Chromium/WebKit合格。Advancedの語句・表現欄の原紙面参照、文字保持、未対象欄、オフライン、v0.7/0.8/0.9からの更新と失敗時の旧版維持を含む。
- Advanced全490ページの静的画像概要通覧済み。旧OCRで行番号等が分断された34欄のみ原紙面参照を優先し、従来の文字表示を折り畳んで保持。456ページの生成HTMLはバイト一致。34欄の展開内容を含めて元のDOMが完全に復元でき、聞き流しDOMも同様。本文・詳細語注・教材原本は変更しない。原紙面参照は未校正OCRの誤認修復そのものではない。
- 5冊の静的概要通覧完了。DUOは全560例文×8表示条件の生成HTML完全一致、先頭48例文の静的概要確認。残512例文、全教材の実ブラウザ・実機確認、WebKit旧Blob再現は未完了。静的概要は実ブラウザ撮影・逐語校正と異なる。
- 既存のアップデートボタンと再起動で版を確認。原本は非公開Drive、教材と記録は端末ごと、バックアップを別保存する。実教材・画像・音声・鍵を公開CIやリポジトリに置かない。
- 更新失敗時は旧版維持。DBやサイトデータを消去しない。復旧版は別途更新試験後に既存URLへ配布。合格した改善は小数点以下1桁の版番号で順次公開する。

## 全6冊の静的概要通覧完了（2026-11-30）
- 全5冊1,213ページおよびDUO560例文、計1,773件の静的画像概要通覧完了。DUOの560例文×8表示条件、4,480件の生成HTMLは旧版と完全一致。新規の移行欠落は確認されず、v1.0を維持する。
- これは印刷レンダラーによる概要通覧で、実ブラウザの全画面・全モードの検査や原文逐語校正ではない。DUO詳細語注等に既存OCRの誤認・途中改行が残る。原紙面照合なしに推測補完しない。
- v1.0公開 https://github.com/hiroyuki1974/english-study-pwa/actions/runs/46426091599 および公開後自動検査 https://github.com/hiroyuki1974/english-study-pwa/actions/runs/46426154610 は合格。実機iPhone・BOOXでの全6冊の登録、画面、再生、機内モード、終了後保持、実機更新とWebKit旧Blob再現の確認は未完了。
- 公開版のソース、変換コード、非公開教材の配布先・ハッシュ、品質記録、復旧手順は所有者の非公開Driveに保存する。実教材や撮影画像を公開リポジトリに含めない。

## v0.9以前の履歴
# 英語教材PWA v0.9 — 公開・保守記録
- v0.9 は公開前自動検査合格済みの同一アプリZIPを使用。SHA-256: 343b3a2a1acd550360af9e042384d69d6b7a52faa18e8c594f0526a831c4b744 (201640 bytes)。
- v0.8: c3fa2695a11deafd9dc9a83fc91a77aa543f2760。既存URL・DBを維持。教材・個人情報は公開しない。
- 公開前自動検査: https://github.com/hiroyuki1974/english-study-pwa/actions/runs/46421429565 — Chromium/WebKit 合格。映画英語の原紙面優先・OCR展開・通常本文・音声・オフライン、v0.7とv0.8からの更新・失敗時の旧版維持・再更新を含む。
- 実教材: CNN137ページ、映画206ページ、難度A+182ページ、オバマ198ページの静的画像通覧済み。映画英語は52ページの原紙面優先表示を追加。通常154ページ・確定語注311件・聞き流し表示は保持。CNN確定語注482件保持。
- Advanced490ページ、DUO560例文の全件目視と実機検査は未完了。静的画像通覧は実ブラウザの実教材画面検査とは区別する。WebKit旧Blob再現未実施。
- 今後も合格した改修をまとめて小数点以下1桁の版で順次公開する。
- 更新時はアップデートボタンを使い、一度閉じて再起動して版番号を確認。登録済み教材・設定・学習記録を消さない。通常教材は1ファイル、分割教材は同じ1冊のpart01・part02をまとめて選択。
- 更新失敗時は旧版を維持。障害時にDBやサイトデータを消去しない。旧版ソースを利用した復旧版は更新試験をしてから同一URLに公開。記録JSONバックアップと非公開教材原本は別に保存。同期は未実装。
- 実教材・原本・監査資料は非公開Drive、ローカル専用。公開CIは合成データのみ。

## v0.8の履歴
# 英語教材PWA v0.8 — 試験公開・保守記録
- v0.8 は検査合格済みRC5の同一アプリZIPを使用。表示する版番号は小数点以下1桁。
- アプリZIP SHA-256: 27311170f7a808a046ee850b9844bc82239df17d00c222ecc469f22b3c2c7cef (201208 bytes)。
- 旧版v0.7: aa7b02c5384f307b1d97b1a38ff5631881b21bc7。URL・DBを維持。教材・個人情報は公開しない。
- 公開前自動検査: https://github.com/hiroyuki1974/english-study-pwa/actions/runs/46412206164 — Chromium/WebKit 合格。分割登録、更新失敗時復旧、教材・記録保持、教材固有機能、目次・グラフ・索引・音声の合成データ検査を含む。
- 全6冊のデータ、素材、生成表示内容比較は完了。難度A+182ページとオバマ198ページの静的画像通覧済み。CNN・映画・Advanced・DUOの全件目視、実ブラウザ上の実教材表示、iPhone/BOOX実機検査は未完了。WebKitの旧Blob再現未実施。
- 利用者の指示により、全教材目視完了を待つ方式から、検査合格した改善を順次公開する方式へ変更。v0.8は試験公開、未検査項目を継続検査し、次の公開版はv0.9以降。
- 実教材はローカル専用。合成試験用データ以外を公開CIに渡さない。
- 更新時はアプリのアップデートボタンを使い、再起動して版番号を確認。登録済みデータを消さない。通常の教材は1ファイル、分割教材は同じ1冊分のpart01・part02をまとめて選択。
- 問題時は旧版ZIPから復旧版を検証して同じURLへ公開。DB・サイトデータ・原本の削除を先行しない。記録JSONを別途バックアップ。端末間同期はなし。
