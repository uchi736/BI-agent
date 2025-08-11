"""
シンプルデモスクリプト
BIエージェントの動作確認用
"""

import os
import sys
import json
from datetime import datetime

# 環境変数設定（テスト用）
if 'GOOGLE_API_KEY' not in os.environ:
    print("警告: GOOGLE_API_KEYが設定されていません")
    print("テストモードで実行します")
    os.environ['GOOGLE_API_KEY'] = 'test_key'

def demo_database_query():
    """データベースクエリのデモ"""
    print("\n=== データベースクエリデモ ===")
    try:
        import duckdb
        import pandas as pd
        
        conn = duckdb.connect('database/bi_data.db')
        
        # サンプルクエリ実行
        queries = [
            ("月次売上集計", "SELECT DATE_TRUNC('month', date) as month, SUM(amount) as total FROM sales GROUP BY month ORDER BY month LIMIT 6"),
            ("カテゴリ別売上", "SELECT category, SUM(amount) as total FROM sales GROUP BY category ORDER BY total DESC LIMIT 5"),
            ("地域別売上", "SELECT region, COUNT(*) as count, AVG(amount) as avg_amount FROM sales GROUP BY region")
        ]
        
        for title, query in queries:
            print(f"\n{title}:")
            result = conn.execute(query).fetchdf()
            print(result.to_string(index=False))
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"エラー: {e}")
        return False

def demo_visualization():
    """可視化テンプレートのデモ"""
    print("\n=== 可視化テンプレートデモ ===")
    try:
        from templates.vegalite_templates import VegaLiteTemplateManager
        
        tm = VegaLiteTemplateManager()
        
        # サンプルデータ
        sample_data = [
            {"category": "A", "value": 100},
            {"category": "B", "value": 150},
            {"category": "C", "value": 120},
            {"category": "D", "value": 180},
            {"category": "E", "value": 90}
        ]
        
        # バーチャートテンプレート取得
        template = tm.get_template('bar')
        if template:
            spec = template['spec_template'].copy()
            spec['data']['values'] = sample_data
            
            # x, y軸の設定
            spec['encoding']['x']['field'] = 'category'
            spec['encoding']['y']['field'] = 'value'
            
            print("✓ Vega-Lite仕様生成成功")
            print(f"  データポイント数: {len(sample_data)}")
            print(f"  チャートタイプ: bar")
            
            # 仕様の一部を表示
            print("\n生成された仕様（抜粋）:")
            print(json.dumps({
                'mark': spec.get('mark'),
                'encoding': {
                    'x': spec['encoding']['x'].get('field'),
                    'y': spec['encoding']['y'].get('field')
                }
            }, indent=2, ensure_ascii=False))
            
            return True
        else:
            print("✗ テンプレート取得失敗")
            return False
            
    except Exception as e:
        print(f"エラー: {e}")
        return False

def demo_workflow():
    """ワークフローのデモ（API不要）"""
    print("\n=== ワークフローデモ ===")
    try:
        from core.langgraph_nodes import BIAgentState
        
        # サンプル状態
        sample_state = BIAgentState(
            user_query="月次売上の推移を見せて",
            sql_query="SELECT DATE_TRUNC('month', date) as month, SUM(amount) as total FROM sales GROUP BY month",
            chart_type="line",
            data=[
                {"month": "2024-01", "total": 10000},
                {"month": "2024-02", "total": 12000},
                {"month": "2024-03", "total": 11000}
            ],
            is_valid=True,
            error=None
        )
        
        print("✓ ワークフロー状態作成成功")
        print(f"  クエリ: {sample_state['user_query']}")
        print(f"  チャートタイプ: {sample_state['chart_type']}")
        print(f"  データ件数: {len(sample_state['data'])}")
        print(f"  検証状態: {'OK' if sample_state['is_valid'] else 'NG'}")
        
        return True
        
    except Exception as e:
        print(f"エラー: {e}")
        return False

def main():
    """メインデモ実行"""
    print("=" * 60)
    print("BIエージェント シンプルデモ")
    print(f"実行時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = []
    
    # 各デモ実行
    results.append(("データベースクエリ", demo_database_query()))
    results.append(("可視化テンプレート", demo_visualization()))
    results.append(("ワークフロー", demo_workflow()))
    
    # 結果サマリー
    print("\n" + "=" * 60)
    print("デモ実行結果")
    print("=" * 60)
    
    for name, result in results:
        status = "✓ 成功" if result else "✗ 失敗"
        print(f"{status}: {name}")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    if passed == total:
        print(f"\n🎉 すべてのデモが成功しました！({passed}/{total})")
    else:
        print(f"\n⚠️ 一部のデモが失敗しました。({passed}/{total})")

if __name__ == "__main__":
    main()