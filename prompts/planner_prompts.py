"""
分析計画用プロンプトテンプレート
DAGベースの分析計画生成のためのプロンプト
"""

from typing import Dict, Any
from .base_prompts import BasePromptManager


class PlannerPromptManager(BasePromptManager):
    """分析計画用プロンプト管理"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "analysis_planning": """
ユーザーの分析要求から詳細な分析計画を作成してください。

分析要求: {user_request}

利用可能なデータ:
{available_data}

データプロファイル:
{data_profile}

以下の形式で分析計画を作成してください：

1. 分析の目的と期待される成果
2. 必要なデータと前処理
3. 分析タスクのリスト（各タスクには以下を含む）
   - task_id: タスクの一意識別子
   - task_name: タスク名
   - task_type: タスクの種類（data_prep, analysis, visualization, validation）
   - dependencies: 依存するタスクのIDリスト
   - description: タスクの詳細説明
   - estimated_time: 推定実行時間（秒）
   - priority: 優先度（high, medium, low）
4. 分析の制約と前提条件
5. リスクと対策

JSON形式で出力してください。
""",
            
            "task_decomposition": """
複雑な分析タスクを実行可能な小タスクに分解してください。

メインタスク: {main_task}
タスクの目的: {task_purpose}
入力データ: {input_data}
期待される出力: {expected_output}

以下の基準で分解してください：
1. 各サブタスクは独立して実行可能
2. 適切な粒度（細かすぎず、粗すぎず）
3. 並列実行可能なタスクの識別
4. データフローの明確化
5. エラーハンドリングポイントの設定

サブタスクリスト（JSON形式）:
""",
            
            "dependency_analysis": """
分析タスク間の依存関係を分析してください。

タスクリスト:
{task_list}

以下を判定してください：
1. 直接的な依存関係（あるタスクの出力が別のタスクの入力）
2. リソースの競合（同じデータへの同時アクセス）
3. 論理的な実行順序
4. 並列実行可能なタスクグループ
5. クリティカルパス（最も時間がかかる経路）

依存関係マトリックスをJSON形式で出力してください。
""",
            
            "optimization_suggestions": """
分析計画の最適化提案を行ってください。

現在の計画:
{current_plan}

実行環境:
{execution_environment}

以下の観点で最適化を提案してください：
1. 並列化の機会
2. キャッシュの活用
3. 不要なタスクの削除
4. タスクの統合可能性
5. リソース使用の効率化
6. 実行順序の最適化

最適化提案（優先度付き）:
""",
            
            "recipe_selection": """
分析要求に適したレシピ（定型分析パターン）を選択してください。

分析要求: {analysis_request}
利用可能なレシピ:
{available_recipes}

データ特性:
{data_characteristics}

以下を考慮して選択してください：
1. 要求との適合度
2. データ特性との相性
3. 必要なカスタマイズ
4. 実行時間の見積もり
5. 成功確率

推奨レシピ:
""",
            
            "plan_validation": """
作成された分析計画の妥当性を検証してください。

分析計画:
{analysis_plan}

データ制約:
{data_constraints}

ビジネス要件:
{business_requirements}

以下の観点で検証してください：
1. タスクの完全性（必要なタスクが全て含まれているか）
2. 依存関係の整合性（循環依存がないか）
3. リソースの利用可能性
4. 時間制約の達成可能性
5. データ品質要件の満足
6. 出力の妥当性

検証結果と改善提案:
""",
            
            "adaptive_replanning": """
実行中のエラーや状況変化に応じて計画を修正してください。

元の計画:
{original_plan}

発生した問題:
{issues}

現在の進捗:
{current_progress}

利用可能なリソース:
{available_resources}

以下の修正を検討してください：
1. 失敗したタスクの代替案
2. 依存関係の再構築
3. 優先度の再評価
4. リソースの再配分
5. 部分的な結果での継続可能性

修正計画（JSON形式）:
""",
            
            "execution_monitoring": """
分析計画の実行状況を評価してください。

計画:
{plan}

