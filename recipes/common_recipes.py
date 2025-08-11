"""
共通分析レシピ集
頻繁に使用される分析パターンの実装
"""

from typing import Dict, Any, List, Tuple
from .base_recipe import AnalysisRecipe, RecipeStep, RecipeParameter, ParameterType


class TimeSeriesRecipe(AnalysisRecipe):
    """時系列分析レシピ"""
    
    def _initialize(self):
        # パラメータ定義
        self.parameters = [
            RecipeParameter(
                name="table_name",
                type=ParameterType.STRING,
                description="分析対象テーブル",
                required=True
            ),
            RecipeParameter(
                name="date_column",
                type=ParameterType.STRING,
                description="日付カラム名",
                required=True,
                default_value="date"
            ),
            RecipeParameter(
                name="value_column",
                type=ParameterType.STRING,
                description="値カラム名",
                required=True,
                default_value="amount"
            ),
            RecipeParameter(
                name="granularity",
                type=ParameterType.STRING,
                description="時間粒度",
                required=True,
                default_value="month",
                options=["day", "week", "month", "quarter", "year"]
            ),
            RecipeParameter(
                name="aggregation",
                type=ParameterType.STRING,
                description="集計方法",
                required=True,
                default_value="sum",
                options=["sum", "avg", "count", "max", "min"]
            )
        ]
        
        # ステップ定義
        self.steps = [
            RecipeStep(
                step_id="aggregate",
                name="時系列集計",
                description="指定された粒度で時系列データを集計",
                operation="sql",
                parameters={"type": "aggregation"}
            ),
            RecipeStep(
                step_id="visualize",
                name="可視化",
                description="時系列チャートの生成",
                operation="visualization",
                parameters={"chart_type": "line"},
                dependencies=["aggregate"]
            )
        ]
        
        self.metadata = {
            "keywords": ["時系列", "推移", "トレンド", "time series"],
            "suitable_for": ["売上推移", "ユーザー数推移", "在庫推移"]
        }
    
    def generate_sql(self, params: Dict[str, Any]) -> str:
        granularity_map = {
            "day": "day",
            "week": "week",
            "month": "month",
            "quarter": "quarter",
            "year": "year"
        }
        
        granularity = granularity_map.get(params["granularity"], "month")
        
        sql = f"""
        SELECT 
            DATE_TRUNC('{granularity}', {params['date_column']}) as period,
            {params['aggregation'].upper()}({params['value_column']}) as value
        FROM {params['table_name']}
        WHERE {params['date_column']} IS NOT NULL
        GROUP BY DATE_TRUNC('{granularity}', {params['date_column']})
        ORDER BY period
        """
        return sql.strip()
    
    def suggest_visualization(self, data: Any) -> Dict[str, Any]:
        return {
            "chart_type": "line",
            "encoding": {
                "x": {"field": "period", "type": "temporal"},
                "y": {"field": "value", "type": "quantitative"}
            },
            "mark": {"type": "line", "point": True}
        }


