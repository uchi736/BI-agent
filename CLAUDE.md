# BIエージェント - プロジェクト設定

## プロジェクト概要
NL→SQL→Vega-Lite フローを実現するBIエージェントシステム（PoC版）
- **技術スタック**: Streamlit + DuckDB + LangGraph + Vega-Lite
- **処理フロー**: 自然言語 → SQL生成 → データ取得 → Vega-Lite可視化
- **制約**: 外部URL禁止、データはvalues形式のみ、Windows環境対応

## 重要な制約と要件
### パフォーマンス
- レスポンス目標: 10秒以内（全フロー完了）
- データ表示: 最大5000行
- カテゴリ数制限: 多い場合はTop-K + Other でグループ化
- SQL実行タイムアウト: 15秒

### 技術制約
- **エンコーディング**: UTF-8、絵文字禁止（Windows CP932対応）
- **Vega-Lite**: values形式のみ、外部データURL禁止
- **SQL**: 単純SELECT文中心、複雑なJOINは後回し

## ディレクトリ構造
```
bi-agent/
├── app.py                              # Streamlit メインアプリ
├── simple_demo.py                      # 新機能の動作確認用
├── templates/
│   └── vegalite_templates.py          # 10種類の基本テンプレート
├── core/
│   └── langgraph_nodes.py            # LangGraphフロー定義
├── database/
│   ├── bi_data.db                    # DuckDBファイル
│   └── schema.sql                    # スキーマ定義
└── tests/
    └── test_basic.py                  # 基本動作テスト
```

## データベーススキーマ
```sql
-- sales: 売上データ
CREATE TABLE sales (
    date DATE,
    amount NUMERIC(10,2),
    category VARCHAR(50),
    region VARCHAR(50)
);

-- customers: 顧客データ
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    age INTEGER,
    gender VARCHAR(10),
    segment VARCHAR(50)
);

-- surveys: アンケートデータ
CREATE TABLE surveys (
    id INTEGER PRIMARY KEY,
    respondent_id INTEGER,
    satisfaction INTEGER CHECK (satisfaction BETWEEN 1 AND 5),
    nps_score INTEGER CHECK (nps_score BETWEEN 0 AND 10)
);
```

## Vega-Liteテンプレート
### 基本チャート（優先実装）
1. **line**: 時系列推移
2. **bar**: カテゴリ別比較
3. **scatter**: 相関分析
4. **heatmap**: マトリックス表示

### 拡張チャート
5. **stacked_bar**: 積み上げ棒グラフ
6. **boxplot**: 分布確認
7. **area_ma**: 面グラフ＋移動平均
8. **facet**: 多面グラフ
9. **threshold_line**: 閾値ライン付き
10. **horizontal_bar**: 横棒グラフ

### Survey特化チャート
- **likert_distribution**: リッカート尺度分布
- **nps_analysis**: NPS分析
- **crosstab_heatmap**: クロス集計ヒートマップ

## LangGraphフロー

### 処理フロー（シンプル版）
```
NLQueryNode (自然言語解析)
    ↓
SQLGeneratorNode (SQL生成)
    ↓
DataFetcherNode (DuckDB実行)
    ↓
ChartSelectorNode (テンプレート選択)
    ↓
SpecGeneratorNode (Vega-Lite生成)
    ↓
SpecValidatorNode (仕様検証)
    ↓ [エラー時]
SpecFixerNode (自動修正、最大2回リトライ)
```

### 詳細フロー図（Mermaid形式）
```mermaid
graph TD
    Start([開始]) --> NLQuery[NLQueryNode<br/>自然言語解析]
    NLQuery --> SQLGen[SQLGeneratorNode<br/>SQL生成]
    SQLGen --> DataFetch[DataFetcherNode<br/>DuckDB実行]
    DataFetch --> ChartSelect[ChartSelectorNode<br/>テンプレート選択]
    ChartSelect --> SpecGen[SpecGeneratorNode<br/>Vega-Lite生成]
    SpecGen --> SpecValidate[SpecValidatorNode<br/>仕様検証]
    
    SpecValidate -->|検証OK| End([終了])
    SpecValidate -->|エラー検出| SpecFix[SpecFixerNode<br/>自動修正]
    SpecFix --> End
    
    %% スタイリング
    classDef nodeStyle fill:#e1f5fe,stroke:#01579b,stroke-width:2px
    classDef startEnd fill:#c8e6c9,stroke:#2e7d32,stroke-width:2px
    classDef errorNode fill:#ffccbc,stroke:#d84315,stroke-width:2px
    
    class NLQuery,SQLGen,DataFetch,ChartSelect,SpecGen,SpecValidate nodeStyle
    class Start,End startEnd
    class SpecFix errorNode
```

