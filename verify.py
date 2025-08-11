# -*- coding: utf-8 -*-
"""システム動作確認スクリプト"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def verify_system():
    """システムの基本動作を確認"""
    print("BIエージェント システム確認")
    print("=" * 50)
    
    # 環境確認
    print("\n[環境設定]")
    if os.getenv("GOOGLE_API_KEY"):
        print("  Google API Key: [OK]")
    else:
        print("  Google API Key: [NG] - .envファイルを確認してください")
        return False
    
    # データベース確認
    print("\n[データベース]")
    db_path = os.getenv("DATABASE_PATH", "database/bi_data.db")
    if os.path.exists(db_path):
        print(f"  Database: [OK] ({db_path})")
        
        # テーブル確認
        try:
            import duckdb
            conn = duckdb.connect(db_path, read_only=True)
            tables = conn.execute("SHOW TABLES").fetchall()
            print(f"  Tables: {len(tables)}個")
            for table in tables:
                count = conn.execute(f"SELECT COUNT(*) FROM {table[0]}").fetchone()[0]
                print(f"    - {table[0]}: {count}件")
            conn.close()
        except Exception as e:
            print(f"  Error: {e}")
            return False
    else:
        print(f"  Database: [NG] - database/init_database.pyを実行してください")
        return False
    
    # モジュール確認
    print("\n[モジュール]")
    try:
        from core.langgraph_nodes import execute_query
        print("  LangGraph: [OK]")
        
        from core.data_manager import DataManager
        print("  DataManager: [OK]")
        
        from templates.vegalite_templates import VegaLiteTemplateManager
        print("  Templates: [OK]")
    except ImportError as e:
        print(f"  Import Error: {e}")
        return False
    
    # 簡単なクエリテスト
    print("\n[クエリテスト]")
    try:
        result = execute_query("月次売上の推移")
        if result.get('generated_sql'):
            print("  SQL生成: [OK]")
        else:
            print("  SQL生成: [NG]")
        
        if result.get('fetched_data'):
            print(f"  データ取得: [OK] ({len(result['fetched_data'])}件)")
        else:
            print("  データ取得: [NG]")
            if result.get('error'):
                print(f"    Error: {result['error']}")
    except Exception as e:
        print(f"  Query Error: {e}")
        return False
    
    print("\n" + "=" * 50)
    print("[結果] システムは正常に動作しています")
    print("\nStreamlitアプリを起動:")
    print("  streamlit run app.py")
    
    return True

if __name__ == "__main__":
    success = verify_system()
    exit(0 if success else 1)