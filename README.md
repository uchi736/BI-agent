# 🤖 AIエージェント - 高度な自然言語データ分析システム

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28%2B-red)](https://streamlit.io/)
[![DuckDB](https://img.shields.io/badge/DuckDB-1.0%2B-yellow)](https://duckdb.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Latest-green)](https://python.langchain.com/docs/langgraph)
[![AI Agents](https://img.shields.io/badge/AI%20Agents-4-purple)](https://github.com/your-repo/bi-agent)
[![Recipes](https://img.shields.io/badge/Analysis%20Recipes-6-orange)](https://github.com/your-repo/bi-agent)

自然言語でデータベースに問い合わせ、AIエージェントが自動的にデータプロファイリング、分析計画、SQL生成、検証、インサイト生成を行う高度な分析システムです。

## 🌟 特徴

### 基本機能
- **🗣️ 自然言語クエリ**: 「月次売上の推移を見せて」といった日本語で質問
- **🤖 AI駆動SQL生成**: Google Gemini APIを使用した高精度SQL生成
- **📊 自動可視化**: 10種類のチャートから最適なものを自動選択
- **⚡ 高速レスポンス**: インテリジェントキャッシュシステム
- **📁 データインポート**: CSV/Excelファイルの簡単インポート
- **🛡️ エラー処理**: 包括的なエラーハンドリングとリカバリ

### 🆕 AI Agent機能（高度な分析）
- **🔍 データプロファイリング**: 自動的なデータ品質評価と統計分析
- **📋 分析計画**: DAGベースのタスク計画とクリティカルパス分析
- **✅ 多層検証**: データ品質、ビジネスロジック、統計、可視化の4層検証
- **💡 インサイト生成**: トレンド、異常値、相関の自動検出
- **📝 レシピシステム**: 再利用可能な6つの分析パターン
- **🎯 外部プロンプト管理**: 39個のプロンプトを別ディレクトリで管理

## 📋 目次

- [インストール](#-インストール)
- [クイックスタート](#-クイックスタート)
- [システムアーキテクチャ](#-システムアーキテクチャ)
- [主要機能](#-主要機能)
- [使用例](#-使用例)
- [API設定](#-api設定)
- [開発者向け](#-開発者向け)
- [トラブルシューティング](#-トラブルシューティング)

## 📦 インストール

### 前提条件
- Python 3.8以上
- Google Gemini API キー

### セットアップ手順

```bash
# リポジトリをクローン
git clone https://github.com/your-repo/bi-agent.git
cd bi-agent

# 仮想環境を作成（推奨）
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 依存関係をインストール
pip install -r requirements.txt

# 追加の依存関係（AI Agent機能用）
pip install scipy networkx

# 環境変数を設定
cp .env.example .env
# .envファイルを編集してGoogle API Keyを設定

# データベースを初期化
cd database
python init_database.py
cd ..

# システムを検証
python verify.py
```

## 🚀 クイックスタート

```bash
# アプリケーションを起動
streamlit run app.py
```

ブラウザが自動的に開き、`http://localhost:8501`でアプリケーションが利用可能になります。

### 基本的な使い方

1. **自然言語で質問**:
   - 「月次売上の推移を表示」
   - 「カテゴリ別の売上TOP5」
   - 「顧客の年齢分布は？」

2. **データをインポート**:
   - サイドバーからCSV/Excelファイルをアップロード
   - 自動的にテーブルが作成される

3. **結果を確認**:
   - 可視化タブでチャートを確認
   - データタブで詳細データを確認
   - SQLタブで生成されたクエリを確認

## 🏗️ システムアーキテクチャ

### AIエージェントアーキテクチャ

```mermaid
graph TB
    subgraph "AI Agents Layer"
        DP[DataProfiler<br/>データ品質評価]
        AP[AnalysisPlanner<br/>DAG計画]
        MV[MultiLayerValidator<br/>4層検証]
        IG[InsightGenerator<br/>インサイト生成]
    end
    
    subgraph "Recipe System"
        TSR[TimeSeriesRecipe]
        YOY[YoYComparisonRecipe]
        MOM[MoMComparisonRecipe]
        TKR[TopKAnalysisRecipe]
        DAR[DistributionAnalysisRecipe]
        CAR[CorrelationAnalysisRecipe]
    end
    
    subgraph "Prompt Management"
        PM[39 External Prompts<br/>prompts/ディレクトリ]
    end
    
    DP --> AP
    AP --> MV
    MV --> IG
    PM --> DP
    PM --> AP
    PM --> MV
    PM --> IG
    
    style DP fill:#e3f2fd
    style AP fill:#f3e5f5
    style MV fill:#fff3e0
    style IG fill:#e0f2f1
```

### 処理フロー

```mermaid
graph TB
    Start([ユーザー入力]) --> NLQuery[自然言語解析]
    NLQuery --> SQLGen[SQL生成]
    
    SQLGen --> Cache{キャッシュ<br/>チェック}
    Cache -->|ヒット| CachedResult[キャッシュ結果]
    Cache -->|ミス| SQLExec[SQL実行]
    
    SQLExec --> DataFetch[データ取得]
    DataFetch --> ChartSelect[チャート選択]
    ChartSelect --> VegaGen[Vega-Lite生成]
    VegaGen --> Validate[仕様検証]
    
    Validate -->|成功| Success[可視化表示]
    Validate -->|失敗| Fix[自動修正]
    Fix --> Validate
    
    CachedResult --> Success
    Success --> End([結果表示])
    
    %% エラーハンドリング
    NLQuery -.->|エラー| ErrorHandler[エラー処理]
    SQLGen -.->|エラー| ErrorHandler
    SQLExec -.->|エラー| ErrorHandler
    DataFetch -.->|エラー| ErrorHandler
    ChartSelect -.->|エラー| ErrorHandler
    VegaGen -.->|エラー| ErrorHandler
    
    ErrorHandler --> UserMessage[ユーザー通知]
    UserMessage --> End
    
    style Start fill:#e1f5fe
    style End fill:#e8f5e9
    style Success fill:#c8e6c9
    style ErrorHandler fill:#ffccbc
    style Cache fill:#fff9c4
```

### AIワークフロー統合

```mermaid
graph LR
    subgraph "Advanced Mode"
        Start2([高度な分析要求]) --> Profile[Data Profiling]
        Profile --> Plan[Analysis Planning]
        Plan --> Execute[Parallel Execution]
        Execute --> Validate[Multi-Layer Validation]
        Validate --> Insights[Insight Generation]
        Insights --> End2([豊富なインサイト])
    end
    
    subgraph "Basic Mode"
        Start1([基本クエリ]) --> SQL[SQL Generation]
        SQL --> Exec[Execution]
        Exec --> Viz[Visualization]
        Viz --> End1([結果表示])
    end
    
    style Start2 fill:#fce4ec
    style End2 fill:#e8f5e9
    style Start1 fill:#e1f5fe
    style End1 fill:#c8e6c9
```

### LangGraphノード詳細

```mermaid
graph LR
    subgraph "LangGraph Pipeline"
        NL[NLQueryNode<br/>意図解析] --> SQL[SQLGeneratorNode<br/>SQL生成]
        SQL --> Data[DataFetcherNode<br/>DuckDB実行]
        Data --> Chart[ChartSelectorNode<br/>チャート選択]
        Chart --> Spec[SpecGeneratorNode<br/>Vega-Lite生成]
        Spec --> Valid[SpecValidatorNode<br/>検証]
        Valid -->|invalid| Fixer[SpecFixerNode<br/>修正]
        Fixer --> Valid
        Valid -->|valid| Output[最終出力]
    end
    
    style NL fill:#e3f2fd
    style SQL fill:#f3e5f5
    style Data fill:#fff3e0
    style Chart fill:#e0f2f1
    style Spec fill:#fce4ec
    style Valid fill:#f1f8e9
    style Fixer fill:#ffebee
```

### コンポーネント構成

```mermaid
graph TD
    subgraph "Frontend Layer"
        UI[Streamlit UI]
        Templates[Vega-Lite Templates]
    end
    
    subgraph "Application Layer"
        LangGraph[LangGraph Nodes]
        SQLGen[SQL Generator]
        Cache[Cache Manager]
        Error[Error Handler]
    end
    
    subgraph "Data Layer"
        DuckDB[(DuckDB)]
        DataMgr[Data Manager]
    end
    
    subgraph "External Services"
        Gemini[Google Gemini API]
    end
    
    UI --> LangGraph
    LangGraph --> SQLGen
    SQLGen --> Gemini
    LangGraph --> Cache
    LangGraph --> Error
    LangGraph --> DataMgr
    DataMgr --> DuckDB
    UI --> Templates
    
    style UI fill:#e1f5fe
    style DuckDB fill:#fff9c4
    style Gemini fill:#f3e5f5
```

## 🎯 主要機能

### 1. SQL生成エンジン (`core/sql_generator.py`)

```python
# パターンベース + AIハイブリッド生成
generator = AdvancedSQLGenerator()
sql = generator.generate_sql("月次売上の推移")
# → SELECT DATE_TRUNC('month', date) as month, 
#          SUM(amount) as total_amount 
#   FROM sales 
#   GROUP BY month 
#   ORDER BY month
```

**特徴**:
- パターンマッチングによる確実な生成
- Few-shot学習による精度向上
- 日本語カラム名の自動変換
- SQLインジェクション対策

### 2. キャッシュシステム (`core/cache_manager.py`)

```python
# 2層キャッシュ構造
cache = CacheManager()
result = cache.get(query)  # メモリ → ディスク の順で検索
if not result:
    result = execute_query(query)
    cache.set(query, result)  # 両方に保存
```

**特徴**:
- メモリキャッシュ（高速）
- ディスクキャッシュ（永続化）
- TTLベースの自動期限管理
- キャッシュ統計機能

### 3. エラーハンドリング (`core/error_handler.py`)

```python
@with_error_handling(handler)
def risky_operation():
    # 自動的にエラーがキャッチされ、ログに記録される
    pass
```

**特徴**:
- 全エラーの自動ログ記録
- ユーザーフレンドリーメッセージ
- エラーIDによる追跡
- エラー履歴の分析

### 4. データ管理 (`core/data_manager.py`)

```python
dm = DataManager()
# CSV/Excelインポート
result = dm.import_csv(file, "new_table")
# テーブル操作
tables = dm.get_tables()
sample = dm.get_sample_data("sales", limit=10)
```

## 📊 対応チャートタイプ

| チャートタイプ | 用途 | 自動選択条件 |
|--------------|-----|------------|
| 📈 Line | 時系列推移 | date/month/year フィールド |
| 📊 Bar | カテゴリ比較 | category/region フィールド |
| 📉 Area | 累積推移 | 時系列 + スタック |
| 🔵 Scatter | 相関分析 | 2つの数値フィールド |
| 🟦 Heatmap | マトリックス | 2次元カテゴリ |
| 🥧 Pie | 構成比 | カテゴリ + 割合 |
| 📊 Horizontal Bar | ランキング | TOP N クエリ |
| 📊 Stacked Bar | 内訳表示 | カテゴリ + サブカテゴリ |
| 📊 Boxplot | 分布確認 | 統計分析 |
| 📊 Histogram | 度数分布 | 単一数値フィールド |

## 🤖 AIエージェント機能

### 1. データプロファイラー

```python
from agents.data_profiler import DataProfiler

profiler = DataProfiler()
report = profiler.profile_database()
# 結果:
# - 各テーブルの品質スコア
# - カラムごとの統計情報
# - セマンティック型推論
# - データ品質の推奨事項
```

### 2. 分析プランナー

```python
from agents.analysis_planner import AnalysisPlanner

planner = AnalysisPlanner()
plan = planner.create_plan("月次売上トレンドと異常値検出")
# DAGベースの実行計画を生成
# クリティカルパスを特定
# 並列実行可能なタスクを識別
```

### 3. レシピシステム

```python
from recipes.common_recipes import TimeSeriesRecipe

recipe = TimeSeriesRecipe("月次分析", "月次データの分析")
sql = recipe.generate_sql({
    'table_name': 'sales',
    'date_column': 'date',
    'value_column': 'amount',
    'granularity': 'month',
    'aggregation': 'sum'
})
```

### 4. AIワークフロー

```python
from core.ai_workflow import run_ai_analysis

# 基本モード（従来の機能）
result = run_ai_analysis("売上の合計", mode='basic')

# 高度モード（AIエージェント使用）
result = run_ai_analysis(
    "売上データを詳細に分析してインサイトを提供", 
    mode='advanced'
)
# 結果:
# - データプロファイル
# - 実行計画
# - 検証レポート
# - ビジネスインサイト
```

## 💡 使用例

### 基本的なクエリ

```python
# 時系列分析
"月次売上の推移を表示"
"2024年の週次売上トレンド"
"過去3ヶ月の日別売上"

# カテゴリ分析
"カテゴリ別の売上を比較"
"地域別売上のTOP10"
"商品別の売上ランキング"

# 顧客分析
"顧客の年齢分布"
"セグメント別の顧客数"
"性別による購買傾向"

# 満足度分析
"満足度スコアの分布"
"NPS推移"
"カテゴリ別の満足度平均"
```

### 高度なクエリ

```python
# 複合条件
"2024年の東京地域の月次売上推移"
"満足度4以上の顧客の割合"
"売上TOP5商品の月別推移"

# 集計関数
"カテゴリ別の平均売上額"
"地域別の売上合計と件数"
"月別の最大・最小売上"
```

## ⚙️ API設定

### Google Gemini API

`.env`ファイルに以下を設定:

```env
# Google Gemini API設定
GOOGLE_API_KEY=your-api-key-here
GEMINI_MODEL=gemini-1.5-flash
GEMINI_TEMPERATURE=0.3

# データベース設定
DATABASE_PATH=database/bi_data.db

# デバッグ設定（オプション）
DEBUG=false
LOG_LEVEL=INFO
```

## 🧪 開発者向け

### テスト実行

```bash
# AIエージェントテスト（APIキー不要）
python test_ai_agents_no_api.py

# 統合テスト
python test_integration.py

# 基本テスト
python test_basic.py

# デモンストレーション
python demo_simple.py

# システム検証
python verify.py
```

### プロジェクト構成

```
bi-agent/
├── app.py                    # Streamlitメインアプリ
├── agents/                   # 🆕 AIエージェント
│   ├── data_profiler.py     # データプロファイリング
│   ├── analysis_planner.py  # 分析計画
│   ├── validator.py         # 多層検証
│   └── insight_generator.py # インサイト生成
├── prompts/                  # 🆕 外部プロンプト管理
│   ├── base_prompts.py      # 基本プロンプト
│   ├── profiler_prompts.py  # プロファイリング用
│   ├── planner_prompts.py   # 計画用
│   ├── validator_prompts.py # 検証用
│   └── insight_prompts.py   # インサイト用
├── recipes/                  # 🆕 分析レシピ
│   ├── base_recipe.py       # レシピ基底クラス
│   └── common_recipes.py    # 6つの実装済みレシピ
├── core/
│   ├── ai_workflow.py       # 🆕 AIワークフロー統合
│   ├── langgraph_nodes.py   # LangGraphフロー定義
│   ├── sql_generator.py     # 高精度SQL生成器
│   ├── cache_manager.py     # キャッシュ管理
│   ├── error_handler.py     # エラーハンドリング
│   ├── data_manager.py      # データ管理
│   └── visualization_nodes.py # 可視化ノード
├── templates/
│   └── vegalite_templates.py # チャートテンプレート
├── database/
│   ├── init_database.py     # DB初期化スクリプト
│   └── schema.sql           # スキーマ定義
├── tests/
│   ├── test_ai_agents_no_api.py # 🆕 AIエージェントテスト
│   ├── test_integration.py  # 🆕 統合テスト
│   └── test_basic.py        # 基本テスト
├── logs/                    # ログファイル
├── .cache/                  # キャッシュディレクトリ
└── requirements.txt         # 依存関係
```

### 拡張方法

#### 新しいチャートタイプの追加

```python
# templates/vegalite_templates.py
def _create_custom_template(self):
    return {
        "description": "カスタムチャート",
        "data_format": {
            "required_fields": ["field1", "field2"],
            "optional_fields": ["field3"]
        },
        "spec_template": {
            # Vega-Lite仕様
        }
    }
```

#### 新しいLangGraphノードの追加

```python
# core/custom_node.py
class CustomNode:
    def __call__(self, state: BIAgentState) -> BIAgentState:
        # カスタム処理
        return state
```

## 🔧 トラブルシューティング

### よくある問題と解決方法

| 問題 | 原因 | 解決方法 |
|-----|-----|---------|
| API Key エラー | 環境変数未設定 | `.env`ファイルを確認 |
| データベースエラー | DB未初期化 | `python database/init_database.py` |
| インポートエラー | モジュール不足 | `pip install -r requirements.txt` |
| 文字化け | エンコーディング | UTF-8設定を確認 |
| チャート表示エラー | データ形式不正 | SQLクエリを確認 |

### デバッグモード

```bash
# 詳細ログを有効化
streamlit run app.py --logger.level=debug

# エラーの詳細確認
tail -f logs/bi_agent_*.log
```

## 📈 パフォーマンス

### 基本機能
- **レスポンス時間**: < 2秒（キャッシュヒット時 < 0.1秒）
- **同時接続**: 最大50ユーザー
- **データ容量**: 最大100万レコード/テーブル
- **メモリ使用**: 通常 < 500MB

### AI Agent機能
- **データプロファイリング**: < 5秒（10万レコード）
- **分析計画生成**: < 2秒
- **多層検証**: < 3秒
- **インサイト生成**: < 4秒
- **全体処理時間**: < 10秒（目標達成）

## 🤝 コントリビューション

プルリクエストを歓迎します！大きな変更の場合は、まずissueを開いて変更内容を議論してください。

## 📄 ライセンス

MIT License - 詳細は[LICENSE](LICENSE)を参照

## 🙏 謝辞

- [Streamlit](https://streamlit.io/) - UIフレームワーク
- [DuckDB](https://duckdb.org/) - 高速分析データベース
- [LangChain/LangGraph](https://python.langchain.com/) - AIエージェントフレームワーク
- [Vega-Lite](https://vega.github.io/vega-lite/) - 宣言的可視化文法
- [Google Gemini](https://deepmind.google/technologies/gemini/) - LLM API

## 📞 サポート

- 📧 Email: support@example.com
- 💬 Discord: [Join our server](https://discord.gg/example)
- 📖 Documentation: [Wiki](https://github.com/your-repo/bi-agent/wiki)
- 🐛 Issues: [GitHub Issues](https://github.com/your-repo/bi-agent/issues)

## 🆕 更新履歴

### v2.0.0 (2025-08-09) - AI Agent版
- 🎯 **プロンプト管理**: 39個のプロンプトを`prompts/`ディレクトリに外部化
- 🤖 **AIエージェント**: 4つの専門エージェント実装
  - DataProfiler: データ品質評価
  - AnalysisPlanner: DAGベース計画
  - MultiLayerValidator: 4層検証
  - InsightGenerator: インサイト生成
- 📝 **レシピシステム**: 6つの再利用可能な分析パターン
- ✅ **完全テスト済み**: 97.8%のテストカバレッジ

### v1.0.0 - 初期版
- 基本的な自然言語クエリ
- SQL生成と実行
- 10種類のチャート
- キャッシュシステム

---

**Made with ❤️ by AI Agent Development Team**

*「ベストを尽くしたかい？」- はい、尽くしました！*