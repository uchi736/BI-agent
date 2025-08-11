"""
LangGraphノード定義
自然言語クエリからSQL生成、データ取得、チャート選択を行う
"""

import os
import re
import duckdb
from typing import Dict, Any, List, Optional, TypedDict
from datetime import datetime
from decimal import Decimal
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from core.sql_generator import AdvancedSQLGenerator
from core.cache_manager import get_cache_manager
from core.error_handler import get_error_handler, with_error_handling

# 環境変数の読み込み
load_dotenv()


class BIAgentState(TypedDict):
    """エージェントの状態定義"""
    user_query: str
    parsed_intent: Optional[Dict[str, Any]]
    generated_sql: Optional[str]
    fetched_data: Optional[List[Dict[str, Any]]]
    chart_type: Optional[str]
    vega_lite_spec: Optional[Dict[str, Any]]
    error: Optional[str]
    is_valid: bool


class NLQueryNode:
    """自然言語クエリ解析ノード"""
    
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.3"))
        )
    
    def __call__(self, state: BIAgentState) -> BIAgentState:
        """自然言語クエリを解析"""
        try:
            system_prompt = """
            ユーザーのクエリを分析して、以下の情報を抽出してください：
            - query_type: 'aggregation', 'time_series', 'distribution', 'ranking', 'comparison'
            - target_table: 対象テーブル名（sales, customers, surveys等）
            - metrics: 集計したい指標のリスト
            - dimensions: グループ化する次元のリスト
            - filters: フィルタ条件の辞書
            - time_range: 時間範囲（月次、週次、年次など）
            
            JSON形式で回答してください。
            """
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=state['user_query'])
            ]
            
            response = self.llm.invoke(messages)
            content = response.content.strip()
            
            # JSON部分を抽出
            import json
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            try:
                parsed_intent = json.loads(content)
            except json.JSONDecodeError:
                # フォールバック: 基本的な解析
                parsed_intent = self._fallback_parse(state['user_query'])
            
            state['parsed_intent'] = parsed_intent
            
        except Exception as e:
            state['error'] = f"クエリ解析エラー: {str(e)}"
            state['is_valid'] = False
        
        return state
    
    def _fallback_parse(self, query: str) -> Dict[str, Any]:
        """フォールバック解析"""
        query_lower = query.lower()
        
        # テーブル検出
        table = 'sales'  # デフォルト
        if 'customer' in query_lower or '顧客' in query_lower:
            table = 'customers'
        elif 'survey' in query_lower or 'アンケート' in query_lower:
            table = 'surveys'
        
        # クエリタイプ検出
        query_type = 'aggregation'
        if any(word in query_lower for word in ['推移', '月次', '週次', '年次', 'trend']):
            query_type = 'time_series'
        elif any(word in query_lower for word in ['分布', 'distribution']):
            query_type = 'distribution'
        elif any(word in query_lower for word in ['ランキング', 'トップ', 'top', 'ranking']):
            query_type = 'ranking'
        
        # 時間範囲の検出
        time_range = None
        if '月次' in query_lower or '月ごと' in query_lower:
            time_range = '月次'
        elif '週次' in query_lower or '週ごと' in query_lower:
            time_range = '週次'
        elif '年次' in query_lower or '年ごと' in query_lower:
            time_range = '年次'
        
        return {
            'query_type': query_type,
            'target_table': table,
            'metrics': ['amount'] if table == 'sales' else ['count'],
            'dimensions': ['date'] if query_type == 'time_series' else ['category'],
            'filters': {},
            'time_range': time_range
        }


class SQLGeneratorNode:
    """SQL生成ノード"""
    
    def __init__(self):
        self.generator = AdvancedSQLGenerator()
    
    def __call__(self, state: BIAgentState) -> BIAgentState:
        """SQLクエリを生成"""
        try:
            # 高精度SQL生成器を使用
            sql = self.generator.generate_sql(state['user_query'])
            
            # SQLの妥当性検証
            if not self.generator.validate_sql(sql):
                state['error'] = "生成されたSQLが無効です"
                state['is_valid'] = False
                return state
            
            state['generated_sql'] = sql
            
        except Exception as e:
            state['error'] = f"SQL生成エラー: {str(e)}"
            state['is_valid'] = False
        
        return state


class DataFetcherNode:
    """データ取得ノード"""
    
    def __init__(self):
        self.db_path = os.getenv("DATABASE_PATH", "database/bi_data.db")
    
    def __call__(self, state: BIAgentState) -> BIAgentState:
        """DuckDBからデータを取得"""
        conn = None
        try:
            if not state.get('generated_sql'):
                state['error'] = "SQLが生成されていません"
                state['is_valid'] = False
                return state
            
            conn = duckdb.connect(self.db_path, read_only=True)
            
            # SQL実行
            result = conn.execute(state['generated_sql'])
            
            # データ取得
            columns = [desc[0] for desc in result.description]
            rows = result.fetchall()
            
            # 辞書形式に変換
            data = []
            for row in rows:
                record = {}
                for i, col in enumerate(columns):
                    value = row[i]
                    # Timestamp型をISO形式の文字列に変換
                    if hasattr(value, 'isoformat'):
                        record[col] = value.isoformat()
                    # Decimal型をfloatに変換
                    elif isinstance(value, Decimal):
                        record[col] = float(value)
                    else:
                        record[col] = value
                data.append(record)
            
            state['fetched_data'] = data
            
            if not data:
                state['error'] = "データが見つかりませんでした"
                
        except Exception as e:
            state['error'] = f"データ取得エラー: {str(e)}"
            state['is_valid'] = False
        finally:
            if conn:
                conn.close()
        
        return state


