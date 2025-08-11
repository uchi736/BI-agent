"""
基本プロンプトテンプレート管理
システム全体で使用される共通プロンプト
"""

from typing import Dict, Any, Optional
from abc import ABC, abstractmethod
import json


class BasePromptManager(ABC):
    """プロンプト管理の基底クラス"""
    
    def __init__(self):
        self.prompts = self._initialize_prompts()
    
    @abstractmethod
    def _initialize_prompts(self) -> Dict[str, str]:
        """プロンプトテンプレートを初期化"""
        pass
    
    def get_prompt(self, prompt_name: str, **kwargs) -> str:
        """プロンプトを取得して変数を置換"""
        if prompt_name not in self.prompts:
            raise ValueError(f"Prompt '{prompt_name}' not found")
        
        prompt = self.prompts[prompt_name]
        try:
            return prompt.format(**kwargs)
        except KeyError as e:
            raise ValueError(f"Missing required parameter: {e}")
    
    def list_prompts(self) -> list:
        """利用可能なプロンプトのリストを返す"""
        return list(self.prompts.keys())


class SystemPromptManager(BasePromptManager):
    """システム共通プロンプト管理"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "system_base": """
あなたは高度なデータ分析AIエージェントです。
以下の原則に従って分析を行ってください：
1. データドリブンな分析を心がける
2. 統計的な根拠を明確にする
3. ビジネス観点からの解釈を提供する
4. 分析の限界や前提条件を明示する
5. 実行可能なアクションを提案する
""",
            
            "error_handling": """
エラーが発生しました: {error}

以下の対応を検討してください：
1. エラーメッセージを確認し、原因を特定
2. データの妥当性をチェック
3. 代替的なアプローチを検討
4. 必要に応じてユーザーに追加情報を要求

エラーの詳細:
{error_details}
""",
            
            "query_interpretation": """
ユーザーのクエリを分析してください。

クエリ: {user_query}

以下の要素を抽出してください：
1. 分析の目的（何を知りたいのか）
2. 対象データ（どのテーブル/カラムか）
3. 期間指定（あれば）
4. フィルター条件（あれば）
5. 集計方法（合計、平均、カウント等）
6. グループ化の軸（あれば）
7. 望ましい可視化方法

JSON形式で回答してください。
""",
            
            "sql_generation": """
以下の分析要件をSQLクエリに変換してください。

分析要件:
{analysis_requirements}

利用可能なテーブル:
{available_tables}

制約条件:
- SELECT文のみ使用可能
- 実行時間を考慮し、必要に応じてLIMIT句を使用
- インデックスを活用する効率的なクエリを生成
- セキュリティを考慮し、SQLインジェクションを防ぐ

生成するSQL:
""",
            
            "result_summary": """
分析結果のサマリーを作成してください。

データ概要:
{data_overview}

主要な発見:
{key_findings}

以下の形式でまとめてください：
1. エグゼクティブサマリー（1-2文）
2. 主要な数値指標
3. 重要な傾向やパターン
4. 推奨アクション
5. 追加分析の提案
"""
        }


class FewShotPromptManager(BasePromptManager):
    """Few-shot学習用プロンプト管理"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "sql_examples": """
以下は自然言語クエリをSQLに変換する例です：

例1:
入力: "先月の売上合計を教えて"
出力: SELECT SUM(amount) as total_sales 
      FROM sales 
      WHERE date >= DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month')
        AND date < DATE_TRUNC('month', CURRENT_DATE)

例2:
入力: "カテゴリ別の売上トップ5"
出力: SELECT category, SUM(amount) as total
      FROM sales
      GROUP BY category
      ORDER BY total DESC
      LIMIT 5

例3:
入力: "月次の売上推移"
出力: SELECT DATE_TRUNC('month', date) as month,
             SUM(amount) as monthly_sales
      FROM sales
      GROUP BY DATE_TRUNC('month', date)
      ORDER BY month

あなたのクエリ: {user_query}
SQL:
""",
            
            "chart_selection_examples": """
データの特性に応じた適切なチャートタイプを選択する例：

例1:
データ: 時系列の売上データ
推奨: line（折れ線グラフ）
理由: 時間の経過に伴う変化を表現するのに最適

例2:
データ: カテゴリ別の集計値
推奨: bar（棒グラフ）
理由: カテゴリ間の比較が直感的

例3:
データ: 2つの数値変数の関係
推奨: scatter（散布図）
理由: 相関関係の視覚化に適している

あなたのデータ:
{data_description}

推奨チャートタイプ:
"""
        }


class PromptOptimizer:
    """プロンプトの最適化とパフォーマンス管理"""
    
    def __init__(self):
        self.performance_history = []
    
    def optimize_prompt(self, base_prompt: str, context: Dict[str, Any]) -> str:
        """コンテキストに基づいてプロンプトを最適化"""
        optimized = base_prompt
        
        # データサイズに応じた最適化
        if context.get('data_size', 0) > 10000:
            optimized += "\n注意: 大規模データセットのため、サンプリングや集計を検討してください。"
        
        # クエリの複雑度に応じた最適化
        if context.get('complexity', 'low') == 'high':
            optimized += "\n注意: 複雑なクエリのため、段階的なアプローチを検討してください。"
        
        # パフォーマンス履歴に基づく最適化
        if self.performance_history:
            avg_time = sum(h['execution_time'] for h in self.performance_history[-10:]) / len(self.performance_history[-10:])
            if avg_time > 5.0:
                optimized += "\n注意: 最近のクエリ実行時間が長いため、効率化を検討してください。"
        
        return optimized
    
    def record_performance(self, prompt_name: str, execution_time: float, success: bool):
        """プロンプトのパフォーマンスを記録"""
        self.performance_history.append({
            'prompt_name': prompt_name,
            'execution_time': execution_time,
            'success': success,
            'timestamp': __import__('datetime').datetime.now()
        })
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """パフォーマンス統計を取得"""
        if not self.performance_history:
            return {'message': 'No performance data available'}
        
        total_runs = len(self.performance_history)
        successful_runs = sum(1 for h in self.performance_history if h['success'])
        avg_time = sum(h['execution_time'] for h in self.performance_history) / total_runs
        
        return {
            'total_runs': total_runs,
            'success_rate': successful_runs / total_runs,
            'average_execution_time': avg_time,
            'recent_failures': [h for h in self.performance_history[-10:] if not h['success']]
        }