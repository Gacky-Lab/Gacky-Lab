# FADERA の国別アクセス
毎日 01:17 JST に前日（日本時間）の訪問数とページ表示数を取得し、このフォルダーの `latest.md` と日付別のレポートを更新します。GitHub Actions の混雑で開始が遅れる場合があります。初回成功後に `latest.md` が作成されます。

対象は `fadera.pages.dev` の Cloudflare Web Analytics 集計です。オフライン利用、アプリ内保存、個別の利用者数は含みません。APIエラー時には既存レポートを保持します。

## 初期設定

1. Cloudflare Pages の FADERA で Web Analytics を有効にしてデプロイします。
2. GitHub の Settings → Secrets and variables → Actions で、Variables に `CF_ACCOUNT_ID`、Secrets に対象アカウントの分析読み取り権限（Account Analytics: Read）のみを付けた `CF_ANALYTICS_TOKEN` を登録します。
3. Actions → FADERA visits → Run workflow で初回実行できます。開始前や収集のない日には「観測データなし」と表示します。公開リポジトリでは長期間活動がない場合、GitHub がスケジュールを停止することがあります。