### ノード間のデータフロー
```mermaid
graph LR
    subgraph "BIAgentState"
        Query[user_query<br/>自然言語クエリ]
        SQL[sql_query<br/>生成されたSQL]
        Data[data<br/>取得データ]
        Chart[chart_type<br/>選択チャート]
        Spec[vega_spec<br/>Vega-Lite仕様]
        Valid[is_valid<br/>検証結果]
        Error[error<br/>エラー情報]
    end
    
    Query -->|入力| NLQueryNode
    NLQueryNode -->|解析| SQLGeneratorNode
    SQLGeneratorNode -->|SQL| DataFetcherNode
    DataFetcherNode -->|データ| ChartSelectorNode
    ChartSelectorNode -->|チャート種別| SpecGeneratorNode
    SpecGeneratorNode -->|仕様| SpecValidatorNode
    SpecValidatorNode -->|検証結果| Decision{判定}
    Decision -->|OK| Output[最終出力]
    Decision -->|NG| SpecFixerNode
    SpecFixerNode -->|修正| Output
```

### エラーハンドリングフロー
```mermaid
stateDiagram-v2
    [*] --> Processing: クエリ受信
    Processing --> Validation: 処理実行
    Validation --> Success: 検証OK
    Validation --> Error: エラー検出
    Error --> Retry: 修正可能
    Error --> Failed: 修正不可
    Retry --> Processing: リトライ
    Success --> [*]: 完了
    Failed --> [*]: エラー終了
    
    note right of Retry
        最大2回まで
        自動修正を試行
    end note
```

## よく使うコマンド

### 基本操作
```bash
# アプリ起動
streamlit run app.py

# 簡易テスト実行
python test_basic.py

# 新機能テスト
python simple_demo.py
```

### データベース確認
```bash
# DB接続確認
python -c "import duckdb; conn = duckdb.connect('database/bi_data.db'); print(conn.execute('SELECT COUNT(*) FROM sales').fetchone())"

# テーブル一覧
python -c "import duckdb; conn = duckdb.connect('database/bi_data.db'); print(conn.execute('SHOW TABLES').fetchall())"

# スキーマ確認
python -c "import duckdb; conn = duckdb.connect('database/bi_data.db'); print(conn.execute('DESCRIBE sales').fetchall())"
```

### テンプレート確認
```bash
# 利用可能なテンプレート一覧
python -c "from templates.vegalite_templates import VegaLiteTemplateManager; tm = VegaLiteTemplateManager(); print('\n'.join(tm.templates.keys()))"

# 特定テンプレートの詳細
python -c "from templates.vegalite_templates import VegaLiteTemplateManager; import json; tm = VegaLiteTemplateManager(); print(json.dumps(tm.templates['bar'], indent=2))"
```

### デバッグ
```bash
# Streamlitログ詳細表示
streamlit run app.py --logger.level=debug

# LangGraphフロー確認
python -c "from core.langgraph_nodes import create_graph; g = create_graph(); print(g.nodes)"
```

## エラーハンドリング戦略
1. **SQL生成エラー**: プロンプト調整で再試行
2. **データ取得エラー**: タイムアウト15秒、エラーメッセージ表示
3. **Vega-Lite検証エラー**: SpecFixerNodeで自動修正（最大2回）
4. **レンダリングエラー**: フォールバックでテーブル表示

## 開発ガイドライン（PoC版）

### 優先順位
1. **動作確認** > セキュリティ > パフォーマンス
2. まず基本4パターンで動作確認
3. エラーは画面表示でOK、詳細ログは開発時のみ

### 開発フロー
1. 新機能は `simple_demo.py` で検証
2. 動作確認後 `app.py` に統合
3. `test_basic.py` で回帰テスト
4. 問題があれば個別Nodeレベルでデバッグ

### コーディング規約
- 関数名: snake_case
- クラス名: PascalCase
- 定数: UPPER_SNAKE_CASE
- 型ヒント: 積極的に使用
- docstring: 主要関数には必須

## トラブルシューティング

### よくある問題と対処法
```python
# DuckDB接続エラー
# → ファイルパス確認、権限確認
conn = duckdb.connect('database/bi_data.db', read_only=False)

# Vega-Lite表示エラー
# → st.vega_lite_chart()のuse_container_width=True確認
st.vega_lite_chart(spec, use_container_width=True)

# 文字化け
# → UTF-8エンコーディング、絵文字除去確認
text = text.encode('utf-8', errors='ignore').decode('utf-8')

# メモリエラー（大量データ）
# → LIMIT句追加、サンプリング処理
sql = f"{base_sql} LIMIT 5000"
```

## 次フェーズ（Phase 2）予定
- [ ] 動的スキーマ取得
- [ ] 複雑なJOIN対応
- [ ] カスタムビジュアライゼーション
- [ ] キャッシュ機構
- [ ] ユーザー認証
- [ ] エクスポート機能（PNG/SVG/CSV）

## 参考リンク（内部用）
- Vega-Lite仕様: https://vega.github.io/vega-lite/docs/
- DuckDB SQL: https://duckdb.org/docs/sql/introduction
- Streamlit API: https://docs.streamlit.io/
- LangGraph: https://python.langchain.com/docs/langgraph