# ec-research-tool

楽天・Amazonの競合調査CSVを分析し、改善提案付きのExcelを出力するPythonツールです。

## 入力フォーマット
以下の列を持つCSVを、**楽天用**・**Amazon用**それぞれ1ファイルずつ用意してください。

- 商品名
- 価格
- レビュー数
- 評価
- URL

## できること
- 価格帯の分析（価格帯ごとの商品数・平均評価・平均レビュー数）
- 商品名からよく使われるキーワード抽出
- レビュー傾向分析（高評価群=強み、低評価群=不満点の傾向）
- 改善案を含むExcel出力

## 出力
Excel（例: `analysis_report.xlsx`）に以下3シートを作成します。

1. 楽天向け改善案
2. Amazon向け改善案
3. 画像構成案

## 初心者向け実行手順

### 1) Pythonを準備
Python 3.10 以上を推奨。

### 2) 依存ライブラリをインストール
```bash
pip install -r requirements.txt
```

### 3) CSVファイルを用意
例:
- `rakuten.csv`
- `amazon.csv`

### 4) ツール実行
```bash
python analyzer.py --rakuten rakuten.csv --amazon amazon.csv --output analysis_report.xlsx
```

### 5) 結果確認
`analysis_report.xlsx` を開き、各シートの改善案・画像構成案を確認してください。

## 補足
- 「レビュー傾向」は、レビュー本文が無い前提で、**評価とレビュー数が高い/低い商品群の共通キーワード**から推定しています。
- CSVの列名が異なる場合は、先に列名を上記フォーマットへ合わせてください。
