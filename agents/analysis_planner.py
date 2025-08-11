"""
分析計画エージェント
DAGベースの分析計画を生成し、タスクの依存関係を管理
"""

import os
import json
import networkx as nx
from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prompts.planner_prompts import PlannerPromptManager, DAGPromptManager


class TaskType(Enum):
    """タスクタイプの定義"""
    DATA_PREP = "data_preparation"
    ANALYSIS = "analysis"
    VISUALIZATION = "visualization"
    VALIDATION = "validation"
    EXPORT = "export"


class TaskStatus(Enum):
    """タスク状態の定義"""
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class TaskPriority(Enum):
    """タスク優先度の定義"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class AnalysisTask:
    """分析タスクの定義"""
    task_id: str
    task_name: str
    task_type: TaskType
    description: str
    dependencies: List[str] = field(default_factory=list)
    priority: TaskPriority = TaskPriority.MEDIUM
    estimated_time: float = 0.0  # 秒
    status: TaskStatus = TaskStatus.PENDING
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式に変換"""
        result = asdict(self)
        result['task_type'] = self.task_type.value
        result['priority'] = self.priority.value
        result['status'] = self.status.value
        if self.started_at:
            result['started_at'] = self.started_at.isoformat()
        if self.completed_at:
            result['completed_at'] = self.completed_at.isoformat()
        return result


