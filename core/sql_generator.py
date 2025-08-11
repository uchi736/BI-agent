"""
高精度SQL生成モジュール
Few-shot学習とルールベースの組み合わせで確実なSQL生成を実現
"""

import os
import re
from typing import Dict, Any, List, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

load_dotenv()


class AdvancedSQLGenerator:
    """高精度SQL生成器"""
    
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.0  # 確定的な出力のため0に
        )
        
        # テーブルスキーマ定義（完全な定義）
        self.schemas = {
            'sales': {
                'columns': ['date', 'amount', 'category', 'region', 'product_name', 'quantity'],
                'types': {
                    'date': 'DATE',
                    'amount': 'DECIMAL',
                    'category': 'VARCHAR',
                    'region': 'VARCHAR',
                    'product_name': 'VARCHAR',
                    'quantity': 'INTEGER'
                }
            },
            'customers': {
                'columns': ['id', 'age', 'gender', 'segment', 'registration_date', 'prefecture'],
                'types': {
                    'id': 'INTEGER',
                    'age': 'INTEGER',
                    'gender': 'VARCHAR',
                    'segment': 'VARCHAR',
                    'registration_date': 'DATE',
                    'prefecture': 'VARCHAR'
                }
            },
            'surveys': {
                'columns': ['id', 'respondent_id', 'survey_date', 'satisfaction', 'nps_score', 'category', 'comment'],
                'types': {
                    'id': 'INTEGER',
                    'respondent_id': 'INTEGER',
                    'survey_date': 'DATE',
                    'satisfaction': 'INTEGER',
                    'nps_score': 'INTEGER',
                    'category': 'VARCHAR',
                    'comment': 'TEXT'
                }
            }
        }
        
        # 日本語→英語カラムマッピング
        self.column_mapping = {
            'カテゴリ': 'category',
            'カテゴリー': 'category',
            '分類': 'category',
            '地域': 'region',
            'エリア': 'region',
            '日付': 'date',
            '日時': 'date',
            '金額': 'amount',
            '売上': 'amount',
            '売上金額': 'amount',
            '数量': 'quantity',
            '個数': 'quantity',
            '商品名': 'product_name',
            '商品': 'product_name',
            '製品': 'product_name',
            '年齢': 'age',
            '性別': 'gender',
            'セグメント': 'segment',
            '満足度': 'satisfaction',
            '顧客': 'customers',
            'アンケート': 'surveys',
            '売上データ': 'sales'
        }
        
        # クエリパターン定義
        self.query_patterns = self._define_query_patterns()
    
    def _define_query_patterns(self) -> List[Dict[str, Any]]:
        """クエリパターンの定義"""
        return [
            # 時系列パターン
            {
                'pattern': r'月次|月ごと|月別|毎月',
                'sql_template': """
                SELECT DATE_TRUNC('month', {date_field}) as month,
                       {aggregation}
                FROM {table}
                {where_clause}
                GROUP BY month
                ORDER BY month
                """,
                'defaults': {
                    'date_field': 'date',
                    'aggregation': 'SUM(amount) as total_amount',
                    'table': 'sales',
                    'where_clause': ''
                }
            },
            {
                'pattern': r'週次|週ごと|週別|毎週',
                'sql_template': """
                SELECT DATE_TRUNC('week', {date_field}) as week,
                       {aggregation}
                FROM {table}
                {where_clause}
                GROUP BY week
                ORDER BY week
                """,
                'defaults': {
                    'date_field': 'date',
                    'aggregation': 'SUM(amount) as total_amount',
                    'table': 'sales',
                    'where_clause': ''
                }
            },
            {
                'pattern': r'年次|年ごと|年別|毎年',
                'sql_template': """
                SELECT DATE_TRUNC('year', {date_field}) as year,
                       {aggregation}
                FROM {table}
                {where_clause}
                GROUP BY year
                ORDER BY year
                """,
                'defaults': {
                    'date_field': 'date',
                    'aggregation': 'SUM(amount) as total_amount',
                    'table': 'sales',
                    'where_clause': ''
                }
            },
            
            # カテゴリ分析パターン
            {
                'pattern': r'カテゴリ|分類|種類',
                'sql_template': """
                SELECT category,
                       {aggregation}
                FROM {table}
                {where_clause}
                GROUP BY category
                ORDER BY {order_field} DESC
                """,
                'defaults': {
                    'aggregation': 'SUM(amount) as total_amount',
                    'table': 'sales',
                    'where_clause': '',
                    'order_field': 'total_amount'
                }
            },
            
            # 地域分析パターン
            {
                'pattern': r'地域|エリア|region',
                'sql_template': """
                SELECT region,
                       {aggregation}
                FROM {table}
                {where_clause}
                GROUP BY region
                ORDER BY {order_field} DESC
                """,
                'defaults': {
                    'aggregation': 'SUM(amount) as total_amount',
                    'table': 'sales',
                    'where_clause': '',
                    'order_field': 'total_amount'
                }
            },
            
            # ランキングパターン
            {
                'pattern': r'トップ|ランキング|上位|TOP',
                'sql_template': """
                SELECT {dimension},
                       {aggregation}
                FROM {table}
                {where_clause}
                GROUP BY {dimension}
                ORDER BY {order_field} DESC
                LIMIT {limit}
                """,
                'defaults': {
                    'dimension': 'product_name',
                    'aggregation': 'SUM(amount) as total_amount',
                    'table': 'sales',
                    'where_clause': '',
                    'order_field': 'total_amount',
                    'limit': '10'
                }
            },
            
            # 分布パターン
            {
                'pattern': r'分布|分散|ヒストグラム',
                'sql_template': """
                SELECT {bucket_field},
                       COUNT(*) as count
                FROM {table}
                {where_clause}
                GROUP BY {bucket_field}
                ORDER BY {bucket_field}
                """,
                'defaults': {
                    'bucket_field': 'satisfaction',
                    'table': 'surveys',
                    'where_clause': ''
                }
            }
        ]
    
    def generate_sql(self, query: str) -> str:
        """SQLを生成"""
        # Step 1: パターンマッチングで生成を試みる
        sql = self._pattern_based_generation(query)
        if sql:
            return self._finalize_sql(sql)
        
        # Step 2: LLMベースの生成（改良版）
        sql = self._llm_based_generation(query)
        
        # Step 3: 後処理と検証
        sql = self._post_process_sql(sql)
        
        return self._finalize_sql(sql)
    
    def _pattern_based_generation(self, query: str) -> Optional[str]:
        """パターンベースのSQL生成"""
        query_lower = query.lower()
        
        for pattern_def in self.query_patterns:
            if re.search(pattern_def['pattern'], query, re.IGNORECASE):
                # テンプレートに値を埋め込む
                sql = pattern_def['sql_template']
                for key, value in pattern_def['defaults'].items():
                    sql = sql.replace(f'{{{key}}}', value)
                
                # 不要な空白行を削除
                sql = '\n'.join(line for line in sql.split('\n') if line.strip())
                return sql.strip()
        
        return None
    
    def _llm_based_generation(self, query: str) -> str:
        """LLMベースのSQL生成（改良版）"""
        # スキーマ情報を詳細に提供
        schema_text = self._format_schema_for_prompt()
        
        # Few-shot例を構築
        few_shot_examples = self._get_few_shot_examples()
        
        system_prompt = f"""
You are a DuckDB SQL expert. Generate SQL queries based on natural language input.

CRITICAL RULES:
1. ALWAYS use English column names from the schema below
2. NEVER use Japanese column names
3. ALWAYS use DATE_TRUNC for time series aggregation
4. ALWAYS add LIMIT 5000 to prevent large results

DATABASE SCHEMA:
{schema_text}

COLUMN NAME REFERENCE (Japanese to English):
- カテゴリ/カテゴリー → category
- 地域/エリア → region
- 日付/日時 → date
- 金額/売上 → amount
- 数量 → quantity
- 商品/商品名 → product_name

EXAMPLES:
{few_shot_examples}

Return ONLY the SQL query without any explanation.
"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Generate SQL for: {query}")
        ]
        
        response = self.llm.invoke(messages)
        sql = response.content.strip()
        
        # コードブロックを除去
        if "```sql" in sql:
            sql = sql.split("```sql")[1].split("```")[0]
        elif "```" in sql:
            sql = sql.split("```")[1].split("```")[0]
        
        return sql.strip()
    
    def _format_schema_for_prompt(self) -> str:
        """スキーマ情報をプロンプト用にフォーマット"""
        lines = []
        for table_name, schema in self.schemas.items():
            columns_with_types = []
            for col in schema['columns']:
                col_type = schema['types'].get(col, 'VARCHAR')
                columns_with_types.append(f"{col} ({col_type})")
            
            lines.append(f"Table: {table_name}")
            lines.append(f"  Columns: {', '.join(columns_with_types)}")
            lines.append("")
        
        return '\n'.join(lines)
    
    def _get_few_shot_examples(self) -> str:
        """Few-shot例を取得"""
        examples = [
            ("月次売上の推移", "SELECT DATE_TRUNC('month', date) as month, SUM(amount) as total_amount FROM sales GROUP BY month ORDER BY month"),
            ("カテゴリ別の売上", "SELECT category, SUM(amount) as total_amount FROM sales GROUP BY category ORDER BY total_amount DESC"),
            ("地域別売上ランキング", "SELECT region, SUM(amount) as total_amount FROM sales GROUP BY region ORDER BY total_amount DESC LIMIT 10"),
            ("満足度の分布", "SELECT satisfaction, COUNT(*) as count FROM surveys GROUP BY satisfaction ORDER BY satisfaction"),
            ("顧客の年齢層分布", "SELECT age/10*10 as age_group, COUNT(*) as count FROM customers GROUP BY age_group ORDER BY age_group"),
        ]
        
        formatted = []
        for jp_query, sql in examples:
            formatted.append(f"Input: {jp_query}\nSQL: {sql}")
        
        return '\n\n'.join(formatted)
    
    def _post_process_sql(self, sql: str) -> str:
        """SQLの後処理"""
        # 日本語カラム名を英語に置換
        for jp_name, en_name in self.column_mapping.items():
            # カラム名として使われている可能性のあるパターンを置換
            sql = re.sub(f'\\b{jp_name}\\b', en_name, sql, flags=re.IGNORECASE)
            sql = sql.replace(f'"{jp_name}"', f'"{en_name}"')
            sql = sql.replace(f"'{jp_name}'", f"'{en_name}'")
            sql = sql.replace(f"`{jp_name}`", f"`{en_name}`")
        
        # strftimeをDATE_TRUNCに置換
        if "strftime" in sql:
            sql = re.sub(
                r"strftime\s*\(\s*'%Y-%m'\s*,\s*(\w+)\s*\)",
                r"DATE_TRUNC('month', \1)",
                sql
            )
            sql = re.sub(
                r"strftime\s*\(\s*'%Y-%W'\s*,\s*(\w+)\s*\)",
                r"DATE_TRUNC('week', \1)",
                sql
            )
        
        return sql
    
    def _finalize_sql(self, sql: str) -> str:
        """SQLの最終処理"""
        # セミコロンを削除
        sql = sql.rstrip().rstrip(';').rstrip()
        
        # LIMIT句の追加（まだない場合）
        if "LIMIT" not in sql.upper():
            sql = f"{sql} LIMIT 5000"
        
        # 余分な空白を正規化
        sql = re.sub(r'\s+', ' ', sql)
        sql = re.sub(r'\s*,\s*', ', ', sql)
        
        return sql.strip()
    
    def validate_sql(self, sql: str) -> bool:
        """SQLの妥当性を検証"""
        # 基本的な検証
        if not sql:
            return False
        
        # 禁止されたステートメントのチェック
        forbidden = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'CREATE', 'ALTER', 'TRUNCATE']
        sql_upper = sql.upper()
        for word in forbidden:
            if word in sql_upper:
                return False
        
        # SELECTで始まることを確認
        if not sql_upper.strip().startswith('SELECT'):
            return False
        
        # 日本語カラム名が残っていないか確認
        for jp_name in self.column_mapping.keys():
            if jp_name in sql:
                return False
        
        return True