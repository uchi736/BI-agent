"""
AI統合ワークフロー
各AIエージェントを統合し、エンドツーエンドの分析フローを実現
"""

import os
import json
import duckdb
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor
from langgraph.graph import StateGraph, START, END

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.data_profiler import DataProfiler, ProfileReport
from agents.analysis_planner import AnalysisPlanner, AnalysisPlan
from agents.validator import MultiLayerValidator, ValidationResult
from agents.insight_generator import InsightGenerator, InsightReport
from recipes.base_recipe import recipe_registry
from core.langgraph_nodes import BIAgentState, execute_query
from core.sql_generator import AdvancedSQLGenerator
from core.cache_manager import get_cache_manager
from core.error_handler import get_error_handler


@dataclass
class AIAnalysisState:
    """AI分析の状態管理"""
    request_id: str
    user_query: str
    mode: str  # 'basic' or 'advanced'
    
    # データプロファイリング
    profile_report: Optional[ProfileReport] = None
    
    # 分析計画
    analysis_plan: Optional[AnalysisPlan] = None
    selected_recipe: Optional[str] = None
    
    # SQL実行
    generated_sql: Optional[str] = None
    query_results: Optional[pd.DataFrame] = None
    
    # 検証
    validation_result: Optional[ValidationResult] = None
    
    # インサイト
    insight_report: Optional[InsightReport] = None
    
    # 可視化
    visualization_spec: Optional[Dict[str, Any]] = None
    
    # エラーとメタデータ
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


