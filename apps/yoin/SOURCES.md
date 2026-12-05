# 参照録音と先行例

2026年12月5日確認。発音直後からの相対的な帯域エネルギーと倍音エネルギーの変化を計測し、複数音から70パーセンタイルの曲線を作った。ハイハット4音は先頭付近の0.4秒をモノラル44.1 kHzに変換してHTMLに同梱する。ピアノは測定曲線のみを同梱する。各入力のSHA-256は開発用profiles.jsonにある。

- ハイハット4音はVersilian StudiosのVersilian Community Sample Library。CC0。HiHat_HitC_v2_rr1_Mid、HiHat_HitC_v3_rr2_Mid、HiHat_HitLoose_rr1_Mid、HiHat_HitO_rr1_Mid。[配布元](https://versilian-studios.com/vcsl/) / [公開リポジトリ](https://github.com/sgossner/VCSL)
- ピアノ16音はSalamander Grand Piano V3、Alexander Holm。Yamaha C5の録音からTone.js配布版のMP3を解析した。C・E♭・F♯・Aの各2〜5オクターブ。参照曲線は分析・加工した値。[録音情報](https://sfzinstruments.github.io/pianos/salamander/) / [使用ファイル](https://github.com/Tonejs/audio/tree/master/salamander) / [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)
- Honenukiは反復する高域のピーク、ヒス、歯擦音の処理と、高域・打音の復元を扱う。Benri Labは高域ピーク検出、ダイナミックEQ、試聴と比較表示を備える。[Honenuki](https://honenuki.com/en/guide) / [Benri Lab](https://benrilab.com/app/audio-ai-music-peak-remover/)
- Shimmerには声のざらつき、シンバル、高域の揺れに対する処理やステムの利用がある。ステムを参照するクリック除去にも公開例がある。[Shimmer機能一覧](https://github.com/henricksmedia/shimmer/blob/main/docs/FEATURES.md) / [suno-declicker](https://github.com/PotentiallyHuman/suno-declicker)
- GoogleのTone Transferは単音の音程や強さを使い別の楽器として合成する。音色転写や録音を参照する行為自体には先行例がある。今回の差は、ポリフォニックな完成WAVに、録音から測った「一音内の減衰」の2つの比較を部分的にかける設計である。[Google Tone Transfer](https://sites.research.google/tonetransfer/about)
- Sunoには曲のRemasterとステム分離がある。今回のブラウザーアプリは既に書き出したWAVをローカルで処理する。[Remaster](https://help.suno.com/en/articles/8105281) / [Advanced Stem Separation](https://help.suno.com/en/articles/12702337)

WebとGitHubでSuno shimmer、AI music restoration、hi-hat decay、audio timbre transfer、reference-guided restoration等を調べた。上記公開資料から同一の手順は確認できなかった。未公開製品、説明の省略された実装、全世界のソフトの網羅や特許クリアランスは検証していない。
