"""
データプロファイラーエージェント
データセットの自動分析と特性把握を行う
"""

import os
import json
import numpy as np
import pandas as pd
import duckdb
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field, asdict
from datetime import datetime
from decimal import Decimal
from scipy import stats
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prompts.profiler_prompts import ProfilerPromptManager, DataTypePromptManager


@dataclass
class ColumnProfile:
    """カラムのプロファイル情報"""
    name: str
    data_type: str
    semantic_type: Optional[str] = None
    nullable: bool = True
    unique_count: int = 0
    null_count: int = 0
    null_percentage: float = 0.0
    sample_values: List[Any] = field(default_factory=list)
    statistics: Dict[str, Any] = field(default_factory=dict)
    distribution: Dict[str, Any] = field(default_factory=dict)
    quality_issues: List[str] = field(default_factory=list)


@dataclass
class TableProfile:
    """テーブルのプロファイル情報"""
    name: str
    row_count: int
    column_count: int
    columns: List[ColumnProfile]
    memory_usage: float = 0.0  # MB
    created_at: datetime = field(default_factory=datetime.now)
    quality_score: float = 100.0
    key_findings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class ProfileReport:
    """プロファイリングレポート"""
    table_profiles: List[TableProfile]
    cross_table_insights: List[Dict[str, Any]] = field(default_factory=list)
    overall_quality_score: float = 100.0
    executive_summary: str = ""
    technical_summary: str = ""
    generated_at: datetime = field(default_factory=datetime.now)