class AIWorkflow:
    """AI統合ワークフローマネージャー"""
    
    def __init__(self, db_path: str = "database/bi_data.db"):
        self.db_path = db_path
        self.profiler = DataProfiler(db_path)
        self.planner = AnalysisPlanner()
        self.validator = MultiLayerValidator()
        self.insight_generator = InsightGenerator()
        self.sql_generator = AdvancedSQLGenerator()
        self.cache_manager = get_cache_manager()
        self.error_handler = get_error_handler()
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def execute_advanced_analysis(self, user_query: str, options: Dict[str, Any] = None) -> AIAnalysisState:
        """高度なAI分析の実行"""
        
        request_id = f"ai_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        state = AIAnalysisState(
            request_id=request_id,
            user_query=user_query,
            mode='advanced'
        )
        
        try:
            # 1. データプロファイリング（キャッシュチェック）
            cache_key = f"profile_{self.db_path}"
            profile_report = self.cache_manager.get(cache_key)
            
            if not profile_report:
                self.error_handler.log_info("データプロファイリング開始")
                profile_report = await self._run_profiling()
                self.cache_manager.set(cache_key, profile_report, ttl=3600)  # 1時間キャッシュ
            
            state.profile_report = profile_report
            
            # 2. 分析計画の生成
            self.error_handler.log_info("分析計画生成開始")
            analysis_plan = await self._create_analysis_plan(user_query, profile_report)
            state.analysis_plan = analysis_plan
            
            # 3. レシピの選択（該当する場合）
            selected_recipe = self._select_recipe(user_query, profile_report)
            state.selected_recipe = selected_recipe
            
            # 4. SQL生成と実行
            self.error_handler.log_info("SQL生成・実行開始")
            sql, results = await self._execute_sql_analysis(user_query, selected_recipe)
            state.generated_sql = sql
            state.query_results = results
            
            # 5. データ検証
            if results is not None and not results.empty:
                self.error_handler.log_info("データ検証開始")
                validation_result = await self._validate_results(results, user_query)
                state.validation_result = validation_result
                
                # 検証警告の記録
                if validation_result.warning_checks > 0:
                    for check in validation_result.checks:
                        if check.status.value == 'warning':
                            state.warnings.append(check.message)
            
            # 6. インサイト生成
            if results is not None and not results.empty:
                self.error_handler.log_info("インサイト生成開始")
                insight_report = await self._generate_insights(
                    results, 
                    {'sql': sql, 'plan': analysis_plan},
                    {'user_query': user_query}
                )
                state.insight_report = insight_report
            
            # 7. 可視化仕様の生成
            if results is not None and not results.empty:
                self.error_handler.log_info("可視化仕様生成開始")
                viz_spec = await self._generate_visualization(results, user_query, insight_report)
                state.visualization_spec = viz_spec
            
            state.completed_at = datetime.now()
            state.metadata['execution_time'] = (state.completed_at - state.created_at).total_seconds()
            
            self.error_handler.log_info(f"AI分析完了: {request_id}")
            
        except Exception as e:
            self.error_handler.logger.error(f"AI分析エラー: {e}", exc_info=True)
            state.errors.append(str(e))
        
        return state
    
    async def execute_basic_analysis(self, user_query: str) -> AIAnalysisState:
        """基本分析の実行（既存のLangGraphフロー）"""
        
        request_id = f"basic_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        state = AIAnalysisState(
            request_id=request_id,
            user_query=user_query,
            mode='basic'
        )
        
        try:
            # 既存のLangGraphフローを実行
            result = execute_query(user_query)
            
            # 結果をAIAnalysisStateにマッピング
            state.generated_sql = result.get('generated_sql')
            
            if result.get('fetched_data'):
                state.query_results = pd.DataFrame(result['fetched_data'])
            
            state.visualization_spec = result.get('vega_lite_spec')
            
            if result.get('error'):
                state.errors.append(result['error'])
            
            state.completed_at = datetime.now()
            
        except Exception as e:
            self.error_handler.logger.error(f"基本分析エラー: {e}", exc_info=True)
            state.errors.append(str(e))
        
        return state
    
    async def _run_profiling(self) -> ProfileReport:
        """非同期でプロファイリング実行"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self.profiler.profile_database
        )
    
    async def _create_analysis_plan(self, user_query: str, profile_report: ProfileReport) -> AnalysisPlan:
        """非同期で分析計画生成"""
        loop = asyncio.get_event_loop()
        
        # プロファイルレポートをシンプルな辞書に変換
        profile_dict = {
            'tables': [
                {
                    'name': table.name,
                    'row_count': table.row_count,
                    'columns': [col.name for col in table.columns]
                }
                for table in profile_report.table_profiles
            ],
            'overall_quality_score': profile_report.overall_quality_score
        }
        
        available_data = {
            table.name: [col.name for col in table.columns]
            for table in profile_report.table_profiles
        }
        
        return await loop.run_in_executor(
            self.executor,
            self.planner.create_plan,
            user_query,
            profile_dict,
            available_data
        )
    
    def _select_recipe(self, user_query: str, profile_report: ProfileReport) -> Optional[str]:
        """適切なレシピの選択"""
        profile_dict = {
            'tables': [table.name for table in profile_report.table_profiles]
        }
        
        recommended_recipe = recipe_registry.recommend_recipe(user_query, profile_dict)
        
        if recommended_recipe:
            self.error_handler.log_info(f"レシピ選択: {recommended_recipe.name}")
            return recommended_recipe.name
        
        return None
    
    async def _execute_sql_analysis(self, user_query: str, recipe_name: Optional[str]) -> Tuple[str, pd.DataFrame]:
        """SQL生成と実行"""
        loop = asyncio.get_event_loop()
        
        # レシピベースまたは通常のSQL生成
        if recipe_name:
            recipe = recipe_registry.get(recipe_name)
            if recipe:
                # レシピパラメータの推定（簡易版）
                params = self._estimate_recipe_params(user_query, recipe)
                sql = recipe.generate_sql(params)
            else:
                sql = self.sql_generator.generate_sql(user_query)
        else:
            sql = self.sql_generator.generate_sql(user_query)
        
        # SQL実行
        def execute_sql():
            conn = duckdb.connect(self.db_path, read_only=True)
            try:
                result = conn.execute(sql).fetchdf()
                return result
            finally:
                conn.close()
        
        results = await loop.run_in_executor(self.executor, execute_sql)
        
        return sql, results
    
    def _estimate_recipe_params(self, user_query: str, recipe: Any) -> Dict[str, Any]:
        """レシピパラメータの推定"""
        params = {}
        
        # デフォルト値を使用
        for param in recipe.parameters:
            if param.default_value is not None:
                params[param.name] = param.default_value
        
        # クエリから推定（簡易版）
        query_lower = user_query.lower()
        
        # テーブル名の推定
        if 'sales' in query_lower or '売上' in query_lower:
            params['table_name'] = 'sales'
        elif 'customer' in query_lower or '顧客' in query_lower:
            params['table_name'] = 'customers'
        elif 'survey' in query_lower or 'アンケート' in query_lower:
            params['table_name'] = 'surveys'
        
        # 期間の推定
        if '月次' in query_lower or '月ごと' in query_lower:
            params['granularity'] = 'month'
        elif '日次' in query_lower or '日ごと' in query_lower:
            params['granularity'] = 'day'
        elif '年次' in query_lower or '年ごと' in query_lower:
            params['granularity'] = 'year'
        
        return params
    
    async def _validate_results(self, data: pd.DataFrame, user_query: str) -> ValidationResult:
        """非同期でデータ検証"""
        loop = asyncio.get_event_loop()
        
        context = {
            'user_query': user_query,
            'data_shape': data.shape,
            'columns': list(data.columns)
        }
        
        return await loop.run_in_executor(
            self.executor,
            self.validator.validate,
            data,
            context
        )
    
    async def _generate_insights(self, data: pd.DataFrame, analysis_results: Dict[str, Any], context: Dict[str, Any]) -> InsightReport:
        """非同期でインサイト生成"""
        loop = asyncio.get_event_loop()
        
        return await loop.run_in_executor(
            self.executor,
            self.insight_generator.generate_insights,
            data,
            analysis_results,
            context
        )
    
    async def _generate_visualization(self, data: pd.DataFrame, user_query: str, insight_report: Optional[InsightReport]) -> Dict[str, Any]:
        """可視化仕様の生成"""
        
        # データの特性から適切なチャートタイプを判定
        chart_type = self._determine_chart_type(data, user_query)
        
        # 基本的なVega-Lite仕様
        spec = {
            "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
            "data": {"values": data.head(1000).to_dict('records')},  # 最大1000行
            "mark": chart_type,
            "encoding": self._determine_encoding(data, chart_type),
            "width": 600,
            "height": 400
        }
        
        # インサイトに基づく強調
        if insight_report and insight_report.insights:
            top_insight = insight_report.insights[0]
            if top_insight.visualization_suggestion:
                # インサイトの推奨を適用
                spec.update(top_insight.visualization_suggestion)
        
        return spec
    
    def _determine_chart_type(self, data: pd.DataFrame, user_query: str) -> str:
        """チャートタイプの決定"""
        query_lower = user_query.lower()
        
        # クエリベースの判定
        if any(word in query_lower for word in ['推移', 'トレンド', '時系列']):
            return 'line'
        elif any(word in query_lower for word in ['比較', 'ランキング', 'トップ']):
            return 'bar'
        elif any(word in query_lower for word in ['分布', 'ヒストグラム']):
            return 'bar'
        elif any(word in query_lower for word in ['相関', '関係']):
            return 'point'
        
        # データベースの判定
        if self._has_temporal_column(data):
            return 'line'
        elif len(data) <= 20:
            return 'bar'
        else:
            return 'bar'
    
    def _determine_encoding(self, data: pd.DataFrame, chart_type: str) -> Dict[str, Any]:
        """エンコーディングの決定"""
        encoding = {}
        
        columns = list(data.columns)
        numeric_cols = data.select_dtypes(include=['number']).columns.tolist()
        
        if chart_type == 'line':
            # 時系列カラムを探す
            time_col = self._find_temporal_column(data)
            if time_col:
                encoding['x'] = {"field": time_col, "type": "temporal"}
            elif columns:
                encoding['x'] = {"field": columns[0], "type": "ordinal"}
            
            if numeric_cols:
                encoding['y'] = {"field": numeric_cols[0], "type": "quantitative"}
        
        elif chart_type == 'bar':
            if columns:
                encoding['x'] = {"field": columns[0], "type": "nominal"}
            if numeric_cols:
                encoding['y'] = {"field": numeric_cols[0], "type": "quantitative"}
        
        elif chart_type == 'point':
            if len(numeric_cols) >= 2:
                encoding['x'] = {"field": numeric_cols[0], "type": "quantitative"}
                encoding['y'] = {"field": numeric_cols[1], "type": "quantitative"}
        
        return encoding
    
    def _has_temporal_column(self, data: pd.DataFrame) -> bool:
        """時系列カラムの存在確認"""
        for col in data.columns:
            if pd.api.types.is_datetime64_any_dtype(data[col]):
                return True
            if col.lower() in ['date', 'time', 'timestamp', 'month', 'year']:
                return True
        return False
    
    def _find_temporal_column(self, data: pd.DataFrame) -> Optional[str]:
        """時系列カラムの検索"""
        for col in data.columns:
            if pd.api.types.is_datetime64_any_dtype(data[col]):
                return col
            if col.lower() in ['date', 'time', 'timestamp', 'month', 'year']:
                return col
        return None
    
    def export_analysis_result(self, state: AIAnalysisState, format: str = 'json') -> str:
        """分析結果のエクスポート"""
        
        if format == 'json':
            result = {
                'request_id': state.request_id,
                'user_query': state.user_query,
                'mode': state.mode,
                'created_at': state.created_at.isoformat(),
                'completed_at': state.completed_at.isoformat() if state.completed_at else None,
                'generated_sql': state.generated_sql,
                'errors': state.errors,
                'warnings': state.warnings,
                'metadata': state.metadata
            }
            
            # 各レポートの追加
            if state.profile_report:
                result['profile_summary'] = {
                    'tables': len(state.profile_report.table_profiles),
                    'quality_score': state.profile_report.overall_quality_score
                }
            
            if state.insight_report:
                result['insights'] = [
                    {
                        'title': i.title,
                        'description': i.description,
                        'priority': i.priority.value,
                        'confidence': i.confidence
                    }
                    for i in state.insight_report.insights[:5]
                ]
            
            if state.validation_result:
                result['validation'] = {
                    'status': state.validation_result.overall_status.value,
                    'quality_score': state.validation_result.quality_score
                }
            
            return json.dumps(result, indent=2, ensure_ascii=False, default=str)
        
        else:
            raise ValueError(f"Unsupported format: {format}")


# 非同期実行のヘルパー関数
def run_ai_analysis(user_query: str, mode: str = 'advanced', options: Dict[str, Any] = None) -> AIAnalysisState:
    """AI分析の同期的実行"""
    workflow = AIWorkflow()
    
    if mode == 'advanced':
        return asyncio.run(workflow.execute_advanced_analysis(user_query, options))
    else:
        return asyncio.run(workflow.execute_basic_analysis(user_query))


if __name__ == "__main__":
    # テスト実行
    test_query = "売上の月次推移を分析して、カテゴリ別の傾向も教えて"
    
    print("AI分析開始...")
    result = run_ai_analysis(test_query, mode='advanced')
    
    print(f"\n分析完了: {result.request_id}")
    print(f"実行時間: {result.metadata.get('execution_time', 0):.2f}秒")
    
    if result.errors:
        print(f"エラー: {result.errors}")
    
    if result.insight_report:
        print(f"\nインサイト数: {len(result.insight_report.insights)}")
        print("主要なインサイト:")
        for insight in result.insight_report.insights[:3]:
            print(f"- {insight.title}: {insight.description}")
    
    # 結果のエクスポート
    with open("ai_analysis_result.json", "w", encoding="utf-8") as f:
        f.write(workflow.export_analysis_result(result))
    
    print("\n結果を ai_analysis_result.json に保存しました")