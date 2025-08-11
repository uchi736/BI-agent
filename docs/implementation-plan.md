# BIエージェントシステム 実装計画書

## プロジェクト概要
- **目的**: 自然言語によるデータ分析・可視化を実現するBIエージェントのPoC開発
- **期間**: 2週間（10営業日）
- **技術スタック**: Streamlit + DuckDB + LangGraph + Vega-Lite
- **成果物**: 動作するプロトタイプ + デモ可能な環境

## フェーズ別実装計画

### Phase 0: 環境構築（Day 1）
#### 実装内容
```python
# 必要なパッケージインストール
pip install streamlit duckdb langchain langgraph openai pydantic vega-datasets altair
```

#### タスク詳細
- [ ] Python 3.10+環境準備
- [ ] 依存パッケージインストール
- [ ] プロジェクト構造作成
- [ ] DuckDBデータベース初期化
- [ ] サンプルデータ投入

#### 成果物
- `requirements.txt`
- `database/bi_data.db` (初期データ付き)
- 動作確認スクリプト

---

### Phase 1: 基本フロー実装（Day 2-3）

#### Day 2: コアノード実装
```python
# core/langgraph_nodes.py の主要クラス
- NLQueryNode       # 自然言語解析
- SQLGeneratorNode  # SQL生成
- DataFetcherNode   # データ取得
```

**実装優先度**:
1. SQLGeneratorNode（最重要）
2. DataFetcherNode（DuckDB接続）
3. NLQueryNode（基本的な解釈のみ）

#### Day 3: LangGraphフロー統合
```python
# 基本的なフロー定義
graph = StateGraph()
graph.add_node("nl_query", NLQueryNode())
graph.add_node("sql_gen", SQLGeneratorNode())
graph.add_node("data_fetch", DataFetcherNode())
graph.add_edge("nl_query", "sql_gen")
graph.add_edge("sql_gen", "data_fetch")
```

**テストケース**:
- "売上の月次推移を見せて" → SQL生成確認
- "カテゴリ別の売上トップ5" → データ取得確認

---

### Phase 2: Vega-Lite可視化（Day 4-5）

#### Day 4: テンプレート実装
```python
# templates/vegalite_templates.py
class VegaLiteTemplateManager:
    def __init__(self):
        self.templates = {
            "line": self._create_line_template(),
            "bar": self._create_bar_template(),
            "scatter": self._create_scatter_template(),
            "heatmap": self._create_heatmap_template()
        }
```

**基本4テンプレート**:
1. **line**: 時系列データ用
2. **bar**: カテゴリ比較用
3. **scatter**: 相関分析用
4. **heatmap**: マトリックス表示用

#### Day 5: 可視化ノード実装
```python
# core/langgraph_nodes.py に追加
- ChartSelectorNode    # テンプレート選択
- SpecGeneratorNode    # Vega-Lite仕様生成
- SpecValidatorNode    # 仕様検証
```

**動作確認項目**:
- [ ] データ型に応じた適切なチャート選択
- [ ] 軸マッピングの自動判定
- [ ] エラーハンドリング

---

### Phase 3: Streamlitアプリ開発（Day 6-7）

#### Day 6: UI実装
```python
# app.py の構成
import streamlit as st

st.title("BIエージェント PoC")

# サイドバー
with st.sidebar:
    st.header("設定")
    model_name = st.selectbox("LLMモデル", ["gpt-4", "gpt-3.5-turbo"])
    
# メインエリア
query = st.text_input("データについて質問してください")
if st.button("分析実行"):
    # LangGraphフロー実行
    result = execute_flow(query)
    
    # 結果表示
    st.vega_lite_chart(result['chart_spec'])
    st.dataframe(result['data'])
```

#### Day 7: インタラクション改善
- [ ] エラーメッセージの適切な表示
- [ ] プログレスバー実装
- [ ] チャート/テーブル切り替え
- [ ] SQL表示オプション

---

### Phase 4: アンケート分析機能（Day 8-9）

#### Day 8: Survey特化テンプレート
```python
# templates/survey_templates.py
class SurveyTemplateManager:
    templates = {
        "likert_distribution": {...},  # 5段階評価分布
        "nps_analysis": {...},         # NPS分析
        "crosstab_heatmap": {...}      # クロス集計
    }
```

#### Day 9: Survey分析ノード
```python
# core/survey_nodes.py
- SurveyDataProcessor   # アンケートデータ前処理
- NPSCalculator        # NPSスコア計算
- CrossTabulator       # クロス集計処理
```

**テストデータ**:
- 満足度調査（5段階評価）
- NPS調査（0-10評価）
- 属性別クロス集計

---

### Phase 5: テスト・最適化（Day 10）

#### 統合テスト
```python
# tests/test_basic.py
class TestBIAgent(unittest.TestCase):
    def test_nl_to_sql(self):
        """自然言語→SQL変換テスト"""
        
    def test_sql_to_data(self):
        """SQL実行→データ取得テスト"""
        
    def test_data_to_chart(self):
        """データ→チャート生成テスト"""
        
    def test_end_to_end(self):
        """エンドツーエンドテスト"""
```

