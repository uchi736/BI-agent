"""
データプロファイラー用プロンプトテンプレート
データセットの分析と特性把握のためのプロンプト
"""

from typing import Dict, Any
from .base_prompts import BasePromptManager


class ProfilerPromptManager(BasePromptManager):
    """データプロファイリング用プロンプト管理"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "data_overview": """
以下のデータセットの概要を分析してください。

データ情報:
- テーブル名: {table_name}
- レコード数: {row_count}
- カラム数: {column_count}
- カラムリスト: {columns}

サンプルデータ:
{sample_data}

以下の観点で分析してください：
1. データの全体的な特徴
2. 主要なエンティティと関係性
3. データの時間範囲（時系列データの場合）
4. データの粒度（日次、月次、トランザクション等）
5. 潜在的な分析機会

JSON形式で結果を出力してください。
""",
            
            "column_analysis": """
カラム「{column_name}」の詳細分析を行ってください。

基本統計:
{basic_stats}

データ型: {data_type}
ユニーク値数: {unique_count}
NULL値の割合: {null_percentage}%

サンプル値:
{sample_values}

以下を判定してください：
1. カラムの役割（識別子、測定値、カテゴリ、日付等）
2. データの分布特性（正規分布、歪み、外れ値の有無）
3. ビジネス的な意味
4. 他のカラムとの潜在的な関係
5. データ品質の問題点（あれば）

分析結果をJSON形式で出力してください。
""",
            
            "distribution_analysis": """
数値カラム「{column_name}」の分布を分析してください。

統計情報:
- 平均: {mean}
- 中央値: {median}
- 標準偏差: {std_dev}
- 最小値: {min_val}
- 最大値: {max_val}
- 第1四分位: {q1}
- 第3四分位: {q3}

ヒストグラムデータ:
{histogram_data}

以下を判定してください：
1. 分布の種類（正規分布、対数正規、一様分布等）
2. 外れ値の存在と影響
3. データの偏り（skewness）
4. ピークの数と位置
5. ビジネス的解釈
6. 推奨される変換手法（必要な場合）
""",
            
            "categorical_analysis": """
カテゴリカルカラム「{column_name}」を分析してください。

カテゴリ情報:
- ユニーク値数: {unique_count}
- 最頻値: {mode}
- 最頻値の割合: {mode_percentage}%

頻度分布（上位10）:
{frequency_distribution}

以下を分析してください：
1. カテゴリの種類（名義尺度、順序尺度）
2. カテゴリの偏り
3. 希少カテゴリの扱い方針
4. カテゴリのグルーピング可能性
5. ビジネス的な重要度
""",
            
            "temporal_analysis": """
時系列データの分析を行ってください。

時間範囲:
- 開始日: {start_date}
- 終了日: {end_date}
- 期間: {duration}
- レコード数: {record_count}

時間粒度の分布:
{granularity_distribution}

以下を分析してください：
1. データの完全性（欠損期間の有無）
2. 季節性パターン
3. トレンド（上昇、下降、横ばい）
4. 周期性
5. 異常な期間やギャップ
6. 推奨される時間集計単位
""",
            
            "correlation_analysis": """
変数間の相関関係を分析してください。

相関行列:
{correlation_matrix}

高相関ペア（|r| > 0.7）:
{high_correlations}

以下を判定してください：
1. 強い正の相関を持つペア
2. 強い負の相関を持つペア
3. 多重共線性の懸念
4. 因果関係の可能性
5. 分析における注意点
""",
            
            "missing_data_analysis": """
欠損データのパターンを分析してください。

欠損データ概要:
{missing_summary}

カラム別欠損率:
{missing_by_column}

欠損パターン:
{missing_patterns}

以下を判定してください：
1. 欠損のメカニズム（MCAR、MAR、MNAR）
2. 欠損の時系列パターン
3. カラム間の欠損の関連性
4. 推奨される補完方法
5. 分析への影響評価
""",
            
            "outlier_detection": """
外れ値の検出と分析を行ってください。

カラム: {column_name}
検出方法: {detection_method}

検出された外れ値:
{outliers}

統計的閾値:
- IQR法: {iqr_bounds}
- Z-score: {z_score_threshold}
- Isolation Forest score: {if_scores}