class YoYComparisonRecipe(AnalysisRecipe):
    """前年同期比較レシピ"""
    
    def _initialize(self):
        self.parameters = [
            RecipeParameter(
                name="table_name",
                type=ParameterType.STRING,
                description="分析対象テーブル",
                required=True
            ),
            RecipeParameter(
                name="date_column",
                type=ParameterType.STRING,
                description="日付カラム名",
                required=True,
                default_value="date"
            ),
            RecipeParameter(
                name="value_column",
                type=ParameterType.STRING,
                description="値カラム名",
                required=True,
                default_value="amount"
            ),
            RecipeParameter(
                name="group_by",
                type=ParameterType.STRING,
                description="グループ化カラム",
                required=False,
                default_value=None
            )
        ]
        
        self.steps = [
            RecipeStep(
                step_id="current_year",
                name="今年のデータ取得",
                description="今年のデータを集計",
                operation="sql"
            ),
            RecipeStep(
                step_id="previous_year",
                name="前年のデータ取得",
                description="前年同期のデータを集計",
                operation="sql"
            ),
            RecipeStep(
                step_id="comparison",
                name="比較計算",
                description="YoY成長率の計算",
                operation="calculation",
                dependencies=["current_year", "previous_year"]
            ),
            RecipeStep(
                step_id="visualize",
                name="可視化",
                description="比較チャートの生成",
                operation="visualization",
                dependencies=["comparison"]
            )
        ]
        
        self.metadata = {
            "keywords": ["YoY", "前年比", "年次比較", "成長率"],
            "suitable_for": ["売上成長", "ユーザー成長", "コスト削減"]
        }
    
    def generate_sql(self, params: Dict[str, Any]) -> str:
        group_clause = f", {params['group_by']}" if params.get('group_by') else ""
        group_select = f"{params['group_by']}," if params.get('group_by') else ""
        
        sql = f"""
        WITH current_year AS (
            SELECT 
                {group_select}
                DATE_TRUNC('month', {params['date_column']}) as month,
                SUM({params['value_column']}) as current_value
            FROM {params['table_name']}
            WHERE {params['date_column']} >= DATE_TRUNC('year', CURRENT_DATE)
                AND {params['date_column']} < DATE_TRUNC('year', CURRENT_DATE) + INTERVAL '1 year'
            GROUP BY DATE_TRUNC('month', {params['date_column']}){group_clause}
        ),
        previous_year AS (
            SELECT 
                {group_select}
                DATE_TRUNC('month', {params['date_column']}) + INTERVAL '1 year' as month,
                SUM({params['value_column']}) as previous_value
            FROM {params['table_name']}
            WHERE {params['date_column']} >= DATE_TRUNC('year', CURRENT_DATE) - INTERVAL '1 year'
                AND {params['date_column']} < DATE_TRUNC('year', CURRENT_DATE)
            GROUP BY DATE_TRUNC('month', {params['date_column']}){group_clause}
        )
        SELECT 
            {group_select}
            c.month,
            c.current_value,
            p.previous_value,
            CASE 
                WHEN p.previous_value > 0 THEN 
                    ((c.current_value - p.previous_value) / p.previous_value * 100)
                ELSE NULL 
            END as yoy_growth_rate
        FROM current_year c
        LEFT JOIN previous_year p ON c.month = p.month
            {f"AND c.{params['group_by']} = p.{params['group_by']}" if params.get('group_by') else ""}
        ORDER BY c.month{group_clause}
        """
        return sql.strip()
    
    def suggest_visualization(self, data: Any) -> Dict[str, Any]:
        return {
            "chart_type": "multi_line",
            "layers": [
                {
                    "mark": "line",
                    "encoding": {
                        "x": {"field": "month", "type": "temporal"},
                        "y": {"field": "current_value", "type": "quantitative"},
                        "color": {"value": "steelblue"}
                    }
                },
                {
                    "mark": {"type": "line", "strokeDash": [5, 5]},
                    "encoding": {
                        "x": {"field": "month", "type": "temporal"},
                        "y": {"field": "previous_value", "type": "quantitative"},
                        "color": {"value": "gray"}
                    }
                }
            ]
        }


