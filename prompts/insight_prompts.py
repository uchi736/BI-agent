"""
インサイト生成用プロンプトテンプレート
分析結果から有意義なインサイトを生成するためのプロンプト
"""

from typing import Dict, Any
from .base_prompts import BasePromptManager


class InsightPromptManager(BasePromptManager):
    """インサイト生成用プロンプト管理"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "generate_insights": """
分析結果から重要なインサイトを生成してください。

分析結果:
{analysis_results}

データコンテキスト:
{data_context}

ビジネス目標:
{business_goals}

以下の観点でインサイトを生成してください：
1. 主要な発見（予想外の発見を優先）
2. トレンドと変化点
3. 相関関係と因果関係の可能性
4. 異常値とその影響
5. 改善機会
6. リスクと警告

各インサイトには以下を含めてください：
- 発見内容
- 根拠となるデータ
- ビジネスへの影響
- 推奨アクション
- 信頼度（高/中/低）

JSON形式で出力してください。
""",
            
            "trend_analysis": """
トレンド分析を実施してください。

時系列データ:
{time_series_data}

期間: {time_period}
粒度: {granularity}

以下を分析してください：
1. 全体的なトレンド（上昇/下降/横ばい）
2. トレンドの強さと持続性
3. 変化点（転換点）の特定
4. 季節性パターン
5. 周期性
6. 将来予測（短期/中期）

トレンド分析結果と解釈:
""",
            
            "comparative_insights": """
比較分析からインサイトを生成してください。

比較対象A: {entity_a}
比較対象B: {entity_b}

比較データ:
{comparison_data}

以下の観点で比較してください：
1. パフォーマンスの差異
2. 成長率の違い
3. 効率性の比較
4. 強みと弱み
5. ベストプラクティス
6. 改善ポテンシャル

比較インサイトと推奨事項:
""",
            
            "correlation_insights": """
相関関係からインサイトを導出してください。

相関マトリックス:
{correlation_matrix}

有意な相関（|r| > 0.5）:
{significant_correlations}

ドメイン知識:
{domain_knowledge}

以下を分析してください：
1. 強い正の相関とその意味
2. 強い負の相関とその意味
3. 予想外の相関関係
4. 因果関係の可能性
5. 媒介変数の存在
6. 実用的な活用方法

相関インサイトと注意点:
""",
            
            "segment_insights": """
セグメント分析からインサイトを生成してください。

セグメントデータ:
{segment_data}

セグメント定義:
{segment_definitions}

KPI:
{key_metrics}

以下を分析してください：
1. 高パフォーマンスセグメントの特徴
2. 低パフォーマンスセグメントの課題
3. 成長セグメントの識別
4. セグメント間の移動パターン
5. セグメント固有の機会
6. クロスセグメントの可能性

セグメントインサイトと戦略提案:
""",
            
            "predictive_insights": """
予測的インサイトを生成してください。

過去データ:
{historical_data}

現在の状況:
{current_state}

外部要因:
{external_factors}

以下を予測・提案してください：
1. 短期予測（1-3ヶ月）
2. 中期予測（3-12ヶ月）
3. リスクシナリオ
4. 機会シナリオ
5. 早期警告指標
6. 準備すべきアクション

予測インサイトと確信度:
""",
            
            "actionable_recommendations": """
実行可能な推奨事項を生成してください。

分析結果:
{analysis_results}

インサイト:
{insights}

制約条件:
{constraints}

リソース:
{available_resources}

以下の形式で推奨事項を作成してください：
1. 即座に実行可能なアクション（Quick Wins）
2. 短期的改善策（1-3ヶ月）
3. 中長期的戦略（3ヶ月以上）
4. 各アクションの期待効果
5. 必要なリソース
6. 成功指標（KPI）

優先順位付けされた推奨事項:
""",
            
            "insight_storytelling": """
インサイトをストーリーとして構成してください。

主要インサイト:
{key_insights}

対象オーディエンス:
{audience}

ビジネスコンテキスト:
{business_context}

以下の構成でストーリーを作成してください：
1. 状況設定（現状と課題）
2. 発見（データが示すもの）
3. 意味（なぜ重要か）
4. 影響（何が起こるか）
5. 行動（何をすべきか）
6. 期待される結果

説得力のあるストーリー:
"""
        }


class InsightQualityPromptManager(BasePromptManager):
    """インサイト品質評価用プロンプト"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "evaluate_insight_quality": """
生成されたインサイトの品質を評価してください。

インサイト:
{insight}

根拠データ:
{supporting_data}

評価基準:
{evaluation_criteria}

以下の観点で評価してください：
1. 新規性（既知でない情報か）
2. 実用性（アクションにつながるか）
3. 信頼性（データの裏付けがあるか）
4. 明確性（理解しやすいか）
5. 重要性（ビジネスへの影響度）

品質スコア（0-100）と改善提案:
""",
            
            "validate_insight_logic": """
インサイトの論理的妥当性を検証してください。

インサイト内容:
{insight_content}

分析プロセス:
{analysis_process}

仮定と前提:
{assumptions}

以下を検証してください：
1. 論理の飛躍がないか
2. データの解釈は適切か
3. 統計的誤謬はないか
4. 因果関係の誤認はないか
5. 一般化の妥当性

検証結果と懸念事項:
""",
            
            "prioritize_insights": """
インサイトの優先順位付けを行ってください。

インサイトリスト:
{insights_list}

ビジネス目標:
{business_objectives}

実行可能性:
{feasibility_factors}

以下の基準で優先順位を決定してください：
1. ビジネスインパクト
2. 実装の容易さ
3. 効果の即効性
4. リスクの大きさ
5. 投資対効果

優先順位付けされたインサイト:
"""
        }


class InsightCommunicationPromptManager(BasePromptManager):
    """インサイトコミュニケーション用プロンプト"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "executive_summary": """
経営層向けのインサイトサマリーを作成してください。

インサイト:
{insights}

ビジネス指標:
{business_metrics}

戦略的文脈:
{strategic_context}

以下の形式でサマリーを作成してください：
1. 一行要約
2. 主要な発見（3点以内）
3. ビジネスへの影響（定量的に）
4. 推奨される意思決定
5. リスクと機会
6. 次のステップ

簡潔で影響力のあるサマリー:
""",
            
            "technical_documentation": """
技術者向けのインサイト文書を作成してください。

インサイト詳細:
{detailed_insights}

分析手法:
{analysis_methods}

データソース:
{data_sources}

以下を含む文書を作成してください：
1. 分析の背景と目的
2. 使用データとその品質
3. 分析手法と仮定
4. 詳細な結果
5. 制限事項と注意点
6. 再現手順
7. 追加分析の提案

技術文書（Markdown形式）:
""",
            
            "visual_insight_design": """
インサイトの視覚的表現を設計してください。

インサイト内容:
{insight_content}

利用可能なチャートタイプ:
{available_charts}

対象オーディエンス:
{target_audience}

以下を提案してください：
1. 最適なチャートタイプ
2. 必要なデータ変換
3. 強調すべきポイント
4. 色使いとスタイル
5. アノテーション
6. インタラクティブ要素

視覚化設計案:
"""
        }