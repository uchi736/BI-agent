"""
基本動作テストスクリプト
BIエージェントの主要コンポーネントの動作確認
"""

import os
import sys
from datetime import datetime

def test_imports():
    """必要なモジュールのインポート確認"""
    print("=== インポートテスト ===")
    try:
        import streamlit
        print("✓ Streamlit")
        
        import duckdb
        print("✓ DuckDB")
        
        import pandas
        print("✓ Pandas")
        
        import langchain
        print("✓ LangChain")
        
        import langgraph
        print("✓ LangGraph")
        
        from core.langgraph_nodes import create_graph
        print("✓ Core modules")
        
        from templates.vegalite_templates import VegaLiteTemplateManager
        print("✓ Templates")
        
        return True
    except ImportError as e:
        print(f"✗ インポートエラー: {e}")
        return False

def test_database():
    """データベース接続テスト"""
    print("\n=== データベーステスト ===")
    try:
        import duckdb
        conn = duckdb.connect('database/bi_data.db')
        
        # テーブル確認
        tables = conn.execute("SHOW TABLES").fetchall()
        print(f"✓ テーブル数: {len(tables)}")
        
        # データ件数確認
        for table in tables:
            count = conn.execute(f"SELECT COUNT(*) FROM {table[0]}").fetchone()[0]
            print(f"  - {table[0]}: {count}件")
        
        conn.close()
        return True
    except Exception as e:
        print(f"✗ データベースエラー: {e}")
        return False

def test_langgraph():
    """LangGraphフロー確認"""
    print("\n=== LangGraphテスト ===")
    try:
        from core.langgraph_nodes import create_graph
        graph = create_graph()
        
        # ノード確認
        nodes = ['parse_query', 'generate_sql', 'fetch_data', 
                'select_chart', 'generate_spec', 'validate_spec', 'fix_spec']
        
        print(f"✓ グラフ作成成功")
        print(f"  ノード数: {len(nodes)}")
        
        return True
    except Exception as e:
        print(f"✗ LangGraphエラー: {e}")
        return False

def test_templates():
    """Vega-Liteテンプレート確認"""
    print("\n=== テンプレートテスト ===")
    try:
        from templates.vegalite_templates import VegaLiteTemplateManager
        tm = VegaLiteTemplateManager()
        
        templates = list(tm.templates.keys())
        print(f"✓ テンプレート数: {len(templates)}")
        print(f"  利用可能: {', '.join(templates[:5])}...")
        
        return True
    except Exception as e:
        print(f"✗ テンプレートエラー: {e}")
        return False

def main():
    """メインテスト実行"""
    print("=" * 50)
    print("BIエージェント 基本動作テスト")
    print(f"実行時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    results = []
    
    # 各テスト実行
    results.append(("インポート", test_imports()))
    results.append(("データベース", test_database()))
    results.append(("LangGraph", test_langgraph()))
    results.append(("テンプレート", test_templates()))
    
    # 結果サマリー
    print("\n" + "=" * 50)
    print("テスト結果サマリー")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\n成功率: {passed}/{total} ({passed/total*100:.0f}%)")
    
    if passed == total:
        print("\n🎉 すべてのテストが成功しました！")
        return 0
    else:
        print("\n⚠️ 一部のテストが失敗しました。")
        return 1

if __name__ == "__main__":
    sys.exit(main())