class MoMComparisonRecipe(AnalysisRecipe):
    """前月比較レシピ"""
    
    def _initialize(self):
        self.parameters = [
            RecipeParameter(
                name="table_name",
                type=ParameterType.STRING,
                description="分析対象テーブル",
                required=True
            ),
            RecipeParameter(
                name="date_column",
                type=ParameterType.STRING,
                description="日付カラム名",
                required=True,
                default_value="date"
            ),
            RecipeParameter(
                name="value_column",
                type=ParameterType.STRING,
                description="値カラム名",
                required=True,
                default_value="amount"
            )
        ]
        
        self.metadata = {
            "keywords": ["MoM", "前月比", "月次比較"],
            "suitable_for": ["月次成長", "短期トレンド"]
        }
    
    def generate_sql(self, params: Dict[str, Any]) -> str:
        sql = f"""
        WITH monthly_data AS (
            SELECT 
                DATE_TRUNC('month', {params['date_column']}) as month,
                SUM({params['value_column']}) as value
            FROM {params['table_name']}
            WHERE {params['date_column']} IS NOT NULL
            GROUP BY DATE_TRUNC('month', {params['date_column']})
        )
        SELECT 
            month,
            value,
            LAG(value) OVER (ORDER BY month) as previous_month_value,
            CASE 
                WHEN LAG(value) OVER (ORDER BY month) > 0 THEN
                    ((value - LAG(value) OVER (ORDER BY month)) / LAG(value) OVER (ORDER BY month) * 100)
                ELSE NULL
            END as mom_growth_rate
        FROM monthly_data
        ORDER BY month
        """
        return sql.strip()
    
    def suggest_visualization(self, data: Any) -> Dict[str, Any]:
        return {
            "chart_type": "combo",
            "layers": [
                {
                    "mark": "bar",
                    "encoding": {
                        "x": {"field": "month", "type": "temporal"},
                        "y": {"field": "value", "type": "quantitative"}
                    }
                },
                {
                    "mark": {"type": "line", "color": "red"},
                    "encoding": {
                        "x": {"field": "month", "type": "temporal"},
                        "y": {"field": "mom_growth_rate", "type": "quantitative"}
                    }
                }
            ]
        }


class TopKAnalysisRecipe(AnalysisRecipe):
    """トップK分析レシピ"""
    
    def _initialize(self):
        self.parameters = [
            RecipeParameter(
                name="table_name",
                type=ParameterType.STRING,
                description="分析対象テーブル",
                required=True
            ),
            RecipeParameter(
                name="category_column",
                type=ParameterType.STRING,
                description="カテゴリカラム名",
                required=True
            ),
            RecipeParameter(
                name="value_column",
                type=ParameterType.STRING,
                description="値カラム名",
                required=True,
                default_value="amount"
            ),
            RecipeParameter(
                name="k",
                type=ParameterType.NUMBER,
                description="上位K件",
                required=True,
                default_value=10
            ),
            RecipeParameter(
                name="order",
                type=ParameterType.STRING,
                description="順序",
                required=True,
                default_value="desc",
                options=["asc", "desc"]
            )
        ]
        
        self.metadata = {
            "keywords": ["ランキング", "トップ", "上位", "下位"],
            "suitable_for": ["売上ランキング", "人気商品", "コスト要因"]
        }
    
    def generate_sql(self, params: Dict[str, Any]) -> str:
        order = "DESC" if params["order"] == "desc" else "ASC"
        
        sql = f"""
        SELECT 
            {params['category_column']} as category,
            SUM({params['value_column']}) as total_value,
            COUNT(*) as count,
            AVG({params['value_column']}) as avg_value
        FROM {params['table_name']}
        WHERE {params['category_column']} IS NOT NULL
        GROUP BY {params['category_column']}
        ORDER BY total_value {order}
        LIMIT {params['k']}
        """
        return sql.strip()
    
    def suggest_visualization(self, data: Any) -> Dict[str, Any]:
        return {
            "chart_type": "horizontal_bar",
            "encoding": {
                "y": {"field": "category", "type": "nominal", "sort": "-x"},
                "x": {"field": "total_value", "type": "quantitative"}
            },
            "mark": "bar"
        }