実行ログ:
{execution_log}

メトリクス:
{metrics}

以下を評価してください：
1. 進捗率
2. 予定との乖離
3. ボトルネック
4. リソース使用状況
5. 品質指標
6. リスクの顕在化

状況評価と推奨アクション:
"""
        }


class DAGPromptManager(BasePromptManager):
    """DAG（有向非巡環グラフ）操作用プロンプト"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "dag_construction": """
タスクリストからDAGを構築してください。

タスクリスト:
{tasks}

各タスクの依存関係:
{dependencies}

以下の形式でDAGを定義してください：
{{
    "nodes": [
        {{
            "id": "task_id",
            "label": "task_name",
            "type": "task_type",
            "level": 0  // DAG内のレベル（深さ）
        }}
    ],
    "edges": [
        {{
            "from": "source_task_id",
            "to": "target_task_id",
            "type": "dependency_type"
        }}
    ],
    "execution_order": ["task1", "task2", ...],
    "parallel_groups": [
        ["task3", "task4"],  // 並列実行可能
        ["task5", "task6"]
    ]
}}
""",
            
            "critical_path_analysis": """
DAGのクリティカルパスを特定してください。

DAG構造:
{dag_structure}

タスク実行時間:
{task_durations}

以下を分析してください：
1. クリティカルパス（最長経路）
2. 全体の最小実行時間
3. 各タスクのスラック時間
4. ボトルネックタスク
5. 並列度の改善余地

分析結果（JSON形式）:
""",
            
            "dag_optimization": """
DAGを最適化してください。

現在のDAG:
{current_dag}

最適化目標:
- 実行時間の最小化
- リソース使用の平準化
- 並列度の最大化

制約条件:
{constraints}

最適化されたDAG構造を出力してください。
""",
            
            "cycle_detection": """
DAGの循環依存を検出してください。

グラフ構造:
{graph}

もし循環が見つかった場合：
1. 循環を構成するノードリスト
2. 循環を解消する提案
3. 影響を受けるタスク

検出結果:
"""
        }


class PlanExecutionPromptManager(BasePromptManager):
    """計画実行用プロンプト"""
    
    def _initialize_prompts(self) -> Dict[str, str]:
        return {
            "task_execution_guide": """
タスクの実行ガイドを作成してください。

タスク: {task_name}
タスクタイプ: {task_type}
入力: {inputs}
期待される出力: {expected_outputs}
依存関係: {dependencies}

以下を含むガイドを作成してください：
1. 実行手順（ステップバイステップ）
2. 必要なリソース
3. 想定される問題と対処法
4. 成功基準
5. 検証方法

実行ガイド:
""",
            
            "parallel_execution_strategy": """
並列実行戦略を立案してください。

並列実行可能タスク:
{parallel_tasks}

利用可能リソース:
{available_resources}

制約:
{constraints}

以下を決定してください：
1. 最適な並列度
2. タスクのグループ化
3. リソース割り当て
4. 同期ポイント
5. エラー処理戦略

実行戦略（JSON形式）:
""",
            
            "progress_reporting": """
進捗レポートを生成してください。

計画全体:
{overall_plan}

完了タスク:
{completed_tasks}

実行中タスク:
{running_tasks}

待機中タスク:
{pending_tasks}

問題リスト:
{issues}

以下を含むレポートを作成してください：
1. 全体進捗率
2. 予定との差異
3. 主要な成果
4. 直面している課題
5. 次のマイルストーン
6. 推奨アクション

レポート（Markdown形式）:
""",
            
            "failure_recovery": """
タスク失敗からの回復戦略を提案してください。

失敗したタスク:
{failed_task}

エラー詳細:
{error_details}

依存するタスク:
{dependent_tasks}

実行済みタスク:
{completed_tasks}

以下の回復オプションを検討してください：
1. リトライ（条件付き）
2. 代替タスクの実行
3. 部分的な結果での継続
4. ロールバック
5. 手動介入の要請

推奨する回復戦略:
"""
        }