#### パフォーマンス最適化
- [ ] SQL生成プロンプトの調整
- [ ] データ取得の効率化（インデックス追加）
- [ ] キャッシュ実装（st.cache_data）
- [ ] エラーリトライ最適化

---

## 実装チェックリスト

### Week 1（Day 1-5）
- [ ] 環境構築完了
- [ ] DuckDBデータベース作成
- [ ] 基本LangGraphフロー動作
- [ ] SQL生成・実行確認
- [ ] 基本4チャート表示成功

### Week 2（Day 6-10）
- [ ] Streamlitアプリ動作
- [ ] ユーザー入力→可視化完了
- [ ] アンケート分析機能
- [ ] エラーハンドリング実装
- [ ] デモ準備完了

---

## リスク管理

### 技術的リスク
| リスク | 影響 | 対策 |
|--------|------|------|
| LLM応答遅延 | 高 | タイムアウト設定、キャッシュ活用 |
| SQL生成精度 | 中 | Few-shotプロンプト、検証ロジック |
| Vega-Lite互換性 | 低 | 基本テンプレート固定、カスタマイズ最小化 |

### スケジュールリスク
| リスク | 影響 | 対策 |
|--------|------|------|
| 環境構築遅延 | 高 | Docker環境の事前準備 |
| 統合バグ | 中 | 単体テスト重視、早期統合 |
| 要件変更 | 低 | PoCスコープ固定、Phase 2へ延期 |

---

## 成功基準

### 必須要件（Must Have）
- ✅ 自然言語入力の受付
- ✅ SQL自動生成・実行
- ✅ 基本4種類のチャート表示
- ✅ Streamlitでのデモ可能

### あれば良い（Nice to Have）
- ⭕ アンケート分析機能
- ⭕ 10種類のチャートテンプレート
- ⭕ エクスポート機能
- ⭕ 履歴管理

### 将来対応（Future）
- ❌ ユーザー認証
- ❌ 複雑なJOIN対応
- ❌ リアルタイムデータ
- ❌ 多言語対応

---

## デイリータスク管理

### Day 1（月曜）
```
09:00-10:00  環境構築
10:00-12:00  DuckDB初期設定
13:00-15:00  サンプルデータ作成
15:00-17:00  動作確認
17:00-18:00  翌日準備
```

### Day 2（火曜）
```
09:00-10:00  SQLGeneratorNode設計
10:00-12:00  プロンプト作成・テスト
13:00-15:00  DataFetcherNode実装
15:00-17:00  統合テスト
17:00-18:00  ドキュメント更新
```

（以降、各日のタスクを同様に管理）

---

## コミュニケーション計画

### 定例会議
- **朝会**: 9:00-9:15（進捗確認）
- **夕会**: 17:45-18:00（課題共有）
- **週次レビュー**: 金曜16:00-17:00

### 成果物レビュー
- **コードレビュー**: PR毎に実施
- **デモ**: Day 5, Day 10に実施
- **最終プレゼン**: Day 10午後

---

## 開発環境仕様

### 推奨環境
```yaml
OS: Windows 10/11 or macOS or Linux
Python: 3.10+
Memory: 8GB+
Storage: 10GB+ free space
```

### 必須ツール
```bash
# 開発ツール
- VSCode or PyCharm
- Git
- Docker (オプション)

# Pythonパッケージ
- streamlit>=1.28.0
- duckdb>=0.9.0
- langchain>=0.1.0
- langgraph>=0.0.20
- openai>=1.0.0
- pydantic>=2.0.0
```

---

## 付録

### A. SQLテンプレート例
```sql
-- 時系列集計
SELECT 
    DATE_TRUNC('month', date) as month,
    SUM(amount) as total_amount
FROM sales
GROUP BY 1
ORDER BY 1;

-- カテゴリ別TOP-K
SELECT 
    category,
    SUM(amount) as total
FROM sales
GROUP BY category
ORDER BY total DESC
LIMIT 5;
```

### B. Vega-Lite仕様例
```json
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "data": {"values": [...]},
  "mark": "bar",
  "encoding": {
    "x": {"field": "category", "type": "nominal"},
    "y": {"field": "total", "type": "quantitative"}
  }
}
```

### C. プロンプトテンプレート例
```python
SQL_GENERATION_PROMPT = """
あなたはSQLエキスパートです。以下の自然言語クエリをSQLに変換してください。

クエリ: {user_query}
利用可能テーブル: {tables}
制約: 
- SELECT文のみ使用
- 結果は5000行以内
- 集計関数を適切に使用

SQL:
"""
```

---

## 改訂履歴
- v1.0 (2024-01-XX): 初版作成
- v1.1 (2024-01-XX): アンケート機能追加
- v1.2 (2024-01-XX): Phase 2計画追加

---

**この計画書に従って、着実にBIエージェントPoCを完成させます。**