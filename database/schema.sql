-- BIエージェント データベーススキーマ定義
-- DuckDB用のテーブル定義とサンプルデータ

-- 売上データテーブル
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    date DATE NOT NULL,
    amount NUMERIC(10,2) NOT NULL,
    category VARCHAR(50) NOT NULL,
    region VARCHAR(50) NOT NULL,
    product_name VARCHAR(100),
    quantity INTEGER DEFAULT 1
);

-- 顧客データテーブル
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    age INTEGER CHECK (age >= 0 AND age <= 120),
    gender VARCHAR(10) CHECK (gender IN ('男性', '女性', 'その他')),
    segment VARCHAR(50),
    registration_date DATE,
    prefecture VARCHAR(20)
);

-- アンケートデータテーブル
CREATE TABLE IF NOT EXISTS surveys (
    id INTEGER PRIMARY KEY,
    respondent_id INTEGER,
    survey_date DATE,
    satisfaction INTEGER CHECK (satisfaction BETWEEN 1 AND 5),
    nps_score INTEGER CHECK (nps_score BETWEEN 0 AND 10),
    category VARCHAR(50),
    comment TEXT,
    FOREIGN KEY (respondent_id) REFERENCES customers(id)
);

-- インデックスの作成（パフォーマンス向上）
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(date);
CREATE INDEX IF NOT EXISTS idx_sales_category ON sales(category);
CREATE INDEX IF NOT EXISTS idx_sales_region ON sales(region);
CREATE INDEX IF NOT EXISTS idx_customers_segment ON customers(segment);
CREATE INDEX IF NOT EXISTS idx_surveys_date ON surveys(survey_date);
CREATE INDEX IF NOT EXISTS idx_surveys_satisfaction ON surveys(satisfaction);