以下を判定してください：
1. 外れ値の種類（エラー、異常値、極値）
2. 外れ値の発生パターン
3. ビジネス的な解釈
4. 処理方針（除外、変換、保持）
5. 分析への影響
""",
            
            "data_quality_assessment": """
データ品質の総合評価を行ってください。

品質指標:
- 完全性: {completeness_score}%
- 一貫性: {consistency_score}%
- 正確性: {accuracy_indicators}
- 適時性: {timeliness_info}

検出された問題:
{quality_issues}

以下を評価してください：
1. 全体的なデータ品質スコア（0-100）
2. 重大な品質問題
3. 軽微な品質問題
4. 改善推奨事項
5. 分析における制約事項

評価結果をJSON形式で出力してください。
""",
            
            "profiling_summary": """
データプロファイリングの総合サマリーを作成してください。

データセット情報:
{dataset_info}

主要な発見:
{key_findings}

品質評価:
{quality_assessment}

以下の形式でサマリーを作成してください：
1. エグゼクティブサマリー（2-3文）
2. データの強み
3. データの課題
4. 推奨される分析アプローチ
5. 前処理の必要性
6. 追加データの必要性

ビジネスユーザー向けに分かりやすくまとめてください。
"""
        }


class DataTypePromptManager(BasePromptManager):
    """データ型判定用プロンプト管理"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "infer_data_type": """
以下のサンプル値からデータ型を推測してください。

カラム名: {column_name}
サンプル値（最大20個）:
{sample_values}

NULL値の数: {null_count}
ユニーク値の数: {unique_count}

以下のデータ型から選択してください：
- numeric_continuous: 連続数値（測定値、金額等）
- numeric_discrete: 離散数値（カウント、ID等）
- categorical_nominal: 名義カテゴリ（色、地域等）
- categorical_ordinal: 順序カテゴリ（満足度、ランク等）
- datetime: 日時
- date: 日付のみ
- time: 時刻のみ
- boolean: 真偽値
- text_short: 短いテキスト（名前、タイトル等）
- text_long: 長いテキスト（説明、コメント等）
- identifier: 識別子（ID、コード等）
- unknown: 判定不能

回答形式:
{{
    "data_type": "選択したデータ型",
    "confidence": 0.0-1.0,
    "reasoning": "判定理由"
}}
""",
            
            "semantic_type_detection": """
カラムの意味的な型を判定してください。

カラム名: {column_name}
データ型: {data_type}
サンプル値: {sample_values}
統計情報: {statistics}

以下の意味型から該当するものを選択してください：
- monetary: 金額
- percentage: パーセンテージ
- count: カウント、個数
- score: スコア、評価値
- age: 年齢
- duration: 期間、時間長
- location: 場所、地域
- email: メールアドレス
- phone: 電話番号
- url: URL
- name: 名前（人名、商品名等）
- category: カテゴリ、分類
- status: ステータス、状態
- other: その他

複数該当する場合は最も適切なものを選択してください。
"""
        }


class ProfilingReportPromptManager(BasePromptManager):
    """プロファイリングレポート生成用プロンプト"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "executive_report": """
経営層向けのデータプロファイリングレポートを作成してください。

データセット: {dataset_name}
分析日時: {analysis_date}

主要指標:
{key_metrics}

品質評価:
{quality_scores}

以下の構成でレポートを作成してください：
1. 概要（1段落）
2. 主要な発見（箇条書き3-5点）
3. ビジネスへの影響
4. 推奨アクション
5. リスクと制約

専門用語を避け、ビジネス価値に焦点を当ててください。
""",
            
            "technical_report": """
技術チーム向けの詳細なプロファイリングレポートを作成してください。

データセット詳細:
{dataset_details}

統計サマリー:
{statistical_summary}

データ品質詳細:
{quality_details}

以下を含めてください：
1. テクニカルサマリー
2. スキーマ分析
3. データ分布の詳細
4. 相関関係マトリックス
5. 異常値と欠損値の詳細
6. パフォーマンス考慮事項
7. 前処理推奨事項
8. インデックス戦略

Markdown形式で出力してください。
"""
        }