"""
DuckDBデータベース初期化スクリプト
サンプルデータの生成と投入
"""

import duckdb
import random
from datetime import datetime, timedelta
import os

def create_database():
    """データベースファイルを作成し、スキーマを適用"""
    db_path = os.path.join(os.path.dirname(__file__), 'bi_data.db')
    conn = duckdb.connect(db_path, read_only=False)
    
    # スキーマファイルを読み込んで実行
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r', encoding='utf-8') as f:
        schema_sql = f.read()
    
    # 各SQLステートメントを個別に実行
    for statement in schema_sql.split(';'):
        if statement.strip():
            conn.execute(statement)
    
    return conn

def generate_sample_data(conn):
    """サンプルデータを生成"""
    
    # 既存のデータをクリア
    conn.execute("DELETE FROM surveys")
    conn.execute("DELETE FROM sales")
    conn.execute("DELETE FROM customers")
    
    # カテゴリと地域の定義
    categories = ['電子機器', '衣料品', '食品', '書籍', '家具', 'スポーツ用品', '化粧品', '玩具']
    regions = ['関東', '関西', '中部', '九州', '東北', '北海道', '中国', '四国']
    segments = ['プレミアム', 'スタンダード', 'エコノミー', 'VIP']
    products = {
        '電子機器': ['スマートフォン', 'ノートPC', 'タブレット', 'イヤホン'],
        '衣料品': ['Tシャツ', 'ジーンズ', 'ジャケット', 'スニーカー'],
        '食品': ['お菓子', '飲料', '冷凍食品', 'インスタント食品'],
        '書籍': ['小説', 'ビジネス書', '雑誌', '参考書'],
        '家具': ['デスク', '椅子', '本棚', 'ソファ'],
        'スポーツ用品': ['ランニングシューズ', 'ヨガマット', 'ダンベル', 'テニスラケット'],
        '化粧品': ['化粧水', 'ファンデーション', 'リップ', 'シャンプー'],
        '玩具': ['ブロック', 'ぬいぐるみ', 'ボードゲーム', 'パズル']
    }
    
    # 日付範囲の設定（過去2年分）
    end_date = datetime.now()
    start_date = end_date - timedelta(days=730)
    
    print("売上データを生成中...")
    # 売上データの生成（10000件）
    sales_data = []
    for i in range(10000):
        date = start_date + timedelta(days=random.randint(0, 730))
        category = random.choice(categories)
        product = random.choice(products[category])
        amount = round(random.uniform(1000, 100000), 2)
        quantity = random.randint(1, 10)
        region = random.choice(regions)
        
        sales_data.append((
            i + 1,
            date.strftime('%Y-%m-%d'),
            amount,
            category,
            region,
            product,
            quantity
        ))
    
    # 売上データの挿入
    conn.executemany(
        "INSERT INTO sales (id, date, amount, category, region, product_name, quantity) VALUES (?, ?, ?, ?, ?, ?, ?)",
        sales_data
    )
    
    print("顧客データを生成中...")
    # 顧客データの生成（1000件）
    customers_data = []
    prefectures = ['東京都', '大阪府', '愛知県', '福岡県', '北海道', '宮城県', '広島県', '神奈川県', 
                   '埼玉県', '千葉県', '兵庫県', '京都府', '静岡県', '茨城県', '群馬県']
    
    for i in range(1000):
        age = random.randint(18, 80)
        gender = random.choice(['男性', '女性', 'その他'])
        segment = random.choice(segments)
        reg_date = start_date + timedelta(days=random.randint(0, 730))
        prefecture = random.choice(prefectures)
        
        customers_data.append((
            i + 1,
            age,
            gender,
            segment,
            reg_date.strftime('%Y-%m-%d'),
            prefecture
        ))
    
    # 顧客データの挿入
    conn.executemany(
        "INSERT INTO customers (id, age, gender, segment, registration_date, prefecture) VALUES (?, ?, ?, ?, ?, ?)",
        customers_data
    )
    
    print("アンケートデータを生成中...")
    # アンケートデータの生成（3000件）
    surveys_data = []
    survey_categories = ['サービス品質', '価格満足度', '配送速度', 'カスタマーサポート', '商品品質']
    comments = [
        '非常に満足しています',
        '期待通りでした',
        '改善の余地があります',
        'とても良いサービスです',
        '価格に見合った価値があります',
        '配送が早くて助かりました',
        'サポートの対応が丁寧でした',
        '商品の品質が高いです'
    ]
    
    for i in range(3000):
        respondent_id = random.randint(1, 1000)
        survey_date = start_date + timedelta(days=random.randint(0, 730))
        satisfaction = random.randint(1, 5)
        nps_score = random.randint(0, 10)
        category = random.choice(survey_categories)
        comment = random.choice(comments) if random.random() > 0.3 else None
        
        surveys_data.append((
            i + 1,
            respondent_id,
            survey_date.strftime('%Y-%m-%d'),
            satisfaction,
            nps_score,
            category,
            comment
        ))
    
    # アンケートデータの挿入
    conn.executemany(
        "INSERT INTO surveys (id, respondent_id, survey_date, satisfaction, nps_score, category, comment) VALUES (?, ?, ?, ?, ?, ?, ?)",
        surveys_data
    )
    
    print("データ生成完了！")

def verify_database(conn):
    """データベースの内容を確認"""
    print("\n=== データベース確認 ===")
    
    # 各テーブルのレコード数を確認
    tables = ['sales', 'customers', 'surveys']
    for table in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}テーブル: {count}件")
    
    # サンプルデータの表示
    print("\n=== 売上データサンプル（最新5件）===")
    sales_sample = conn.execute("""
        SELECT date, category, region, amount 
        FROM sales 
        ORDER BY date DESC 
        LIMIT 5
    """).fetchall()
    
    for row in sales_sample:
        print(f"日付: {row[0]}, カテゴリ: {row[1]}, 地域: {row[2]}, 金額: {row[3]:,.0f}円")
    
    print("\n=== カテゴリ別売上集計 ===")
    category_summary = conn.execute("""
        SELECT category, COUNT(*) as count, SUM(amount) as total
        FROM sales
        GROUP BY category
        ORDER BY total DESC
    """).fetchall()
    
    for row in category_summary:
        print(f"{row[0]}: {row[1]}件, 合計: {row[2]:,.0f}円")

def main():
    """メイン処理"""
    print("BIエージェント用データベースを初期化します...")
    
    try:
        # データベース作成
        conn = create_database()
        print("データベースとテーブルを作成しました")
        
        # サンプルデータ生成
        generate_sample_data(conn)
        
        # データ確認
        verify_database(conn)
        
        # コミットして接続を閉じる
        conn.commit()
        conn.close()
        
        print("\n[OK] データベース初期化が完了しました！")
        print("データベースファイル: database/bi_data.db")
        
    except Exception as e:
        print(f"[ERROR] エラーが発生しました: {e}")
        raise

if __name__ == "__main__":
    main()