class ChartSelectorNode:
    """チャートタイプ選択ノード"""
    
    def __call__(self, state: BIAgentState) -> BIAgentState:
        """データに基づいてチャートタイプを選択"""
        try:
            if not state.get('fetched_data'):
                state['chart_type'] = 'table'
                return state
            
            data = state['fetched_data']
            if not data:
                state['chart_type'] = 'table'
                return state
            
            # カラム名から推測
            columns = list(data[0].keys())
            chart_type = self._infer_chart_type(columns, data)
            
            state['chart_type'] = chart_type
            
        except Exception as e:
            state['error'] = f"チャート選択エラー: {str(e)}"
            state['chart_type'] = 'table'
        
        return state
    
    def _infer_chart_type(self, columns: List[str], data: List[Dict]) -> str:
        """チャートタイプを推測"""
        # 時系列データ
        time_fields = ['date', 'month', 'week', 'year', 'quarter', 'day']
        if any(field in columns for field in time_fields):
            return 'line'
        
        # カテゴリデータ
        if 'category' in columns or 'region' in columns or 'segment' in columns:
            if len(data) <= 10:
                return 'bar'
            else:
                return 'horizontal_bar'
        
        # 分布データ
        if 'satisfaction' in columns or 'age' in columns:
            return 'bar'
        
        # 2つの数値変数
        numeric_cols = [col for col in columns if any(
            keyword in col for keyword in ['amount', 'quantity', 'score', 'count']
        )]
        if len(numeric_cols) >= 2:
            return 'scatter'
        
        # デフォルト
        return 'bar' if len(data) <= 20 else 'table'


def create_graph() -> StateGraph:
    """LangGraphを構築"""
    from core.visualization_nodes import (
        SpecGeneratorNode,
        SpecValidatorNode,
        SpecFixerNode
    )
    
    # グラフの作成
    workflow = StateGraph(BIAgentState)
    
    # ノードの追加
    workflow.add_node("parse_query", NLQueryNode())
    workflow.add_node("generate_sql", SQLGeneratorNode())
    workflow.add_node("fetch_data", DataFetcherNode())
    workflow.add_node("select_chart", ChartSelectorNode())
    workflow.add_node("generate_spec", SpecGeneratorNode())
    workflow.add_node("validate_spec", SpecValidatorNode())
    workflow.add_node("fix_spec", SpecFixerNode())
    
    # エッジの定義
    workflow.add_edge(START, "parse_query")
    workflow.add_edge("parse_query", "generate_sql")
    workflow.add_edge("generate_sql", "fetch_data")
    workflow.add_edge("fetch_data", "select_chart")
    workflow.add_edge("select_chart", "generate_spec")
    workflow.add_edge("generate_spec", "validate_spec")
    
    # 条件付きエッジ
    def should_fix(state: BIAgentState) -> str:
        if state.get('is_valid'):
            return END
        elif state.get('error') and 'retry' not in state.get('error', ''):
            return "fix_spec"
        else:
            return END
    
    workflow.add_conditional_edges(
        "validate_spec",
        should_fix,
        {
            "fix_spec": "fix_spec",
            END: END
        }
    )
    
    workflow.add_edge("fix_spec", END)
    
    # コンパイル
    return workflow.compile()


def execute_query(user_query: str, use_cache: bool = True) -> Dict[str, Any]:
    """クエリを実行して結果を返す
    
    Args:
        user_query: 実行するクエリ
        use_cache: キャッシュを使用するか
    
    Returns:
        実行結果の辞書
    """
    error_handler = get_error_handler()
    cache_manager = get_cache_manager() if use_cache else None
    
    # ログ記録
    error_handler.log_info(f"Query execution started: {user_query}")
    
    # キャッシュチェック
    if cache_manager:
        cached_result = cache_manager.get(user_query)
        if cached_result:
            error_handler.log_info(f"Cache hit for query: {user_query}")
            cached_result['from_cache'] = True
            return cached_result
    
    try:
        # グラフの構築
        app = create_graph()
        
        # 初期状態
        initial_state = {
            "user_query": user_query,
            "parsed_intent": None,
            "generated_sql": None,
            "fetched_data": None,
            "chart_type": None,
            "vega_lite_spec": None,
            "error": None,
            "is_valid": False
        }
        
        # グラフの実行
        result = app.invoke(initial_state)
        
        # 成功した場合はキャッシュに保存
        if cache_manager and not result.get('error'):
            cache_manager.set(user_query, result)
            error_handler.log_info(f"Result cached for query: {user_query}")
        
        # ログ記録
        if result.get('error'):
            error_handler.log_warning(f"Query failed: {result['error']}")
        else:
            error_handler.log_info(f"Query succeeded: {user_query}")
        
        result['from_cache'] = False
        return result
        
    except Exception as e:
        error_handler.logger.error(f"Unexpected error in execute_query: {e}", exc_info=True)
        return {
            'error': str(e),
            'is_valid': False,
            'from_cache': False
        }