"""
BIエージェント Streamlitアプリケーション
自然言語クエリによるデータ分析・可視化システム
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional
import traceback
import time
import json
from decimal import Decimal

# ページ設定
st.set_page_config(
    page_title="BIエージェント",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# モジュールのインポート
try:
    from core.langgraph_nodes import execute_query
    from core.data_manager import render_data_upload_ui, DataManager
    from core.cache_manager import get_cache_manager
    from core.error_handler import get_error_handler
except ImportError as e:
    st.error(f"モジュールのインポートエラー: {e}")
    st.stop()


def init_session_state():
    """セッション状態の初期化"""
    if 'query_history' not in st.session_state:
        st.session_state.query_history = []
    if 'current_result' not in st.session_state:
        st.session_state.current_result = None
    if 'favorites' not in st.session_state:
        st.session_state.favorites = []
    if 'auto_refresh' not in st.session_state:
        st.session_state.auto_refresh = False
    if 'use_cache' not in st.session_state:
        st.session_state.use_cache = True


def render_sidebar():
    """サイドバーのレンダリング"""
    with st.sidebar:
        st.title("⚙️ 設定")
        
        # パフォーマンス設定
        with st.expander("🚀 パフォーマンス設定", expanded=False):
            st.session_state.use_cache = st.checkbox(
                "キャッシュを使用",
                value=st.session_state.use_cache,
                help="同じクエリの結果をキャッシュして高速化"
            )
            
            if st.button("キャッシュをクリア", type="secondary"):
                cache_manager = get_cache_manager()
                cache_manager.clear()
                st.success("キャッシュをクリアしました")
            
            # キャッシュ統計
            cache_manager = get_cache_manager()
            stats = cache_manager.get_stats()
            st.caption(f"メモリ: {stats['memory_entries']}件 | ディスク: {stats['disk_entries']}件")
        
        # データ管理UI
        render_data_upload_ui()
        
        # サンプルクエリ
        st.divider()
        st.markdown("### 📝 サンプルクエリ")
        
        # カテゴリ別サンプル
        query_categories = {
            "時系列分析": [
                "月次売上の推移",
                "週次売上の推移",
                "年次売上の推移"
            ],
            "カテゴリ分析": [
                "カテゴリ別の売上",
                "地域別の売上ランキング",
                "売上トップ5の商品"
            ],
            "顧客分析": [
                "顧客の年齢層分布",
                "セグメント別顧客数",
                "性別による分布"
            ],
            "満足度分析": [
                "満足度の分布",
                "NPSスコアの分布",
                "カテゴリ別満足度"
            ]
        }
        
        selected_category = st.selectbox(
            "クエリカテゴリ",
            options=list(query_categories.keys())
        )
        
        for query in query_categories[selected_category]:
            col1, col2 = st.columns([4, 1])
            with col1:
                if st.button(query, key=f"sample_{query}", use_container_width=True):
                    st.session_state.input_query = query
            with col2:
                if st.button("★", key=f"fav_{query}", help="お気に入りに追加"):
                    if query not in st.session_state.favorites:
                        st.session_state.favorites.append(query)
                        st.success("追加")
        
        # お気に入り表示
        if st.session_state.favorites:
            st.divider()
            st.markdown("### ⭐ お気に入り")
            for query in st.session_state.favorites:
                col1, col2 = st.columns([4, 1])
                with col1:
                    if st.button(query, key=f"fav_exec_{query}", use_container_width=True):
                        st.session_state.input_query = query
                with col2:
                    if st.button("×", key=f"remove_fav_{query}", help="削除"):
                        st.session_state.favorites.remove(query)
                        st.rerun()
        
        # データベース情報
        st.divider()
        st.markdown("### 📊 データベース情報")
        
        dm = DataManager()
        tables = dm.get_tables()
        dm.close()
        
        if tables:
            st.info(f"**利用可能なテーブル:** {len(tables)}個")
            for table in tables[:5]:  # 最初の5個まで表示
                st.text(f"• {table}")
            if len(tables) > 5:
                st.text(f"... 他 {len(tables) - 5}個")
        else:
            st.warning("テーブルがありません")
        
        # 履歴表示
        if st.session_state.query_history:
            st.divider()
            st.markdown("### 📜 クエリ履歴")
            for i, item in enumerate(reversed(st.session_state.query_history[-5:]), 1):
                status_icon = "✅" if item.get('success') else "❌"
                st.text(f"{status_icon} {item['query'][:30]}...")


def render_query_input():
    """クエリ入力部分のレンダリング"""
    st.title("🤖 BIエージェント")
    st.markdown("自然言語でデータを分析・可視化します")
    
    # ヒント表示
    with st.expander("💡 使い方のヒント", expanded=False):
        st.markdown("""
        **基本的な質問例:**
        - 「月次売上の推移を見せて」
        - 「カテゴリ別の売上を比較したい」
        - 「顧客の年齢分布は？」
        
        **高度な質問例:**
        - 「2024年の地域別売上トップ10」
        - 「満足度4以上の顧客の割合」
        - 「商品カテゴリごとの月次売上推移」
        """)
    
    col1, col2, col3 = st.columns([5, 1, 1])
    
    with col1:
        query = st.text_area(
            "データについて質問してください",
            placeholder="例: カテゴリ別の売上を棒グラフで表示\n複数行で詳細な指定も可能です",
            key="input_query",
            height=80
        )
    
    with col2:
        execute_button = st.button(
            "🔍 分析実行", 
            type="primary", 
            use_container_width=True,
            disabled=not query
        )
    
    with col3:
        clear_button = st.button(
            "🗑️ クリア",
            use_container_width=True,
            help="入力と結果をクリア"
        )
        
        if clear_button:
            st.session_state.input_query = ""
            st.session_state.current_result = None
            st.rerun()
    
    return query, execute_button


def execute_analysis(query: str) -> Dict[str, Any]:
    """分析の実行（API）"""
    try:
        # キャッシュオプションを考慮
        use_cache = st.session_state.get('use_cache', True)
        result = execute_query(query, use_cache=use_cache)
        
        # 実行時間の記録
        if 'execution_time' not in result:
            result['execution_time'] = 0
        
        return result
    except Exception as e:
        error_handler = get_error_handler()
        return error_handler.handle_error(e, {'query': query})


def render_results(result: Dict[str, Any]):
    """結果の表示"""
    # キャッシュ情報表示
    if result.get('from_cache'):
        st.info("🚀 キャッシュから取得しました（高速）")
    
    # エラー表示
    if result.get('error'):
        col1, col2 = st.columns([4, 1])
        with col1:
            st.error(f"エラーが発生しました: {result['error']}")
        with col2:
            if st.button("🔄 再試行", type="secondary"):
                st.rerun()
        
        # エラー詳細
        if result.get('error_id'):
            with st.expander("エラー詳細"):
                st.caption(f"エラーID: {result['error_id']}")
                if result.get('technical_details'):
                    st.code(result['technical_details'])
        return
    
    # 実行時間表示
    if result.get('execution_time'):
        st.caption(f"⏱️ 実行時間: {result['execution_time']:.2f}秒")
    
    # タブで結果を表示
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 可視化", 
        "📋 データ", 
        "🔍 SQL", 
        "📈 統計",
        "ℹ️ 詳細"
    ])
    
    with tab1:
        render_visualization(result)
    
    with tab2:
        render_data_table(result)
    
    with tab3:
        render_sql(result)
    
    with tab4:
        render_statistics(result)
    
    with tab5:
        render_details(result)


def render_visualization(result: Dict[str, Any]):
    """可視化の表示"""
    if result.get('vega_lite_spec'):
        try:
            # Vega-Lite仕様内のDecimal型を処理
            spec = result['vega_lite_spec']
            if 'data' in spec and 'values' in spec['data']:
                for row in spec['data']['values']:
                    for key, value in row.items():
                        if isinstance(value, Decimal):
                            row[key] = float(value)
            
            st.vega_lite_chart(
                spec,
                use_container_width=True
            )
        except Exception as e:
            st.error(f"チャート表示エラー: {e}")
            
            # フォールバック: JSONとして表示
            with st.expander("Vega-Lite仕様（デバッグ用）"):
                st.json(result['vega_lite_spec'])
    else:
        st.info("可視化仕様が生成されませんでした。データタブをご確認ください。")


def render_data_table(result: Dict[str, Any]):
    """データテーブルの表示"""
    if result.get('fetched_data'):
        # Decimal型を処理
        data = result['fetched_data']
        for row in data:
            for key, value in row.items():
                if isinstance(value, Decimal):
                    row[key] = float(value)
        df = pd.DataFrame(data)
        
        # データ情報
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("行数", f"{len(df):,}")
        with col2:
            st.metric("列数", len(df.columns))
        with col3:
            st.metric("チャートタイプ", result.get('chart_type', 'N/A'))
        with col4:
            memory_usage = df.memory_usage(deep=True).sum() / 1024 / 1024
            st.metric("メモリ使用量", f"{memory_usage:.2f} MB")
        
        # フィルタリングオプション
        with st.expander("🔧 データフィルタ", expanded=False):
            # カラム選択
            selected_columns = st.multiselect(
                "表示する列を選択",
                options=df.columns.tolist(),
                default=df.columns.tolist()
            )
            
            # 行数制限
            max_rows = st.slider(
                "表示行数",
                min_value=10,
                max_value=min(len(df), 5000),
                value=min(len(df), 100),
                step=10
            )
            
            # フィルタ適用
            display_df = df[selected_columns].head(max_rows) if selected_columns else df.head(max_rows)
        
        # expanderが閉じている場合はデフォルト表示
        if 'display_df' not in locals():
            display_df = df
        
        # データ表示
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )
        
        # ダウンロードオプション
        col1, col2 = st.columns(2)
        with col1:
            csv = df.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="📥 CSVダウンロード",
                data=csv.encode('utf-8-sig'),
                file_name=f"data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        with col2:
            # Excel形式でのダウンロード
            import io
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Data', index=False)
            
            st.download_button(
                label="📥 Excelダウンロード",
                data=buffer.getvalue(),
                file_name=f"data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.ms-excel",
                use_container_width=True
            )
    else:
        st.warning("データが取得されませんでした")


def render_sql(result: Dict[str, Any]):
    """SQL表示"""
    if result.get('generated_sql'):
        # SQLフォーマット
        sql = result['generated_sql']
        
        # コピーボタン付きで表示
        st.code(sql, language='sql')
        
        # SQLの詳細情報
        with st.expander("SQL詳細", expanded=False):
            # 使用テーブルの抽出
            tables = []
            for table in ['sales', 'customers', 'surveys']:
                if table.lower() in sql.lower():
                    tables.append(table)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("使用テーブル", ", ".join(tables) if tables else "N/A")
            with col2:
                has_group_by = "GROUP BY" in sql.upper()
                st.metric("集計", "あり" if has_group_by else "なし")
            with col3:
                has_limit = "LIMIT" in sql.upper()
                st.metric("行数制限", "あり" if has_limit else "なし")
    else:
        st.info("SQLが生成されませんでした")


def render_details(result: Dict[str, Any]):
    """詳細情報の表示"""
    # 解析結果
    if result.get('parsed_intent'):
        st.subheader("解析結果")
        st.json(result['parsed_intent'])
    
    # 処理ステータス
    st.subheader("処理ステータス")
    status_data = {
        "クエリ解析": "✅" if result.get('parsed_intent') else "⏸️",
        "SQL生成": "✅" if result.get('generated_sql') else "❌",
        "データ取得": "✅" if result.get('fetched_data') else "❌",
        "チャート選択": "✅" if result.get('chart_type') else "❌",
        "仕様生成": "✅" if result.get('vega_lite_spec') else "❌",
        "検証": "✅" if result.get('is_valid') else "❌"
    }
    
    cols = st.columns(len(status_data))
    for i, (key, value) in enumerate(status_data.items()):
        with cols[i]:
            st.metric(key, value)
    
    # デバッグ情報
    with st.expander("デバッグ情報"):
        debug_info = {
            k: v for k, v in result.items()
            if k not in ['fetched_data', 'vega_lite_spec']
        }
        st.json(debug_info)


def render_statistics(result: Dict[str, Any]):
    """統計情報の表示"""
    if result.get('fetched_data'):
        # Decimal型を処理
        data = result['fetched_data']
        for row in data:
            for key, value in row.items():
                if isinstance(value, Decimal):
                    row[key] = float(value)
        df = pd.DataFrame(data)
        
        # 数値列の統計
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        if numeric_cols:
            st.subheader("📊 数値列の統計")
            stats_df = df[numeric_cols].describe()
            st.dataframe(stats_df, use_container_width=True)
        
        # カテゴリ列の情報
        categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
        if categorical_cols:
            st.subheader("📝 カテゴリ列の情報")
            for col in categorical_cols:
                unique_count = df[col].nunique()
                most_common = df[col].mode()[0] if not df[col].empty else "N/A"
                # Decimal型の場合は文字列に変換
                if isinstance(most_common, Decimal):
                    most_common = str(most_common)
                col1, col2 = st.columns(2)
                with col1:
                    st.metric(f"{col} - ユニーク数", unique_count)
                with col2:
                    st.metric(f"{col} - 最頻値", str(most_common))
        
        # データ品質
        st.subheader("✅ データ品質")
        quality_metrics = {
            "欠損値の数": df.isnull().sum().sum(),
            "欠損値の割合": f"{(df.isnull().sum().sum() / (len(df) * len(df.columns)) * 100):.2f}%",
            "重複行数": df.duplicated().sum()
        }
        
        cols = st.columns(len(quality_metrics))
        for i, (key, value) in enumerate(quality_metrics.items()):
            with cols[i]:
                st.metric(key, value)
    else:
        st.info("統計情報を表示するデータがありません")


def main():
    """メインアプリケーション"""
    # セッション状態の初期化
    init_session_state()
    
    # サイドバー
    render_sidebar()
    
    # メインエリア
    query, execute_button = render_query_input()
    
    # 実行
    if execute_button and query:
        with st.spinner("分析中..."):
            try:
                # 実行時間の計測
                start_time = time.time()
                
                # 分析実行
                result = execute_analysis(query)
                
                # 実行時間の記録
                execution_time = time.time() - start_time
                result['execution_time'] = execution_time
                
                # 結果を保存
                st.session_state.current_result = result
                st.session_state.query_history.append({
                    'query': query,
                    'timestamp': datetime.now().isoformat(),
                    'success': not result.get('error'),
                    'execution_time': execution_time
                })
                
                # 成功メッセージ
                if not result.get('error'):
                    st.success(f"分析完了！ ({execution_time:.2f}秒)")
                
            except Exception as e:
                error_handler = get_error_handler()
                error_result = error_handler.handle_error(e, {'query': query})
                st.session_state.current_result = error_result
                
                st.error(f"予期しないエラー: {error_result['error']}")
                if st.checkbox("詳細なエラー情報を表示"):
                    st.code(traceback.format_exc())
    
    # 結果表示
    if st.session_state.current_result:
        render_results(st.session_state.current_result)


if __name__ == "__main__":
    main()