class DataProfiler:
    """データプロファイリングを実行するエージェント"""
    
    def __init__(self, db_path: str = "database/bi_data.db"):
        self.db_path = db_path
        self.prompt_manager = ProfilerPromptManager()
        self.type_prompt_manager = DataTypePromptManager()
        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.3
        )
    
    def profile_database(self, tables: Optional[List[str]] = None) -> ProfileReport:
        """データベース全体のプロファイリング"""
        conn = duckdb.connect(self.db_path, read_only=True)
        
        try:
            # テーブルリストの取得
            if tables is None:
                tables = self._get_all_tables(conn)
            
            # 各テーブルのプロファイリング
            table_profiles = []
            for table_name in tables:
                profile = self.profile_table(table_name, conn)
                table_profiles.append(profile)
            
            # クロステーブルインサイトの生成
            cross_insights = self._generate_cross_table_insights(table_profiles)
            
            # 全体的な品質スコアの計算
            overall_quality = np.mean([p.quality_score for p in table_profiles])
            
            # レポート生成
            report = ProfileReport(
                table_profiles=table_profiles,
                cross_table_insights=cross_insights,
                overall_quality_score=overall_quality
            )
            
            # サマリー生成
            report.executive_summary = self._generate_executive_summary(report)
            report.technical_summary = self._generate_technical_summary(report)
            
            return report
            
        finally:
            conn.close()
    
    def profile_table(self, table_name: str, conn: Optional[duckdb.DuckDBPyConnection] = None) -> TableProfile:
        """単一テーブルのプロファイリング"""
        close_conn = False
        if conn is None:
            conn = duckdb.connect(self.db_path, read_only=True)
            close_conn = True
        
        try:
            # 基本情報の取得
            row_count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            columns_info = conn.execute(f"DESCRIBE {table_name}").fetchall()
            
            # サンプルデータの取得
            sample_size = min(1000, row_count)
            sample_data = conn.execute(
                f"SELECT * FROM {table_name} LIMIT {sample_size}"
            ).fetchdf()
            
            # カラムプロファイルの生成
            column_profiles = []
            for col_info in columns_info:
                col_name = col_info[0]
                col_type = col_info[1]
                nullable = col_info[2]
                
                profile = self._profile_column(
                    col_name, col_type, nullable, 
                    sample_data[col_name] if col_name in sample_data.columns else None,
                    row_count, conn, table_name
                )
                column_profiles.append(profile)
            
            # メモリ使用量の推定
            memory_usage = sample_data.memory_usage(deep=True).sum() / 1024 / 1024 * (row_count / sample_size)
            
            # 品質スコアの計算
            quality_score = self._calculate_quality_score(column_profiles, row_count)
            
            # 主要な発見事項の生成
            key_findings = self._identify_key_findings(column_profiles, sample_data)
            
            # 推奨事項の生成
            recommendations = self._generate_recommendations(column_profiles, key_findings)
            
            return TableProfile(
                name=table_name,
                row_count=row_count,
                column_count=len(columns_info),
                columns=column_profiles,
                memory_usage=memory_usage,
                quality_score=quality_score,
                key_findings=key_findings,
                recommendations=recommendations
            )
            
        finally:
            if close_conn:
                conn.close()
    
    def _profile_column(self, col_name: str, col_type: str, nullable: bool,
                       series: Optional[pd.Series], total_rows: int,
                       conn: duckdb.DuckDBPyConnection, table_name: str) -> ColumnProfile:
        """カラムの詳細プロファイリング"""
        profile = ColumnProfile(name=col_name, data_type=col_type, nullable=nullable)
        
        if series is None:
            return profile
        
        # 基本統計
        profile.null_count = series.isna().sum()
        profile.null_percentage = (profile.null_count / len(series)) * 100
        profile.unique_count = series.nunique()
        
        # サンプル値
        non_null_series = series.dropna()
        if len(non_null_series) > 0:
            profile.sample_values = non_null_series.sample(min(10, len(non_null_series))).tolist()
        
        # データ型に応じた統計情報
        if pd.api.types.is_numeric_dtype(series):
            profile.statistics = self._calculate_numeric_statistics(series)
            profile.distribution = self._analyze_distribution(series)
        elif pd.api.types.is_datetime64_dtype(series):
            profile.statistics = self._calculate_temporal_statistics(series)
        else:
            profile.statistics = self._calculate_categorical_statistics(series)
        
        # セマンティック型の推定
        profile.semantic_type = self._infer_semantic_type(col_name, series, profile.statistics)
        
        # 品質問題の検出
        profile.quality_issues = self._detect_quality_issues(profile, series)
        
        return profile
    
    def _calculate_numeric_statistics(self, series: pd.Series) -> Dict[str, Any]:
        """数値統計の計算"""
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return {}
        
        # Decimalをfloatに変換
        if clean_series.dtype == object:
            try:
                clean_series = clean_series.apply(lambda x: float(x) if isinstance(x, Decimal) else x)
            except:
                pass
        
        stats = {
            'mean': float(clean_series.mean()),
            'median': float(clean_series.median()),
            'std': float(clean_series.std()),
            'min': float(clean_series.min()),
            'max': float(clean_series.max()),
            'q1': float(clean_series.quantile(0.25)),
            'q3': float(clean_series.quantile(0.75)),
            'iqr': float(clean_series.quantile(0.75) - clean_series.quantile(0.25)),
            'skewness': float(clean_series.skew()),
            'kurtosis': float(clean_series.kurtosis())
        }
        
        # 外れ値の検出
        q1, q3 = stats['q1'], stats['q3']
        iqr = stats['iqr']
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        outliers = clean_series[(clean_series < lower_bound) | (clean_series > upper_bound)]
        stats['outlier_count'] = len(outliers)
        stats['outlier_percentage'] = (len(outliers) / len(clean_series)) * 100
        
        return stats
    
    def _calculate_temporal_statistics(self, series: pd.Series) -> Dict[str, Any]:
        """時系列統計の計算"""
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return {}
        
        return {
            'min_date': clean_series.min().isoformat(),
            'max_date': clean_series.max().isoformat(),
            'date_range_days': (clean_series.max() - clean_series.min()).days,
            'unique_dates': clean_series.nunique(),
            'most_common_date': clean_series.mode()[0].isoformat() if len(clean_series.mode()) > 0 else None,
            'gaps': self._detect_temporal_gaps(clean_series)
        }
    
    def _calculate_categorical_statistics(self, series: pd.Series) -> Dict[str, Any]:
        """カテゴリカル統計の計算"""
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return {}
        
        value_counts = clean_series.value_counts()
        
        return {
            'unique_values': len(value_counts),
            'mode': value_counts.index[0] if len(value_counts) > 0 else None,
            'mode_frequency': int(value_counts.iloc[0]) if len(value_counts) > 0 else 0,
            'mode_percentage': (value_counts.iloc[0] / len(clean_series) * 100) if len(value_counts) > 0 else 0,
            'top_10_values': value_counts.head(10).to_dict(),
            'rare_values_count': len(value_counts[value_counts == 1])
        }
    
    def _analyze_distribution(self, series: pd.Series) -> Dict[str, Any]:
        """分布の分析"""
        clean_series = series.dropna()
        if len(clean_series) < 10:
            return {'type': 'insufficient_data'}
        
        # 正規性検定
        if len(clean_series) > 5000:
            sample = clean_series.sample(5000)
        else:
            sample = clean_series
        
        # Decimalをfloatに変換
        if sample.dtype == object:
            try:
                sample = sample.apply(lambda x: float(x) if isinstance(x, Decimal) else x)
            except:
                return {'type': 'unknown'}
        
        _, p_value = stats.normaltest(sample)
        
        distribution_info = {
            'is_normal': p_value > 0.05,
            'normality_p_value': float(p_value),
            'histogram': np.histogram(sample, bins=20)[0].tolist()
        }
        
        # 分布タイプの推定
        skewness = float(sample.skew())
        if abs(skewness) < 0.5:
            distribution_info['type'] = 'symmetric'
        elif skewness > 0.5:
            distribution_info['type'] = 'right_skewed'
        else:
            distribution_info['type'] = 'left_skewed'
        
        return distribution_info
    
    def _detect_temporal_gaps(self, series: pd.Series) -> List[Dict[str, Any]]:
        """時系列データのギャップ検出"""
        sorted_dates = series.sort_values()
        gaps = []
        
        for i in range(1, len(sorted_dates)):
            diff = (sorted_dates.iloc[i] - sorted_dates.iloc[i-1]).days
            if diff > 1:
                gaps.append({
                    'start': sorted_dates.iloc[i-1].isoformat(),
                    'end': sorted_dates.iloc[i].isoformat(),
                    'gap_days': diff
                })
        
        return gaps[:10]  # 上位10個のギャップ
    
    def _infer_semantic_type(self, col_name: str, series: pd.Series, 
                            statistics: Dict[str, Any]) -> Optional[str]:
        """セマンティック型の推論"""
        col_lower = col_name.lower()
        
        # カラム名から推測
        if any(keyword in col_lower for keyword in ['amount', 'price', 'cost', 'revenue', 'sales']):
            return 'monetary'
        elif any(keyword in col_lower for keyword in ['percent', 'rate', 'ratio']):
            return 'percentage'
        elif any(keyword in col_lower for keyword in ['count', 'quantity', 'number']):
            return 'count'
        elif any(keyword in col_lower for keyword in ['score', 'rating']):
            return 'score'
        elif any(keyword in col_lower for keyword in ['age']):
            return 'age'
        elif any(keyword in col_lower for keyword in ['date', 'time', 'timestamp']):
            return 'temporal'
        elif any(keyword in col_lower for keyword in ['id', 'code', 'key']):
            return 'identifier'
        elif any(keyword in col_lower for keyword in ['name', 'title']):
            return 'name'
        elif any(keyword in col_lower for keyword in ['category', 'type', 'class', 'segment']):
            return 'category'
        elif any(keyword in col_lower for keyword in ['status', 'state']):
            return 'status'
        
        # データの特性から推測
        if pd.api.types.is_numeric_dtype(series):
            clean_series = series.dropna()
            if len(clean_series) > 0:
                if all(clean_series >= 0) and all(clean_series <= 100):
                    return 'percentage'
                elif all(clean_series == clean_series.astype(int)):
                    return 'count'
        
        return None
    
    def _detect_quality_issues(self, profile: ColumnProfile, series: pd.Series) -> List[str]:
        """品質問題の検出"""
        issues = []
        
        # NULL値の問題
        if profile.null_percentage > 50:
            issues.append(f"高いNULL値率: {profile.null_percentage:.1f}%")
        elif profile.null_percentage > 20:
            issues.append(f"中程度のNULL値率: {profile.null_percentage:.1f}%")
        
        # ユニーク値の問題
        if profile.unique_count == 1:
            issues.append("単一値のみ（分析価値なし）")
        elif profile.unique_count == len(series):
            issues.append("全て異なる値（識別子の可能性）")
        
        # 外れ値の問題
        if 'outlier_percentage' in profile.statistics and profile.statistics['outlier_percentage'] > 5:
            issues.append(f"外れ値が多い: {profile.statistics['outlier_percentage']:.1f}%")
        
        # データ型の問題
        if pd.api.types.is_object_dtype(series):
            try:
                pd.to_numeric(series.dropna())
                issues.append("数値として保存可能な文字列型")
            except:
                pass
        
        return issues
    
    def _calculate_quality_score(self, columns: List[ColumnProfile], row_count: int) -> float:
        """品質スコアの計算"""
        if not columns or row_count == 0:
            return 0.0
        
        scores = []
        
        for col in columns:
            col_score = 100.0
            
            # NULL値によるペナルティ
            col_score -= min(col.null_percentage * 0.5, 30)
            
            # 品質問題によるペナルティ
            col_score -= len(col.quality_issues) * 5
            
            # データの有用性ボーナス
            if 1 < col.unique_count < row_count:
                col_score += 5
            
            scores.append(max(0, min(100, col_score)))
        
        return np.mean(scores)
    
    def _identify_key_findings(self, columns: List[ColumnProfile], 
                              sample_data: pd.DataFrame) -> List[str]:
        """主要な発見事項の識別"""
        findings = []
        
        # 高NULL率のカラム
        high_null_cols = [c.name for c in columns if c.null_percentage > 30]
        if high_null_cols:
            findings.append(f"高NULL率カラム: {', '.join(high_null_cols[:3])}")
        
        # 外れ値の多いカラム
        outlier_cols = [
            c.name for c in columns 
            if 'outlier_percentage' in c.statistics and c.statistics['outlier_percentage'] > 5
        ]
        if outlier_cols:
            findings.append(f"外れ値の多いカラム: {', '.join(outlier_cols[:3])}")
        
        # 相関の強いペア
        numeric_cols = sample_data.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 1:
            corr_matrix = sample_data[numeric_cols].corr()
            high_corr = []
            for i in range(len(corr_matrix)):
                for j in range(i+1, len(corr_matrix)):
                    if abs(corr_matrix.iloc[i, j]) > 0.8:
                        high_corr.append(f"{corr_matrix.index[i]}-{corr_matrix.columns[j]}")
            if high_corr:
                findings.append(f"強い相関: {', '.join(high_corr[:2])}")
        
        # データの偏り
        skewed_cols = [
            c.name for c in columns
            if 'skewness' in c.statistics and abs(c.statistics['skewness']) > 2
        ]
        if skewed_cols:
            findings.append(f"偏りの大きいカラム: {', '.join(skewed_cols[:3])}")
        
        return findings
    
    def _generate_recommendations(self, columns: List[ColumnProfile], 
                                 findings: List[str]) -> List[str]:
        """推奨事項の生成"""
        recommendations = []
        
        # NULL値処理の推奨
        high_null = [c for c in columns if c.null_percentage > 30]
        if high_null:
            recommendations.append("高NULL率カラムの削除または補完を検討")
        
        # 外れ値処理の推奨
        outlier_cols = [
            c for c in columns
            if 'outlier_percentage' in c.statistics and c.statistics['outlier_percentage'] > 5
        ]
        if outlier_cols:
            recommendations.append("外れ値の処理（キャッピングまたは除外）を検討")
        
        # データ型最適化の推奨
        type_issues = [c for c in columns if "数値として保存可能" in ' '.join(c.quality_issues)]
        if type_issues:
            recommendations.append("文字列型の数値カラムを適切な型に変換")
        
        # 正規化の推奨
        skewed = [
            c for c in columns
            if 'skewness' in c.statistics and abs(c.statistics['skewness']) > 2
        ]
        if skewed:
            recommendations.append("歪んだ分布のカラムに対数変換等の正規化を検討")
        
        return recommendations
    
    def _get_all_tables(self, conn: duckdb.DuckDBPyConnection) -> List[str]:
        """全テーブル名の取得"""
        tables = conn.execute("SHOW TABLES").fetchall()
        return [table[0] for table in tables]
    
    def _generate_cross_table_insights(self, profiles: List[TableProfile]) -> List[Dict[str, Any]]:
        """クロステーブルインサイトの生成"""
        insights = []
        
        # 共通カラムの検出
        if len(profiles) > 1:
            all_columns = {}
            for profile in profiles:
                for col in profile.columns:
                    if col.name not in all_columns:
                        all_columns[col.name] = []
                    all_columns[col.name].append(profile.name)
            
            common_columns = {k: v for k, v in all_columns.items() if len(v) > 1}
            if common_columns:
                insights.append({
                    'type': 'common_columns',
                    'description': '複数テーブルに存在するカラム',
                    'details': common_columns
                })
        
        # データ品質の比較
        quality_comparison = {
            p.name: {
                'quality_score': p.quality_score,
                'row_count': p.row_count,
                'null_percentage': np.mean([c.null_percentage for c in p.columns])
            }
            for p in profiles
        }
        insights.append({
            'type': 'quality_comparison',
            'description': 'テーブル間の品質比較',
            'details': quality_comparison
        })
        
        return insights
    
    def _generate_executive_summary(self, report: ProfileReport) -> str:
        """エグゼクティブサマリーの生成"""
        prompt = self.prompt_manager.get_prompt(
            'executive_report',
            dataset_name=', '.join([p.name for p in report.table_profiles]),
            analysis_date=report.generated_at.strftime('%Y-%m-%d %H:%M'),
            key_metrics={
                'total_tables': len(report.table_profiles),
                'total_rows': sum(p.row_count for p in report.table_profiles),
                'overall_quality': f"{report.overall_quality_score:.1f}%"
            },
            quality_scores={p.name: f"{p.quality_score:.1f}%" for p in report.table_profiles}
        )
        
        messages = [
            SystemMessage(content="あなたはデータ分析の専門家です。"),
            HumanMessage(content=prompt)
        ]
        
        response = self.llm.invoke(messages)
        return response.content
    
    def _generate_technical_summary(self, report: ProfileReport) -> str:
        """技術サマリーの生成"""
        dataset_details = []
        for profile in report.table_profiles:
            dataset_details.append({
                'table': profile.name,
                'rows': profile.row_count,
                'columns': profile.column_count,
                'memory_mb': f"{profile.memory_usage:.2f}"
            })
        
        statistical_summary = []
        for profile in report.table_profiles:
            for col in profile.columns:
                if col.statistics:
                    statistical_summary.append({
                        'table': profile.name,
                        'column': col.name,
                        'type': col.semantic_type or col.data_type,
                        'null_rate': f"{col.null_percentage:.1f}%",
                        'unique_values': col.unique_count
                    })
        
        quality_details = {
            'overall_score': f"{report.overall_quality_score:.1f}%",
            'issues_found': sum(len(col.quality_issues) for p in report.table_profiles for col in p.columns),
            'recommendations': sum(len(p.recommendations) for p in report.table_profiles)
        }
        
        prompt = self.prompt_manager.get_prompt(
            'technical_report',
            dataset_details=json.dumps(dataset_details, indent=2),
            statistical_summary=json.dumps(statistical_summary[:10], indent=2),  # 最初の10個
            quality_details=json.dumps(quality_details, indent=2)
        )
        
        messages = [
            SystemMessage(content="あなたはデータエンジニアリングの専門家です。"),
            HumanMessage(content=prompt)
        ]
        
        response = self.llm.invoke(messages)
        return response.content
    
    def export_report(self, report: ProfileReport, format: str = 'json') -> str:
        """レポートのエクスポート"""
        if format == 'json':
            # DataclassをJSONシリアライズ可能な形式に変換
            def convert_to_dict(obj):
                if hasattr(obj, '__dataclass_fields__'):
                    return {k: convert_to_dict(v) for k, v in asdict(obj).items()}
                elif isinstance(obj, datetime):
                    return obj.isoformat()
                elif isinstance(obj, list):
                    return [convert_to_dict(item) for item in obj]
                elif isinstance(obj, dict):
                    return {k: convert_to_dict(v) for k, v in obj.items()}
                else:
                    return obj
            
            report_dict = convert_to_dict(report)
            return json.dumps(report_dict, indent=2, ensure_ascii=False)
        
        elif format == 'markdown':
            md = f"# データプロファイリングレポート\n\n"
            md += f"生成日時: {report.generated_at.strftime('%Y-%m-%d %H:%M')}\n\n"
            
            md += "## エグゼクティブサマリー\n\n"
            md += report.executive_summary + "\n\n"
            
            md += "## 技術サマリー\n\n"
            md += report.technical_summary + "\n\n"
            
            md += "## テーブル詳細\n\n"
            for profile in report.table_profiles:
                md += f"### {profile.name}\n"
                md += f"- レコード数: {profile.row_count:,}\n"
                md += f"- カラム数: {profile.column_count}\n"
                md += f"- 品質スコア: {profile.quality_score:.1f}%\n"
                md += f"- メモリ使用量: {profile.memory_usage:.2f} MB\n\n"
                
                if profile.key_findings:
                    md += "**主要な発見:**\n"
                    for finding in profile.key_findings:
                        md += f"- {finding}\n"
                    md += "\n"
                
                if profile.recommendations:
                    md += "**推奨事項:**\n"
                    for rec in profile.recommendations:
                        md += f"- {rec}\n"
                    md += "\n"
            
            return md
        
        else:
            raise ValueError(f"Unsupported format: {format}")


if __name__ == "__main__":
    # テスト実行
    profiler = DataProfiler()
    report = profiler.profile_database()
    
    print("=== プロファイリング完了 ===")
    print(f"テーブル数: {len(report.table_profiles)}")
    print(f"全体品質スコア: {report.overall_quality_score:.1f}%")
    
    # レポートをファイルに保存
    with open("profile_report.json", "w", encoding="utf-8") as f:
        f.write(profiler.export_report(report, format='json'))
    
    with open("profile_report.md", "w", encoding="utf-8") as f:
        f.write(profiler.export_report(report, format='markdown'))
    
    print("レポートを profile_report.json と profile_report.md に保存しました")