import argparse
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

REQUIRED_COLUMNS = ["商品名", "価格", "レビュー数", "評価", "URL"]
STOPWORDS = {
    "の",
    "と",
    "に",
    "を",
    "for",
    "and",
    "the",
    "楽天",
    "amazon",
    "アマゾン",
    "送料無料",
    "公式",
    "セット",
    "日本",
}


@dataclass
class AnalysisResult:
    platform: str
    total_items: int
    avg_price: float
    median_price: float
    avg_rating: float
    avg_reviews: float
    price_band: pd.DataFrame
    top_keywords: list[tuple[str, int]]
    strength_points: list[str]
    weak_points: list[str]


def load_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path} に必要な列がありません: {', '.join(missing)}")

    df = df.copy()
    for col in ["価格", "レビュー数", "評価"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["商品名", "価格", "レビュー数", "評価"])
    return df


def extract_keywords(names: Iterable[str], top_n: int = 15) -> list[tuple[str, int]]:
    words = []
    for name in names:
        tokens = re.split(r"[^ぁ-んァ-ン一-龯a-zA-Z0-9]+", str(name).lower())
        for t in tokens:
            if len(t) < 2:
                continue
            if t in STOPWORDS:
                continue
            words.append(t)

    cnt = Counter(words)
    return cnt.most_common(top_n)


def price_band_analysis(df: pd.DataFrame) -> pd.DataFrame:
    bins = [0, 1000, 3000, 5000, 10000, float("inf")]
    labels = ["~1,000円", "1,001~3,000円", "3,001~5,000円", "5,001~10,000円", "10,001円以上"]
    band = pd.cut(df["価格"], bins=bins, labels=labels)
    summary = (
        df.assign(価格帯=band)
        .groupby("価格帯", observed=False)
        .agg(
            商品数=("商品名", "count"),
            平均評価=("評価", "mean"),
            平均レビュー数=("レビュー数", "mean"),
            平均価格=("価格", "mean"),
        )
        .reset_index()
    )
    return summary


def review_trend(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    high = df[(df["評価"] >= 4.3) & (df["レビュー数"] >= df["レビュー数"].median())]
    low = df[(df["評価"] <= 3.8) & (df["レビュー数"] >= df["レビュー数"].median())]

    high_kw = [k for k, _ in extract_keywords(high["商品名"], top_n=8)]
    low_kw = [k for k, _ in extract_keywords(low["商品名"], top_n=8)]

    strengths = [f"高評価商品の頻出語: {', '.join(high_kw[:5])}" if high_kw else "高評価群の共通キーワードが不足"]
    if not high.empty:
        strengths.append(
            f"高評価群の平均: 評価 {high['評価'].mean():.2f} / レビュー数 {high['レビュー数'].mean():.0f}"
        )

    weak = [f"低評価商品の頻出語: {', '.join(low_kw[:5])}" if low_kw else "低評価群の共通キーワードが不足"]
    if not low.empty:
        weak.append(f"低評価群の平均: 評価 {low['評価'].mean():.2f} / レビュー数 {low['レビュー数'].mean():.0f}")

    return strengths, weak


def analyze(df: pd.DataFrame, platform: str) -> AnalysisResult:
    price_band = price_band_analysis(df)
    keywords = extract_keywords(df["商品名"])
    strengths, weak = review_trend(df)

    return AnalysisResult(
        platform=platform,
        total_items=len(df),
        avg_price=df["価格"].mean(),
        median_price=df["価格"].median(),
        avg_rating=df["評価"].mean(),
        avg_reviews=df["レビュー数"].mean(),
        price_band=price_band,
        top_keywords=keywords,
        strength_points=strengths,
        weak_points=weak,
    )


def build_improvement_sheet(result: AnalysisResult) -> pd.DataFrame:
    kw_text = ", ".join([f"{k}({c})" for k, c in result.top_keywords[:10]])
    rows = [
        ["対象", result.platform],
        ["商品数", result.total_items],
        ["平均価格", round(result.avg_price, 1)],
        ["中央値価格", round(result.median_price, 1)],
        ["平均評価", round(result.avg_rating, 2)],
        ["平均レビュー数", round(result.avg_reviews, 1)],
        ["主要キーワード", kw_text],
        ["強み", " / ".join(result.strength_points)],
        ["不満点", " / ".join(result.weak_points)],
        ["改善案1", "低評価群の頻出語に該当する訴求を商品説明・Q&Aで補強する"],
        ["改善案2", "高評価帯の価格帯を基準に、価格/容量/特典の比較表を追加する"],
        ["改善案3", "レビューが多い人気商品のキーワードをタイトル冒頭に入れてCTR改善を狙う"],
    ]
    return pd.DataFrame(rows, columns=["項目", "内容"])


def build_image_plan(r: AnalysisResult, a: AnalysisResult) -> pd.DataFrame:
    return pd.DataFrame(
        [
            [1, "メイン画像", "商品+ベネフィットを1秒で伝える短文", f"楽天KW: {', '.join([k for k, _ in r.top_keywords[:3]])}"],
            [2, "比較画像", "Amazon上位商品との違いを表形式で明示", f"AmazonKW: {', '.join([k for k, _ in a.top_keywords[:3]])}"],
            [3, "信頼訴求", "レビュー数・評価の実績を可視化", "★4.3以上帯の実績を強調"],
            [4, "不満解消", "低評価レビューで想定される不安を先回り回答", "FAQ形式で対処法を表示"],
            [5, "利用シーン", "使用前後・ユーザー別の利用シーンを掲載", "季節/用途別の具体シーン"],
        ],
        columns=["No", "画像タイプ", "目的", "構成メモ"],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="楽天・Amazon競合調査CSV分析ツール")
    parser.add_argument("--rakuten", required=True, help="楽天CSVファイルパス")
    parser.add_argument("--amazon", required=True, help="AmazonCSVファイルパス")
    parser.add_argument("--output", default="analysis_report.xlsx", help="出力Excelファイル名")
    args = parser.parse_args()

    rakuten_df = load_csv(Path(args.rakuten))
    amazon_df = load_csv(Path(args.amazon))

    r = analyze(rakuten_df, "楽天")
    a = analyze(amazon_df, "Amazon")

    with pd.ExcelWriter(args.output, engine="openpyxl") as writer:
        build_improvement_sheet(r).to_excel(writer, sheet_name="楽天向け改善案", index=False)
        build_improvement_sheet(a).to_excel(writer, sheet_name="Amazon向け改善案", index=False)
        build_image_plan(r, a).to_excel(writer, sheet_name="画像構成案", index=False)

        r.price_band.to_excel(writer, sheet_name="楽天向け改善案", index=False, startrow=15)
        a.price_band.to_excel(writer, sheet_name="Amazon向け改善案", index=False, startrow=15)

    print(f"分析完了: {args.output}")


if __name__ == "__main__":
    main()
