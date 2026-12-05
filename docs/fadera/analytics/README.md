# FADERA の国別アクセス

## 今日のアクセス

**初回取得待ち**　Cloudflare の実測値はまだ GitHub に取り込まれていません。

| 訪問 | ページ表示 | 国別内訳 | 最終取得 |
|---:|---:|---|---|
| — | — | 未取得 | — |

<!-- report-end -->

管理者は [Cloudflare の Web Analytics](https://dash.cloudflare.com/?to=/:account/web-analytics) で `fadera.pages.dev` を選ぶと、GitHub の更新を待たずに収集済みのアクセスを確認できます。

毎時7分・37分に、日本時間の今日0時から取得時刻までの合計と国別の内訳をこのページに掲載します。前日分は日本時間1時以降の実行で日付別ファイルにも保存します。GitHub Actions の混雑で更新が遅れる場合があります。[自動更新の実行状況](https://github.com/Gacky-Lab/Gacky-Lab/actions/workflows/fadera-visits.yml)

対象は `fadera.pages.dev` の Cloudflare Web Analytics 集計です。オフライン利用、アプリ内保存、個別の利用者数は含みません。APIエラー時には既存レポートを保持します。

## 初期設定

定期集計は `CF_ACCOUNT_ID` の登録で開始します。先に読み取り用トークンを Secrets に登録してください。アカウント ID が空の間は定期実行をスキップします。手動実行では設定漏れをエラーとして確認できます。

1. Cloudflare Pages の FADERA で Web Analytics を有効にしてデプロイします。
2. GitHub の Settings → Secrets and variables → Actions で、Variables に `CF_ACCOUNT_ID`、Secrets に対象アカウントの分析読み取り権限（Account Analytics: Read）のみを付けた `CF_ANALYTICS_TOKEN` を登録します。
3. Actions → FADERA visits → Run workflow で初回実行できます。開始前や収集のない日には「観測データなし」と表示します。公開リポジトリでは長期間活動がない場合、GitHub がスケジュールを停止することがあります。
