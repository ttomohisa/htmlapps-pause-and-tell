# Pause & Tell

[![GitHub Pages](https://github.com/ttomohisa/htmlapps-pause-and-tell/actions/workflows/deploy-pages.yml/badge.svg)](https://github.com/ttomohisa/htmlapps-pause-and-tell/actions/workflows/deploy-pages.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Single HTML](https://img.shields.io/badge/distribution-single%20HTML-0ea5e9)](https://ttomohisa.github.io/htmlapps-pause-and-tell/)

[English README](README.md)

動画を止めた場面に描き込みや声を加え、元動画全体に説明を差し込んで保存できる、端末内処理の単一HTMLアプリです。

## 🚀 デモ

### [GitHub PagesでPause & Tellを開く](https://ttomohisa.github.io/htmlapps-pause-and-tell/)

GitHub Pagesから最初のHTMLを読み込んだ後、動画の読み込み・説明の録音・描画・動画作成は端末内で処理されます。選択した動画や録音音声は自動アップロードされません。

[![Pause & Tellでビリヤードの動画を止め、狙う球を丸で囲み、ポケットの方向を矢印で示した画面](assets/screenshot.png)](https://ttomohisa.github.io/htmlapps-pause-and-tell/)

## 主な機能

- **無音の説明も追加** — 「音声を録音しない」を選ぶとマイクなしで描き込めます。「この位置に説明を追加」から「説明を終了」までの時間が無音で差し込まれます。
- **説明したい場面で話す** — 動画の位置を選び、静止画を見ながら声と描画を録音できます。
- **元動画の流れを保持** — 説明区間を追加し、前後の元映像と元音声を完成動画へ残します。
- **描いて伝える** — 指差し・丸・矢印・ペン、3色、戻す・やり直す・線消去を使えます。
- **説明ごとに見直す** — 確認・削除・作り直しができます。作り直しを取り消しても元の説明が残ります。
- **用途に合わせて保存** — WebMを標準に、対応端末では短いMP4も選べます。保存名の編集と端末共有にも対応します。
- **ファイルを外へ出さない単一HTML** — 必要なライブラリを内包し、日本語／英語UIをPCやスマートフォンで利用できます。

## すぐに使う

### Webで使う

[デモを開く](https://ttomohisa.github.io/htmlapps-pause-and-tell/)だけで利用できます。インストールやアカウント登録は不要です。

### ダウンロードして使う

1. 公開中の[通常HTML](https://ttomohisa.github.io/htmlapps-pause-and-tell/index.html)を端末へ保存します。
2. 保存したHTMLを、WebCodecsに対応するブラウザーで開きます。声を入れる場合はMediaRecorderも必要です。

ローカルHTMLでマイクを利用できない場合はHTTPSのWeb版を使ってください。公開中のHTMLはマージ済みmainの版です。

### ビルドして使う（開発者向け）

1. このリポジトリをダウンロードまたはクローンします。
2. Node.jsを導入したWindowsで `build-standalone.bat` を実行します。
3. ビルドは `experiments/insertion-poc/package-lock.json` で固定した依存関係を取得します。
4. 生成された `dist/index.html` または同一内容の `pause-and-tell.html` を任意の場所へコピーします。
5. 以降はそのHTML単体をインターネット接続なしで開けます。マイク・コーデックの対応はブラウザーに依存します。

小さい自己展開版 `dist/index.self-extract.html` も生成します。この版は追加で `DecompressionStream` が必要です。PythonやローカルWebサーバーは通常利用には不要ですが、ビルドにはNode.jsとPowerShellが必要です。

## 使い方

1. [アプリを開き](https://ttomohisa.github.io/htmlapps-pause-and-tell/)、動画を選びます。スマートフォンでは「ファイルから選択」も使えます。どちらから選んでも同じ動画として読み込みます。「位置」で説明したい場面へ移動します。
2. 音声が不要なら「音声を録音しない」を選びます。「この位置に説明を追加」で開始し、音声ありの場合はマイクを許可します。ペン・指差し・丸・矢印で描き込めます。
3. 「説明を終了」を押すと、経過した時間が差し込まれます。無音の説明は0.15秒を超えてから終了してください。一覧で説明を選ぶと描き込みや録音した音声を確認できます。「選択した説明を作り直す」で同じ位置に作り直せます。途中で「作り直しをやめる」を選ぶと元の説明が残ります。ゴミ箱からの削除はアプリ内で確認します。
4. 書き出し形式と「出力サイズ」を確認して「動画を作成」を押します。完成動画を確認し、「動画を保存」を押します。保存先から開いて再生を確認してください。「共有」は対応端末だけに表示されます。

**キーボード操作** — 説明を始めると描画ツールに移動します。「指差し」を Enter または Space で選ぶと動画に移動します。すでに「指差し」が選ばれていれば、最初から動画に移動します。矢印キーで位置を動かし、Shift＋矢印で微調整し、Enter または Space で印を置きます。Tab を何度か押すと「説明を終了」に進みます。終了・取消後は開始に使ったボタンに戻ります。

**元動画の変更** — 新しい動画の先頭を読み込んでから、今の説明を削除してよいか尋ねます。読み込み失敗や取消の際は、現在の動画、説明、描き込み、前回の完成動画が残ります。エラーは自動的に表示範囲に入り、フォーカスが移ります。言語を切り替えると、エラー、進捗、完成情報、読み上げ名も切り替わります。

位置移動は録音前の差し込み位置選択です。説明中は元動画を静止します。描画操作は説明時刻に沿って反映され、戻す/消す操作で過去の映像まで消えることはありません。書き出し時に再エンコードするため無劣化保存ではありません。

## GitHub Pagesで公開する

このリポジトリには、単一HTMLをビルド・検証してGitHub Pagesへ公開するワークフローが含まれています。

1. リポジトリの **Settings → Pages → Build and deployment → Source** で **GitHub Actions** を選びます。
2. `main` の更新で **Deploy standalone app to GitHub Pages** が自動実行されます。
3. 成功後、[公開アプリ](https://ttomohisa.github.io/htmlapps-pause-and-tell/)へ反映されます。

公開処理は固定依存から再ビルドし、通常版・自己展開版と通信制限を検証します。PRプレビューは本番とは別です。

## 開発とビルド

```text
.
├─ experiments/insertion-poc/    # 現行エディター・package.json・npm lock
├─ assets/favicon.svg           # 共通アイコン
├─ app.config.json              # アプリ情報とビルド設定
├─ build-standalone.bat          # Windows用ビルド入口
├─ build-standalone.ps1          # 単一HTML生成
├─ scripts/                     # 検証・自己展開版生成
├─ dist/index.html              # 通常の単一HTML
└─ dist/index.self-extract.html  # 自己展開版
```

`experiments/insertion-poc/index.template.html` と同じディレクトリのJavaScriptを編集します。PowerShellで `./scripts/check-powershell-syntax.ps1`、`./scripts/check-repository.ps1` の順に実行して、ビルドと両配布版の検証を行います。生成HTMLを直接編集しないでください。

### 依存ライブラリを更新する

`experiments/insertion-poc/package.json` とnpm lockを一緒に更新し、ライセンス・該当ソース案内を確認して再ビルドします。ビルドはnpmの固定バージョンと整合性情報を検査し、ライブラリとMPL全文を内包して `dist/dependency-manifest.json` を生成します。

[AGENTS.md](AGENTS.md)・[仕様](APP_SPEC.md)・[検証方針](docs/INSERTION_TEST_POLICY.md)も参照してください。短い回帰は通常CI、長時間/native検証は節目だけ実行します。`insertion-poc` は過去のディレクトリ名で、別製品を意味しません。

## プライバシーと通信防止

動画・音声・描画はブラウザー内で処理します。自動アップロード、実行時のCDN取得、アクセス解析、サーバー処理はありません。Web版では最初にHTMLを取得します。端末の共有機能で送付先を選んだ場合だけ、完成ファイルをその相手へ送ります。

説明はセッション内のみです。再読み込み・ページ終了・OSによる終了で失われる場合があります。離れる前に必要な完成動画を保存してください。録り直しの失敗・取消では前回の説明を保持します。プロジェクトの永続保存・復元機能ではありません。

生成HTMLは `connect-src 'none'` を含むContent Security Policyを持ち、実行時ライブラリを直接埋め込みます。共有先を明示的に選ぶ端末共有を除き、アプリが素材を外部へ送ることはありません。完全にネットワークを切って使う場合は、保存済みのHTMLを開いてください。

## 制限事項

動画変換にはWebCodecsが必要です。マイク権限とMediaRecorderが必要なのは声を入れる場合だけです。利用できる入出力コーデックは端末によって異なります。ローカルHTMLでマイクを使えない場合はHTTPSのWeb版を利用してください。

- 標準は **WebM VP8/Opus**。**MP4 AVC/AACは実験機能**で、**完成30秒まで**です。送付先の動画アプリがWebMに対応しない場合に便利です。
- 出力は動画の表示向きに合わせ、**長辺1920・短辺1080ピクセル**を上限とします。メモリー使用量を抑えるため、大きい動画は縦横比を保って縮小します。小さい動画は拡大せず、幅と高さは偶数に切り下げます。1280×720と720×1280はそのままのサイズです。
- 試行上限は元動画 **5分/250MiB**、説明1区間 **2分**、WebM完成 **10分**。処理速度・メモリー・成功を保証する値ではありません。負荷が高い端末では短い動画を使ってください。
- 書き出し時に再エンコードするため無劣化保存ではありません。HEVC/HDRや可変フレームレートなどのカメラ動画は、ブラウザーによって正しく扱えない場合があります。
- 説明はセッション内のみです。再読み込み・ページ終了・OSによる終了で失われる場合があります。プロジェクト保存・自動復元機能はないため、必要な完成動画は離れる前に保存してください。
- 全Android/iPhoneや上限いっぱいの入出力に対応を保証するものではありません。未対応コーデックは黙って置き換えず、エラーで案内します。

試した環境・測定結果は[検証記録](docs/INSERTION_POC_VALIDATION.md)を参照してください。追加のAAC/WASM代替エンコーダーは同梱していません。

## 使用ライブラリ

| ライブラリ | バージョン | ライセンス | 用途 |
| --- | ---: | --- | --- |
| Mediabunny | 1.61.5 | MPL-2.0 | メディアの読み込み、デコード、音声・映像の合成と書き出し |
| esbuild（ビルド時のみ） | 0.25.12 | MIT | JavaScriptの単一HTMLへのバンドル |

esbuildの実行ファイルは配布HTMLに含まれません。[第三者通知](THIRD_PARTY_NOTICES.md)とヘルプ内のライセンス全文・該当ソース案内を参照してください。

## コントリビューション

バグ報告や機能提案はGitHub Issuesへお願いします。開発への参加方法は [CONTRIBUTING.md](CONTRIBUTING.md)を参照してください。

## ライセンス

Copyright © 2026 ttomohisa

アプリは [MIT License](LICENSE)で公開されています。同梱ライブラリには上記の別ライセンスが適用されます。

## カタログ情報

`app.config.json` が版・配布先・通信制限を記述します。メタデータは実行時の通信権限を増やしません。通常ビルドは `dist/index.html` と同一内容のルート `pause-and-tell.html`、自己展開版を生成します。これらは同じエディターの配布形態です。

## バージョンとライセンス

ヘルプの「アプリ情報」で、このファイルの版、生成日時（UTC）、本体のライセンス全文とソースコードの入手先を確認できます。画面幅が820px以下のときも同じ場所から開けます。「バージョン情報をコピー」に含まれるのは公開ビルド情報だけです。入力内容やファイル名は含みません。同梱ソフトウェア・素材の利用条件は、各項目の原文と帰属表示をご確認ください。

## v1.0.2

0バイトの動画を上限超過と区別します。マイクを許可しなかったときは、動画と説明を保ち、許可の見直しと「音声を録音しない」で続ける方法を案内します。

## v1.0.3

支援技術で追加した説明を区別できるよう、まとまりごとに名前を付けました。

## v1.0.4

動画の変更前に先頭フレームを読み込み、書き出し前に出力サイズを表示します。「指差し」を選ぶとキーボードで印を置けます。詳しくは[変更履歴](CHANGELOG.md)をご覧ください。
