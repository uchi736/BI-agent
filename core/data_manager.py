# -*- coding: utf-8 -*-
"""データベース管理モジュール - CSV/Excelインポート機能"""

import os
import duckdb
import pandas as pd
import streamlit as st
from typing import Optional, Dict, Any, List
from pathlib import Path
import tempfile
from decimal import Decimal

class DataManager:
    """データベース管理クラス"""
    
    def __init__(self, db_path: str = "database/bi_data.db"):
        self.db_path = db_path
        self.conn = None
        
    def connect(self):
        """データベース接続"""
        if not self.conn:
            self.conn = duckdb.connect(self.db_path)
        return self.conn
    
    def close(self):
        """データベース切断"""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def get_tables(self) -> List[str]:
        """テーブル一覧を取得"""
        conn = self.connect()
        tables = conn.execute("SHOW TABLES").fetchall()
        return [table[0] for table in tables]
    
    def get_sample_data(self, table_name: str, limit: int = 10) -> Optional[List[Dict[str, Any]]]:
        """テーブルのサンプルデータを取得"""
        try:
            conn = self.connect()
            result = conn.execute(f"SELECT * FROM {table_name} LIMIT {limit}")
            columns = [desc[0] for desc in result.description]
            rows = result.fetchall()
            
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
            
            return data
        except Exception as e:
            print(f"サンプルデータ取得エラー: {e}")
            return None
    
    def get_table_info(self, table_name: str) -> pd.DataFrame:
        """テーブル情報を取得"""
        conn = self.connect()
        try:
            # テーブルのスキーマ情報
            schema = conn.execute(f"DESCRIBE {table_name}").fetchdf()
            
            # レコード数
            count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            
            # サンプルデータ
            sample = conn.execute(f"SELECT * FROM {table_name} LIMIT 5").fetchdf()
            
            return {
                'schema': schema,
                'record_count': count,
                'sample_data': sample
            }
        except Exception as e:
            return {'error': str(e)}
    
    def import_csv(self, file, table_name: str, overwrite: bool = False) -> Dict[str, Any]:
        """CSVファイルをインポート"""
        try:
            # pandasでCSVを読み込み
            df = pd.read_csv(file)
            
            # データ型を推測して調整
            df = self._optimize_dtypes(df)
            
            conn = self.connect()
            
            # テーブルが存在する場合の処理
            if table_name in self.get_tables():
                if overwrite:
                    conn.execute(f"DROP TABLE IF EXISTS {table_name}")
                else:
                    return {
                        'success': False,
                        'error': f"Table '{table_name}' already exists. Set overwrite=True to replace."
                    }
            
            # DuckDBにデータを登録
            conn.register('temp_df', df)
            conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM temp_df")
            conn.unregister('temp_df')
            
            # インポート結果
            row_count = len(df)
            col_count = len(df.columns)
            columns = list(df.columns)
            
            return {
                'success': True,
                'table_name': table_name,
                'rows_imported': row_count,
                'columns': columns,
                'column_count': col_count,
                'sample_data': df.head().to_dict('records')
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def import_excel(self, file, sheet_name: Optional[str] = None, 
                     table_name: str = None, overwrite: bool = False) -> Dict[str, Any]:
        """Excelファイルをインポート"""
        try:
            # Excelファイルを読み込み
            if sheet_name:
                df = pd.read_excel(file, sheet_name=sheet_name)
            else:
                df = pd.read_excel(file)
            
            # データ型を最適化
            df = self._optimize_dtypes(df)
            
            # テーブル名が指定されていない場合はシート名を使用
            if not table_name:
                if sheet_name:
                    table_name = self._sanitize_table_name(sheet_name)
                else:
                    table_name = "imported_data"
            
            conn = self.connect()
            
            # テーブルが存在する場合の処理
            if table_name in self.get_tables():
                if overwrite:
                    conn.execute(f"DROP TABLE IF EXISTS {table_name}")
                else:
                    return {
                        'success': False,
                        'error': f"Table '{table_name}' already exists. Set overwrite=True to replace."
                    }
            
            # DuckDBにデータを登録
            conn.register('temp_df', df)
            conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM temp_df")
            conn.unregister('temp_df')
            
            # インポート結果
            row_count = len(df)
            col_count = len(df.columns)
            columns = list(df.columns)
            
            return {
                'success': True,
                'table_name': table_name,
                'rows_imported': row_count,
                'columns': columns,
                'column_count': col_count,
                'sample_data': df.head().to_dict('records')
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def export_table_to_csv(self, table_name: str) -> bytes:
        """テーブルをCSVとしてエクスポート"""
        conn = self.connect()
        df = conn.execute(f"SELECT * FROM {table_name}").fetchdf()
        return df.to_csv(index=False, encoding='utf-8-sig').encode('utf-8-sig')
    
    def delete_table(self, table_name: str) -> bool:
        """テーブルを削除"""
        try:
            conn = self.connect()
            conn.execute(f"DROP TABLE IF EXISTS {table_name}")
            return True
        except Exception as e:
            st.error(f"テーブル削除エラー: {e}")
            return False
    
    def execute_sql(self, sql: str) -> Dict[str, Any]:
        """任意のSQLを実行"""
        try:
            conn = self.connect()
            
            # SELECTクエリかどうか判定
            if sql.strip().upper().startswith('SELECT'):
                result = conn.execute(sql).fetchdf()
                return {
                    'success': True,
                    'data': result,
                    'row_count': len(result),
                    'column_count': len(result.columns)
                }
            else:
                # その他のクエリ（INSERT, UPDATE, DELETE等）
                conn.execute(sql)
                return {
                    'success': True,
                    'message': 'Query executed successfully'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _optimize_dtypes(self, df: pd.DataFrame) -> pd.DataFrame:
        """データ型を最適化"""
        for col in df.columns:
            col_type = df[col].dtype
            
            # 文字列型の処理
            if col_type == 'object':
                # 日付型への変換を試みる
                try:
                    df[col] = pd.to_datetime(df[col])
                except:
                    pass
            
            # 数値型の最適化
            elif col_type in ['int64', 'float64']:
                # NaNがある場合はfloat、ない場合はintに
                if df[col].isna().any():
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                else:
                    try:
                        df[col] = df[col].astype('int64')
                    except:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
        
        return df
    
    def _sanitize_table_name(self, name: str) -> str:
        """テーブル名をサニタイズ"""
        import re
        # 英数字とアンダースコアのみを許可
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', name)
        # 数字で始まる場合は接頭辞を付ける
        if sanitized[0].isdigit():
            sanitized = f"table_{sanitized}"
        return sanitized.lower()


# Streamlit UI用のヘルパー関数
def render_data_upload_ui():
    """データアップロードUIをレンダリング"""
    st.sidebar.header("📁 データ管理")
    
    dm = DataManager()
    
    # ファイルアップロード
    st.sidebar.subheader("データインポート")
    
    uploaded_file = st.sidebar.file_uploader(
        "ファイルを選択",
        type=['csv', 'xlsx', 'xls'],
        help="CSV または Excel ファイルをアップロード"
    )
    
    if uploaded_file:
        # ファイルタイプの判定
        file_extension = uploaded_file.name.split('.')[-1].lower()
        
        # テーブル名の入力
        default_table_name = uploaded_file.name.rsplit('.', 1)[0]
        default_table_name = DataManager()._sanitize_table_name(default_table_name)
        
        table_name = st.sidebar.text_input(
            "テーブル名",
            value=default_table_name,
            help="DuckDBに作成するテーブル名"
        )
        
        # 上書きオプション
        overwrite = st.sidebar.checkbox(
            "既存テーブルを上書き",
            value=False,
            help="同名のテーブルが存在する場合に上書きします"
        )
        
        # インポート実行ボタン
        if st.sidebar.button("📥 インポート実行", type="primary"):
            with st.spinner("データをインポート中..."):
                if file_extension == 'csv':
                    result = dm.import_csv(uploaded_file, table_name, overwrite)
                else:
                    result = dm.import_excel(uploaded_file, table_name=table_name, overwrite=overwrite)
                
                if result['success']:
                    st.success(f"✅ インポート成功: {result['rows_imported']}行をテーブル '{result['table_name']}' に追加")
                    st.info(f"カラム: {', '.join(result['columns'][:5])}{'...' if len(result['columns']) > 5 else ''}")
                else:
                    st.error(f"❌ インポート失敗: {result['error']}")
    
    # 既存テーブルの管理
    st.sidebar.subheader("テーブル管理")
    
    tables = dm.get_tables()
    if tables:
        selected_table = st.sidebar.selectbox(
            "テーブル選択",
            tables,
            help="既存のテーブルを選択"
        )
        
        col1, col2 = st.sidebar.columns(2)
        
        if col1.button("📊 詳細"):
            info = dm.get_table_info(selected_table)
            if 'error' not in info:
                st.write(f"### テーブル: {selected_table}")
                st.write(f"レコード数: {info['record_count']:,}")
                st.write("#### スキーマ")
                st.dataframe(info['schema'])
                st.write("#### サンプルデータ")
                st.dataframe(info['sample_data'])
            else:
                st.error(info['error'])
        
        if col2.button("🗑️ 削除"):
            if dm.delete_table(selected_table):
                st.success(f"テーブル '{selected_table}' を削除しました")
                st.rerun()
    else:
        st.sidebar.info("テーブルがありません")
    
    dm.close()


if __name__ == "__main__":
    # テスト
    dm = DataManager()
    print("Tables:", dm.get_tables())
    dm.close()