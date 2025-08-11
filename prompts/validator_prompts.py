"""
検証用プロンプトテンプレート
多層検証システムのためのプロンプト
"""

from typing import Dict, Any
from .base_prompts import BasePromptManager


class ValidatorPromptManager(BasePromptManager):
    """検証用プロンプト管理"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "data_quality_validation": """
データ品質の検証を行ってください。

データセット情報:
{dataset_info}

品質チェック項目:
{quality_checks}

検証基準:
{validation_criteria}

以下の観点で検証してください：
1. 完全性（欠損値、NULL値の割合）
2. 一貫性（データ型、フォーマットの統一）
3. 正確性（範囲チェック、異常値検出）
4. 適時性（データの鮮度）
5. 一意性（重複チェック）

検証結果をJSON形式で出力してください：
{{
    "overall_status": "pass/fail",
    "quality_score": 0-100,
    "checks": [
        {{
            "check_name": "名前",
            "status": "pass/fail/warning",
            "details": "詳細",
            "impact": "low/medium/high"
        }}
    ],
    "recommendations": []
}}
""",
            
            "business_logic_validation": """
ビジネスロジックの検証を行ってください。

データ:
{data}

ビジネスルール:
{business_rules}

コンテキスト:
{context}

以下を検証してください：
1. ビジネスルールへの準拠
2. 論理的整合性
3. 業界標準との比較
4. 過去のパターンとの一致
5. 異常なパターンの検出

違反や懸念事項を報告してください。
""",
            
            "statistical_validation": """
統計的検証を実行してください。

データ統計:
{statistics}

期待される分布:
{expected_distribution}

検定手法:
{test_methods}

以下の検証を実施してください：
1. 分布の正規性検定
2. 外れ値の統計的有意性
3. 相関の有意性検定
4. 時系列の定常性検定
5. 分散の均一性検定

検定結果と解釈:
""",
            
            "visualization_validation": """
可視化の妥当性を検証してください。

チャートタイプ: {chart_type}
データ特性: {data_characteristics}
Vega-Lite仕様: {vega_spec}

以下を検証してください：
1. チャートタイプとデータの適合性
2. 軸のスケールと範囲の妥当性
3. 色使いとアクセシビリティ
4. レジェンドとラベルの明確性
5. 誤解を招く表現の有無

検証結果と改善提案:
""",
            
            "cross_validation": """
クロスバリデーションを実行してください。

モデル/分析手法: {method}
データ分割: {data_splits}
評価指標: {metrics}

以下を評価してください：
1. 訓練データと検証データの性能差
2. 過学習の兆候
3. 汎化性能
4. 安定性（分割による結果のばらつき）
5. 最適なパラメータ

クロスバリデーション結果:
""",
            
            "result_validation": """
分析結果の妥当性を検証してください。

分析結果:
{analysis_results}

期待される結果:
{expected_results}

ドメイン知識:
{domain_knowledge}

以下を検証してください：
1. 結果の論理的妥当性
2. 既知の事実との整合性
3. 統計的有意性
4. 実用的有意性
5. 再現性

検証結果と信頼度:
""",
            
            "constraint_validation": """
制約条件の検証を行ってください。

データ/結果:
{data}

制約条件:
{constraints}

以下を確認してください：
1. 数値範囲の制約
2. カテゴリ値の制約
3. 関係性の制約（外部キー等）
4. ビジネス制約
5. 法規制の制約

違反項目と影響度:
""",
            
            "temporal_validation": """
時系列データの検証を行ってください。

時系列データ:
{time_series_data}

期待されるパターン:
{expected_patterns}

以下を検証してください：
1. 時間の連続性（ギャップの有無）
2. 季節性パターンの妥当性
3. トレンドの妥当性
4. 異常な変動の検出
5. 予測値との乖離

検証結果と異常期間:
"""
        }


class ValidationRulePromptManager(BasePromptManager):
    """検証ルール管理用プロンプト"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "generate_validation_rules": """
データセットに対する検証ルールを生成してください。

データスキーマ:
{schema}

データサンプル:
{sample_data}

ビジネスコンテキスト:
{business_context}

以下のタイプのルールを生成してください：
1. データ型検証ルール
2. 範囲検証ルール
3. フォーマット検証ルール
4. 関係性検証ルール
5. ビジネスロジック検証ルール

JSON形式でルールを出力してください。
""",
            
            "prioritize_validations": """
検証項目の優先順位付けを行ってください。

検証項目リスト:
{validation_items}

リソース制約:
{resource_constraints}

ビジネス重要度:
{business_importance}

以下の基準で優先順位を決定してください：
1. ビジネスへの影響度
2. エラーの発生頻度
3. 検証コスト
4. 依存関係
5. 法規制要件

優先順位付けされたリスト:
""",
            
            "validation_report_summary": """
検証レポートのサマリーを作成してください。

検証結果:
{validation_results}

重要な発見:
{key_findings}

影響分析:
{impact_analysis}

以下を含むサマリーを作成してください：
1. 全体的な品質評価
2. 主要な問題点（Top 5）
3. ビジネスへの影響
4. 緊急対応が必要な項目
5. 改善提案
6. 次のステップ

エグゼクティブ向けの簡潔なサマリー:
"""
        }


class AnomalyDetectionPromptManager(BasePromptManager):
    """異常検出用プロンプト"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "identify_anomalies": """
データ内の異常を検出してください。

データ統計:
{data_statistics}

正常パターン:
{normal_patterns}

検出手法:
{detection_methods}

以下のタイプの異常を検出してください：
1. 点異常（個別の異常値）
2. 文脈異常（コンテキスト内での異常）
3. 集団異常（グループとしての異常）
4. 季節性からの逸脱
5. トレンドからの逸脱

検出された異常:
""",
            
            "anomaly_explanation": """
検出された異常の説明を生成してください。

異常データ:
{anomaly_data}

正常データとの比較:
{comparison_with_normal}

コンテキスト:
{context}

以下を説明してください：
1. 異常の種類と特徴
2. 異常である理由
3. 可能な原因
4. ビジネスへの影響
5. 推奨される対応

分かりやすい説明:
""",
            
            "anomaly_severity_assessment": """
異常の重要度を評価してください。

異常詳細:
{anomaly_details}

影響範囲:
{impact_scope}

過去の事例:
{historical_cases}

以下の基準で重要度を評価してください：
1. ビジネスへの影響度（金額、顧客数等）
2. 発生頻度
3. 検出の困難さ
4. 対応の緊急性
5. 波及効果

重要度評価（critical/high/medium/low）と根拠:
"""
        }