@dataclass
class AnalysisPlan:
    """分析計画"""
    plan_id: str
    name: str
    description: str
    tasks: List[AnalysisTask]
    dag: nx.DiGraph
    created_at: datetime = field(default_factory=datetime.now)
    total_estimated_time: float = 0.0
    critical_path: List[str] = field(default_factory=list)
    parallel_groups: List[List[str]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式に変換"""
        return {
            'plan_id': self.plan_id,
            'name': self.name,
            'description': self.description,
            'tasks': [task.to_dict() for task in self.tasks],
            'created_at': self.created_at.isoformat(),
            'total_estimated_time': self.total_estimated_time,
            'critical_path': self.critical_path,
            'parallel_groups': self.parallel_groups,
            'metadata': self.metadata
        }


class AnalysisPlanner:
    """分析計画を生成・管理するエージェント"""
    
    def __init__(self):
        self.prompt_manager = PlannerPromptManager()
        self.dag_prompt_manager = DAGPromptManager()
        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.3
        )
        self.task_counter = 0
    
    def create_plan(self, 
                   user_request: str,
                   data_profile: Dict[str, Any],
                   available_data: Dict[str, Any]) -> AnalysisPlan:
        """ユーザーリクエストから分析計画を作成"""
        
        # タスクの生成
        tasks = self._generate_tasks(user_request, data_profile, available_data)
        
        # DAGの構築
        dag = self._build_dag(tasks)
        
        # 循環依存のチェック
        if not nx.is_directed_acyclic_graph(dag):
            cycles = list(nx.simple_cycles(dag))
            raise ValueError(f"循環依存が検出されました: {cycles}")
        
        # クリティカルパスの特定
        critical_path = self._find_critical_path(dag, tasks)
        
        # 並列実行可能なグループの特定
        parallel_groups = self._identify_parallel_groups(dag)
        
        # 総実行時間の推定
        total_time = self._estimate_total_time(dag, tasks, parallel_groups)
        
        # 計画の作成
        plan = AnalysisPlan(
            plan_id=f"plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name=f"Analysis Plan for: {user_request[:50]}",
            description=user_request,
            tasks=tasks,
            dag=dag,
            total_estimated_time=total_time,
            critical_path=critical_path,
            parallel_groups=parallel_groups,
            metadata={
                'user_request': user_request,
                'data_profile_summary': self._summarize_profile(data_profile),
                'available_tables': list(available_data.keys()) if available_data else []
            }
        )
        
        return plan
    
    def _generate_tasks(self, 
                       user_request: str,
                       data_profile: Dict[str, Any],
                       available_data: Dict[str, Any]) -> List[AnalysisTask]:
        """分析タスクの生成"""
        
        prompt = self.prompt_manager.get_prompt(
            'analysis_planning',
            user_request=user_request,
            available_data=json.dumps(available_data, indent=2),
            data_profile=json.dumps(data_profile, indent=2)
        )
        
        messages = [
            SystemMessage(content="あなたは分析計画の専門家です。"),
            HumanMessage(content=prompt)
        ]
        
        response = self.llm.invoke(messages)
        content = response.content.strip()
        
        # JSON部分を抽出
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        
        try:
            plan_data = json.loads(content)
        except json.JSONDecodeError:
            # フォールバック: 基本的なタスクセットを生成
            plan_data = self._generate_fallback_tasks(user_request)
        
        # タスクオブジェクトの作成
        tasks = []
        for task_data in plan_data.get('tasks', []):
            task = AnalysisTask(
                task_id=task_data.get('task_id', f"task_{self.task_counter}"),
                task_name=task_data.get('task_name', 'Unknown Task'),
                task_type=TaskType(task_data.get('task_type', 'analysis')),
                description=task_data.get('description', ''),
                dependencies=task_data.get('dependencies', []),
                priority=TaskPriority(task_data.get('priority', 'medium')),
                estimated_time=task_data.get('estimated_time', 5.0)
            )
            tasks.append(task)
            self.task_counter += 1
        
        return tasks
    
    def _generate_fallback_tasks(self, user_request: str) -> Dict[str, Any]:
        """フォールバックタスクの生成"""
        return {
            'tasks': [
                {
                    'task_id': 'data_load',
                    'task_name': 'データ読み込み',
                    'task_type': 'data_preparation',
                    'description': '必要なデータを読み込む',
                    'dependencies': [],
                    'priority': 'high',
                    'estimated_time': 2.0
                },
                {
                    'task_id': 'data_clean',
                    'task_name': 'データクレンジング',
                    'task_type': 'data_preparation',
                    'description': 'データの品質チェックとクレンジング',
                    'dependencies': ['data_load'],
                    'priority': 'high',
                    'estimated_time': 3.0
                },
                {
                    'task_id': 'analysis',
                    'task_name': '分析実行',
                    'task_type': 'analysis',
                    'description': user_request,
                    'dependencies': ['data_clean'],
                    'priority': 'critical',
                    'estimated_time': 5.0
                },
                {
                    'task_id': 'visualization',
                    'task_name': '可視化',
                    'task_type': 'visualization',
                    'description': '分析結果の可視化',
                    'dependencies': ['analysis'],
                    'priority': 'medium',
                    'estimated_time': 3.0
                },
                {
                    'task_id': 'validation',
                    'task_name': '結果検証',
                    'task_type': 'validation',
                    'description': '分析結果の妥当性検証',
                    'dependencies': ['analysis'],
                    'priority': 'medium',
                    'estimated_time': 2.0
                }
            ]
        }
    
    def _build_dag(self, tasks: List[AnalysisTask]) -> nx.DiGraph:
        """タスクからDAGを構築"""
        dag = nx.DiGraph()
        
        # ノードの追加
        for task in tasks:
            dag.add_node(
                task.task_id,
                task=task,
                label=task.task_name,
                type=task.task_type.value,
                priority=task.priority.value,
                estimated_time=task.estimated_time
            )
        
        # エッジの追加
        for task in tasks:
            for dep_id in task.dependencies:
                if dep_id in dag.nodes:
                    dag.add_edge(dep_id, task.task_id)
        
        return dag
    
    def _find_critical_path(self, dag: nx.DiGraph, tasks: List[AnalysisTask]) -> List[str]:
        """クリティカルパスの特定"""
        if len(dag.nodes) == 0:
            return []
        
        # タスクIDと実行時間のマッピング
        task_times = {task.task_id: task.estimated_time for task in tasks}
        
        # トポロジカルソート
        try:
            topo_order = list(nx.topological_sort(dag))
        except nx.NetworkXError:
            return []
        
        # 各ノードの最早開始時刻と最遅開始時刻を計算
        earliest_start = {}
        latest_start = {}
        
        # 最早開始時刻の計算（前向き）
        for node in topo_order:
            predecessors = list(dag.predecessors(node))
            if not predecessors:
                earliest_start[node] = 0
            else:
                earliest_start[node] = max(
                    earliest_start[pred] + task_times.get(pred, 0)
                    for pred in predecessors
                )
        
        # プロジェクト完了時刻
        if topo_order:
            last_nodes = [n for n in dag.nodes if dag.out_degree(n) == 0]
            project_duration = max(
                earliest_start.get(n, 0) + task_times.get(n, 0)
                for n in last_nodes
            )
        else:
            project_duration = 0
        
        # 最遅開始時刻の計算（後ろ向き）
        for node in reversed(topo_order):
            successors = list(dag.successors(node))
            if not successors:
                latest_start[node] = project_duration - task_times.get(node, 0)
            else:
                latest_start[node] = min(
                    latest_start[succ]
                    for succ in successors
                ) - task_times.get(node, 0)
        
        # クリティカルパス上のノードを特定
        critical_nodes = [
            node for node in dag.nodes
            if abs(earliest_start.get(node, 0) - latest_start.get(node, 0)) < 0.001
        ]
        
        # クリティカルパスを構築
        if not critical_nodes:
            return []
        
        # 開始ノードから終了ノードまでのパスを見つける
        start_nodes = [n for n in critical_nodes if dag.in_degree(n) == 0]
        end_nodes = [n for n in critical_nodes if dag.out_degree(n) == 0]
        
        if start_nodes and end_nodes:
            try:
                # 最長パスを見つける
                paths = []
                for start in start_nodes:
                    for end in end_nodes:
                        try:
                            path = nx.shortest_path(dag, start, end)
                            if all(n in critical_nodes for n in path):
                                paths.append(path)
                        except nx.NetworkXNoPath:
                            continue
                
                # 最も長いパスを返す
                if paths:
                    return max(paths, key=len)
            except:
                pass
        
        return critical_nodes
    
    def _identify_parallel_groups(self, dag: nx.DiGraph) -> List[List[str]]:
        """並列実行可能なタスクグループの特定"""
        if len(dag.nodes) == 0:
            return []
        
        # レベル（深さ）ごとにノードをグループ化
        levels = {}
        
        # トポロジカルソート
        try:
            topo_order = list(nx.topological_sort(dag))
        except nx.NetworkXError:
            return []
        
        # 各ノードのレベルを計算
        for node in topo_order:
            predecessors = list(dag.predecessors(node))
            if not predecessors:
                levels[node] = 0
            else:
                levels[node] = max(levels[pred] for pred in predecessors) + 1
        
        # レベルごとにグループ化
        level_groups = {}
        for node, level in levels.items():
            if level not in level_groups:
                level_groups[level] = []
            level_groups[level].append(node)
        
        # 各レベル内で依存関係のないタスクをグループ化
        parallel_groups = []
        for level in sorted(level_groups.keys()):
            nodes = level_groups[level]
            if len(nodes) > 1:
                # 同じレベル内で相互に依存しないノードを見つける
                independent_groups = []
                for node in nodes:
                    placed = False
                    for group in independent_groups:
                        # グループ内の他のノードと依存関係がないか確認
                        if not any(
                            dag.has_edge(node, other) or dag.has_edge(other, node)
                            for other in group
                        ):
                            group.append(node)
                            placed = True
                            break
                    if not placed:
                        independent_groups.append([node])
                
                # 複数のタスクを含むグループのみを追加
                for group in independent_groups:
                    if len(group) > 1:
                        parallel_groups.append(group)
        
        return parallel_groups
    
    def _estimate_total_time(self, 
                           dag: nx.DiGraph,
                           tasks: List[AnalysisTask],
                           parallel_groups: List[List[str]]) -> float:
        """総実行時間の推定"""
        if not tasks:
            return 0.0
        
        # タスクIDと実行時間のマッピング
        task_times = {task.task_id: task.estimated_time for task in tasks}
        
        # 並列実行を考慮した推定
        if parallel_groups:
            # 各並列グループの最大実行時間を計算
            parallel_times = {}
            for group in parallel_groups:
                max_time = max(task_times.get(task_id, 0) for task_id in group)
                for task_id in group:
                    parallel_times[task_id] = max_time
            
            # 並列実行されないタスクの時間を加算
            sequential_time = sum(
                task_times.get(task_id, 0)
                for task_id in task_times
                if task_id not in parallel_times
            )
            
            # 並列グループの時間を加算（重複を避ける）
            seen_groups = set()
            for group in parallel_groups:
                group_key = tuple(sorted(group))
                if group_key not in seen_groups:
                    sequential_time += max(task_times.get(task_id, 0) for task_id in group)
                    seen_groups.add(group_key)
            
            return sequential_time
        else:
            # 並列実行なしの場合は単純に合計
            return sum(task_times.values())
    
    def _summarize_profile(self, data_profile: Dict[str, Any]) -> Dict[str, Any]:
        """データプロファイルのサマリー作成"""
        if not data_profile:
            return {}
        
        summary = {
            'total_tables': len(data_profile.get('tables', [])),
            'total_rows': sum(
                table.get('row_count', 0)
                for table in data_profile.get('tables', [])
            ),
            'quality_score': data_profile.get('overall_quality_score', 0)
        }
        
        return summary
    
    def optimize_plan(self, plan: AnalysisPlan) -> AnalysisPlan:
        """分析計画の最適化"""
        
        # DAGの最適化
        optimized_dag = self._optimize_dag(plan.dag)
        
        # タスクの優先度再評価
        self._reevaluate_priorities(plan.tasks, optimized_dag)
        
        # 並列グループの再計算
        parallel_groups = self._identify_parallel_groups(optimized_dag)
        
        # クリティカルパスの再計算
        critical_path = self._find_critical_path(optimized_dag, plan.tasks)
        
        # 総実行時間の再推定
        total_time = self._estimate_total_time(optimized_dag, plan.tasks, parallel_groups)
        
        # 最適化された計画を返す
        plan.dag = optimized_dag
        plan.parallel_groups = parallel_groups
        plan.critical_path = critical_path
        plan.total_estimated_time = total_time
        
        return plan
    
    def _optimize_dag(self, dag: nx.DiGraph) -> nx.DiGraph:
        """DAGの最適化"""
        optimized = dag.copy()
        
        # 推移的な依存関係の削除
        # A -> B -> C の関係があり、A -> C の直接エッジがある場合、A -> C を削除
        transitive_edges = []
        for node in optimized.nodes:
            successors = list(optimized.successors(node))
            for succ in successors:
                # successorの後続ノードを取得
                succ_successors = nx.descendants(optimized, succ)
                # 直接エッジがある後続ノードを見つける
                for desc in succ_successors:
                    if optimized.has_edge(node, desc):
                        transitive_edges.append((node, desc))
        
        # 推移的エッジを削除
        for edge in transitive_edges:
            optimized.remove_edge(*edge)
        
        return optimized
    
    def _reevaluate_priorities(self, tasks: List[AnalysisTask], dag: nx.DiGraph):
        """タスクの優先度を再評価"""
        for task in tasks:
            # クリティカルパス上のタスクは優先度を上げる
            if task.task_id in self._find_critical_path(dag, tasks):
                if task.priority != TaskPriority.CRITICAL:
                    task.priority = TaskPriority.HIGH
            
            # 多くのタスクに依存されているタスクの優先度を上げる
            out_degree = dag.out_degree(task.task_id)
            if out_degree > 3:
                if task.priority == TaskPriority.LOW:
                    task.priority = TaskPriority.MEDIUM
                elif task.priority == TaskPriority.MEDIUM:
                    task.priority = TaskPriority.HIGH
    
    def validate_plan(self, plan: AnalysisPlan) -> Tuple[bool, List[str]]:
        """計画の妥当性検証"""
        issues = []
        
        # 循環依存のチェック
        if not nx.is_directed_acyclic_graph(plan.dag):
            cycles = list(nx.simple_cycles(plan.dag))
            issues.append(f"循環依存が存在: {cycles}")
        
        # 孤立したタスクのチェック
        isolated_nodes = list(nx.isolates(plan.dag))
        if isolated_nodes:
            issues.append(f"孤立したタスク: {isolated_nodes}")
        
        # 未定義の依存関係のチェック
        all_task_ids = {task.task_id for task in plan.tasks}
        for task in plan.tasks:
            undefined_deps = [
                dep for dep in task.dependencies
                if dep not in all_task_ids
            ]
            if undefined_deps:
                issues.append(f"タスク '{task.task_id}' に未定義の依存関係: {undefined_deps}")
        
        # 実行時間の妥当性チェック
        if plan.total_estimated_time > 3600:  # 1時間以上
            issues.append(f"推定実行時間が長すぎる: {plan.total_estimated_time/60:.1f}分")
        
        return len(issues) == 0, issues
    
    def export_plan(self, plan: AnalysisPlan, format: str = 'json') -> str:
        """計画のエクスポート"""
        if format == 'json':
            return json.dumps(plan.to_dict(), indent=2, ensure_ascii=False)
        
        elif format == 'mermaid':
            # Mermaid記法でDAGを表現
            mermaid = "graph TD\n"
            
            # ノードの追加
            for task in plan.tasks:
                label = task.task_name.replace(' ', '_')
                style = self._get_mermaid_style(task.priority)
                mermaid += f"    {task.task_id}[{label}]{style}\n"
            
            # エッジの追加
            for task in plan.tasks:
                for dep in task.dependencies:
                    mermaid += f"    {dep} --> {task.task_id}\n"
            
            return mermaid
        
        elif format == 'gantt':
            # ガントチャート形式
            gantt = "# ガントチャート\n\n"
            gantt += "| タスク | 開始 | 期間(秒) | 依存 |\n"
            gantt += "|--------|------|----------|------|\n"
            
            for task in plan.tasks:
                deps = ', '.join(task.dependencies) if task.dependencies else '-'
                gantt += f"| {task.task_name} | - | {task.estimated_time} | {deps} |\n"
            
            return gantt
        
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _get_mermaid_style(self, priority: TaskPriority) -> str:
        """優先度に応じたMermaidスタイルを返す"""
        styles = {
            TaskPriority.CRITICAL: ":::critical",
            TaskPriority.HIGH: ":::high",
            TaskPriority.MEDIUM: "",
            TaskPriority.LOW: ":::low"
        }
        return styles.get(priority, "")


if __name__ == "__main__":
    # テスト実行
    planner = AnalysisPlanner()
    
    # サンプルリクエスト
    user_request = "売上データの月次推移を分析し、カテゴリ別の傾向を可視化してください"
    
    # サンプルデータプロファイル
    data_profile = {
        'tables': [
            {
                'name': 'sales',
                'row_count': 10000,
                'columns': ['date', 'amount', 'category']
            }
        ],
        'overall_quality_score': 85.0
    }
    
    # サンプル利用可能データ
    available_data = {
        'sales': ['date', 'amount', 'category', 'region']
    }
    
    # 計画の作成
    plan = planner.create_plan(user_request, data_profile, available_data)
    
    print("=== 分析計画 ===")
    print(f"計画ID: {plan.plan_id}")
    print(f"タスク数: {len(plan.tasks)}")
    print(f"推定実行時間: {plan.total_estimated_time:.1f}秒")
    print(f"クリティカルパス: {' -> '.join(plan.critical_path)}")
    print(f"並列実行可能グループ: {plan.parallel_groups}")
    
    # 検証
    is_valid, issues = planner.validate_plan(plan)
    print(f"\n計画の妥当性: {'OK' if is_valid else 'NG'}")
    if issues:
        print("問題点:")
        for issue in issues:
            print(f"  - {issue}")
    
    # エクスポート
    with open("analysis_plan.json", "w", encoding="utf-8") as f:
        f.write(planner.export_plan(plan, format='json'))
    
    with open("analysis_plan.md", "w", encoding="utf-8") as f:
        f.write(planner.export_plan(plan, format='mermaid'))
    
    print("\n計画を analysis_plan.json と analysis_plan.md に保存しました")