class DistributionAnalysisRecipe(AnalysisRecipe):
    """分布分析レシピ"""
    
    def _initialize(self):
        self.parameters = [
            RecipeParameter(
                name="table_name",
                type=ParameterType.STRING,
                description="分析対象テーブル",
                required=True
            ),
            RecipeParameter(
                name="value_column",
                type=ParameterType.STRING,
                description="分析対象カラム",
                required=True
            ),
            RecipeParameter(
                name="bins",
                type=ParameterType.NUMBER,
                description="ビン数",
                required=True,
                default_value=20
            )
        ]
        
        self.metadata = {
            "keywords": ["分布", "ヒストグラム", "頻度"],
            "suitable_for": ["価格分布", "年齢分布", "スコア分布"]
        }
    
    def generate_sql(self, params: Dict[str, Any]) -> str:
        sql = f"""
        WITH stats AS (
            SELECT 
                MIN({params['value_column']}) as min_val,
                MAX({params['value_column']}) as max_val
            FROM {params['table_name']}
            WHERE {params['value_column']} IS NOT NULL
        ),
        bins AS (
            SELECT 
                generate_series(0, {params['bins']-1}) as bin_num,
                min_val + (max_val - min_val) * generate_series(0, {params['bins']-1}) / {params['bins']} as bin_start,
                min_val + (max_val - min_val) * (generate_series(0, {params['bins']-1}) + 1) / {params['bins']} as bin_end
            FROM stats
        )
        SELECT 
            b.bin_num,
            b.bin_start,
            b.bin_end,
            COUNT(t.{params['value_column']}) as frequency
        FROM bins b
        LEFT JOIN {params['table_name']} t
            ON t.{params['value_column']} >= b.bin_start 
            AND t.{params['value_column']} < b.bin_end
        GROUP BY b.bin_num, b.bin_start, b.bin_end
        ORDER BY b.bin_num
        """
        return sql.strip()
    
    def suggest_visualization(self, data: Any) -> Dict[str, Any]:
        return {
            "chart_type": "histogram",
            "mark": "bar",
            "encoding": {
                "x": {"field": "bin_start", "type": "quantitative", "bin": True},
                "y": {"field": "frequency", "type": "quantitative"}
            }
        }


class CorrelationAnalysisRecipe(AnalysisRecipe):
    """相関分析レシピ"""
    
    def _initialize(self):
        self.parameters = [
            RecipeParameter(
                name="table_name",
                type=ParameterType.STRING,
                description="分析対象テーブル",
                required=True
            ),
            RecipeParameter(
                name="column1",
                type=ParameterType.STRING,
                description="カラム1",
                required=True
            ),
            RecipeParameter(
                name="column2",
                type=ParameterType.STRING,
                description="カラム2",
                required=True
            )
        ]
        
        self.metadata = {
            "keywords": ["相関", "関係性", "散布図"],
            "suitable_for": ["価格と売上", "広告費と成果", "気温と需要"]
        }
    
    def generate_sql(self, params: Dict[str, Any]) -> str:
        sql = f"""
        SELECT 
            {params['column1']},
            {params['column2']},
            CORR({params['column1']}, {params['column2']}) OVER () as correlation
        FROM {params['table_name']}
        WHERE {params['column1']} IS NOT NULL 
            AND {params['column2']} IS NOT NULL
        """
        return sql.strip()
    
    def suggest_visualization(self, data: Any) -> Dict[str, Any]:
        return {
            "chart_type": "scatter",
            "mark": {"type": "point", "opacity": 0.5},
            "encoding": {
                "x": {"field": "column1", "type": "quantitative"},
                "y": {"field": "column2", "type": "quantitative"}
            }
        }


# レジストリへの登録
def register_common_recipes():
    """共通レシピをレジストリに登録"""
    from .base_recipe import recipe_registry
    
    recipes = [
        TimeSeriesRecipe("時系列分析", "時系列データの推移を分析"),
        YoYComparisonRecipe("前年同期比較", "前年同期との比較分析"),
        MoMComparisonRecipe("前月比較", "前月との比較分析"),
        TopKAnalysisRecipe("トップK分析", "上位/下位K件の分析"),
        DistributionAnalysisRecipe("分布分析", "データの分布を分析"),
        CorrelationAnalysisRecipe("相関分析", "2変数間の相関を分析")
    ]
    
    for recipe in recipes:
        recipe_registry.register(recipe)


# モジュール読み込み時に自動登録
register_common_recipes()