"""
インサイト生成エージェント
分析結果から有意義なインサイトを生成
"""

import os
import json
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from scipy import stats
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prompts.insight_prompts import InsightPromptManager, InsightQualityPromptManager


class InsightType(Enum):
    """インサイトタイプ"""
    TREND = "trend"
    ANOMALY = "anomaly"
    CORRELATION = "correlation"
    COMPARISON = "comparison"
    DISTRIBUTION = "distribution"
    SEGMENT = "segment"
    PREDICTION = "prediction"


class InsightPriority(Enum):
    """インサイト優先度"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class Insight:
    """個別のインサイト"""
    insight_id: str
    type: InsightType
    title: str
    description: str
    supporting_data: Dict[str, Any]
    confidence: float  # 0.0-1.0
    priority: InsightPriority
    business_impact: str
    recommended_actions: List[str]
    visualization_suggestion: Optional[Dict[str, Any]] = None
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class InsightReport:
    """インサイトレポート"""
    report_id: str
    analysis_context: Dict[str, Any]
    insights: List[Insight]
    executive_summary: str
    key_findings: List[str]
    recommendations: List[Dict[str, Any]]
    generated_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


class InsightGenerator:
    """インサイトを生成するエージェント"""
    
    def __init__(self):
        self.prompt_manager = InsightPromptManager()
        self.quality_prompt_manager = InsightQualityPromptManager()
        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.5  # インサイト生成は創造性も必要
        )
        self.insight_counter = 0
    
    def generate_insights(self, 
                         data: pd.DataFrame,
                         analysis_results: Dict[str, Any],
                         context: Dict[str, Any]) -> InsightReport:
        """インサイトの生成"""
        
        report_id = f"insight_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        insights = []
        
        # 各種インサイトの生成
        
        # トレンド分析
        if self._has_temporal_data(data):
            trend_insights = self._generate_trend_insights(data, analysis_results)
            insights.extend(trend_insights)
        
        # 異常検出
        anomaly_insights = self._generate_anomaly_insights(data, analysis_results)
        insights.extend(anomaly_insights)
        
        # 相関分析
        if self._has_numeric_data(data):
            correlation_insights = self._generate_correlation_insights(data)
            insights.extend(correlation_insights)
        
        # セグメント分析
        if self._has_categorical_data(data):
            segment_insights = self._generate_segment_insights(data, analysis_results)
            insights.extend(segment_insights)
        
        # LLMによる高度なインサイト生成
        llm_insights = self._generate_llm_insights(data, analysis_results, context)
        insights.extend(llm_insights)
        
        # インサイトの優先順位付け
        insights = self._prioritize_insights(insights, context)
        
        # エグゼクティブサマリーの生成
        executive_summary = self._generate_executive_summary(insights, context)
        
        # 主要な発見事項の抽出
        key_findings = self._extract_key_findings(insights)
        
        # 推奨事項の集約
        recommendations = self._aggregate_recommendations(insights)
        
        return InsightReport(
            report_id=report_id,
            analysis_context=context,
            insights=insights,
            executive_summary=executive_summary,
            key_findings=key_findings,
            recommendations=recommendations,
            metadata={
                'data_shape': data.shape,
                'analysis_type': analysis_results.get('type', 'general'),
                'confidence_avg': np.mean([i.confidence for i in insights]) if insights else 0
            }
        )
    
    def _has_temporal_data(self, data: pd.DataFrame) -> bool:
        """時系列データの存在確認"""
        for col in data.columns:
            if pd.api.types.is_datetime64_any_dtype(data[col]):
                return True
            if col.lower() in ['date', 'time', 'timestamp', 'month', 'year']:
                return True
        return False
    
    def _has_numeric_data(self, data: pd.DataFrame) -> bool:
        """数値データの存在確認"""
        return len(data.select_dtypes(include=[np.number]).columns) > 0
    
    def _has_categorical_data(self, data: pd.DataFrame) -> bool:
        """カテゴリデータの存在確認"""
        for col in data.columns:
            if data[col].dtype == 'object' or data[col].dtype.name == 'category':
                if data[col].nunique() < len(data) * 0.5:  # ユニーク値が50%未満
                    return True
        return False
    
    def _generate_trend_insights(self, data: pd.DataFrame, analysis_results: Dict[str, Any]) -> List[Insight]:
        """トレンドインサイトの生成"""
        insights = []
        
        # 時系列カラムの特定
        date_cols = []
        for col in data.columns:
            if pd.api.types.is_datetime64_any_dtype(data[col]):
                date_cols.append(col)
        
        if not date_cols:
            return insights
        
        date_col = date_cols[0]
        
        # 数値カラムごとにトレンド分析
        for col in data.select_dtypes(include=[np.number]).columns:
            # 時系列でソート
            sorted_data = data.sort_values(date_col)
            
            # トレンドの計算（線形回帰）
            x = np.arange(len(sorted_data))
            y = sorted_data[col].fillna(sorted_data[col].mean()).values
            
            if len(x) > 2:
                slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
                
                # トレンドの判定
                if abs(r_value) > 0.7 and p_value < 0.05:
                    if slope > 0:
                        trend_direction = "上昇"
                        trend_type = "positive"
                    else:
                        trend_direction = "下降"
                        trend_type = "negative"
                    
                    # 変化率の計算
                    change_rate = (y[-1] - y[0]) / y[0] * 100 if y[0] != 0 else 0
                    
                    insight = Insight(
                        insight_id=f"trend_{self.insight_counter}",
                        type=InsightType.TREND,
                        title=f"{col}の{trend_direction}トレンド",
                        description=f"{col}は明確な{trend_direction}トレンドを示しています（{change_rate:.1f}%の変化）",
                        supporting_data={
                            'column': col,
                            'slope': float(slope),
                            'r_squared': float(r_value**2),
                            'p_value': float(p_value),
                            'change_rate': float(change_rate),
                            'trend_type': trend_type
                        },
                        confidence=abs(r_value),
                        priority=InsightPriority.HIGH if abs(change_rate) > 20 else InsightPriority.MEDIUM,
                        business_impact=self._assess_trend_impact(col, change_rate),
                        recommended_actions=self._generate_trend_actions(col, trend_type, change_rate),
                        visualization_suggestion={
                            'chart_type': 'line',
                            'x': date_col,
                            'y': col,
                            'trend_line': True
                        }
                    )
                    insights.append(insight)
                    self.insight_counter += 1
        
        return insights
    
    def _generate_anomaly_insights(self, data: pd.DataFrame, analysis_results: Dict[str, Any]) -> List[Insight]:
        """異常値インサイトの生成"""
        insights = []
        
        for col in data.select_dtypes(include=[np.number]).columns:
            clean_data = data[col].dropna()
            
            if len(clean_data) < 10:
                continue
            
            # IQR法による外れ値検出
            Q1 = clean_data.quantile(0.25)
            Q3 = clean_data.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = clean_data[(clean_data < lower_bound) | (clean_data > upper_bound)]
            outlier_percentage = len(outliers) / len(clean_data) * 100
            
            if outlier_percentage > 1:  # 1%以上が外れ値
                insight = Insight(
                    insight_id=f"anomaly_{self.insight_counter}",
                    type=InsightType.ANOMALY,
                    title=f"{col}に異常値を検出",
                    description=f"{col}の{outlier_percentage:.1f}%が通常範囲外の値です",
                    supporting_data={
                        'column': col,
                        'outlier_count': len(outliers),
                        'outlier_percentage': float(outlier_percentage),
                        'lower_bound': float(lower_bound),
                        'upper_bound': float(upper_bound),
                        'outlier_values': outliers.head(10).tolist()
                    },
                    confidence=0.8,
                    priority=InsightPriority.HIGH if outlier_percentage > 5 else InsightPriority.MEDIUM,
                    business_impact=f"データ品質の問題または特殊なケースの可能性",
                    recommended_actions=[
                        "異常値の原因調査",
                        "データクレンジングの検討",
                        "ビジネスプロセスの確認"
                    ],
                    visualization_suggestion={
                        'chart_type': 'box',
                        'y': col
                    }
                )
                insights.append(insight)
                self.insight_counter += 1
        
        return insights
    
    def _generate_correlation_insights(self, data: pd.DataFrame) -> List[Insight]:
        """相関インサイトの生成"""
        insights = []
        
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) < 2:
            return insights
        
        corr_matrix = data[numeric_cols].corr()
        
        # 高相関ペアの検出
        for i in range(len(corr_matrix)):
            for j in range(i+1, len(corr_matrix)):
                corr_value = corr_matrix.iloc[i, j]
                
                if abs(corr_value) > 0.7:  # 強い相関
                    col1 = corr_matrix.index[i]
                    col2 = corr_matrix.columns[j]
                    
                    if corr_value > 0:
                        relationship = "正の相関"
                        relationship_type = "positive"
                    else:
                        relationship = "負の相関"
                        relationship_type = "negative"
                    
                    insight = Insight(
                        insight_id=f"correlation_{self.insight_counter}",
                        type=InsightType.CORRELATION,
                        title=f"{col1}と{col2}に強い{relationship}",
                        description=f"{col1}と{col2}の間に強い{relationship}があります（r={corr_value:.2f}）",
                        supporting_data={
                            'column1': col1,
                            'column2': col2,
                            'correlation': float(corr_value),
                            'relationship_type': relationship_type
                        },
                        confidence=abs(corr_value),
                        priority=InsightPriority.MEDIUM,
                        business_impact=self._assess_correlation_impact(col1, col2, corr_value),
                        recommended_actions=self._generate_correlation_actions(col1, col2, relationship_type),
                        visualization_suggestion={
                            'chart_type': 'scatter',
                            'x': col1,
                            'y': col2,
                            'regression_line': True
                        }
                    )
                    insights.append(insight)
                    self.insight_counter += 1
        
        return insights
    
    def _generate_segment_insights(self, data: pd.DataFrame, analysis_results: Dict[str, Any]) -> List[Insight]:
        """セグメントインサイトの生成"""
        insights = []
        
        # カテゴリカラムの特定
        cat_cols = []
        for col in data.columns:
            if data[col].dtype == 'object' or data[col].dtype.name == 'category':
                if data[col].nunique() < 20:  # カテゴリ数が適度
                    cat_cols.append(col)
        
        if not cat_cols:
            return insights
        
        # 数値カラムとの組み合わせで分析
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        
        for cat_col in cat_cols[:2]:  # 上位2つのカテゴリカラム
            for num_col in numeric_cols[:2]:  # 上位2つの数値カラム
                # セグメント別集計
                segment_stats = data.groupby(cat_col)[num_col].agg(['mean', 'sum', 'count']).reset_index()
                
                if len(segment_stats) > 1:
                    # 最高と最低のセグメントを特定
                    max_segment = segment_stats.loc[segment_stats['mean'].idxmax()]
                    min_segment = segment_stats.loc[segment_stats['mean'].idxmin()]
                    
                    diff_percentage = ((max_segment['mean'] - min_segment['mean']) / min_segment['mean'] * 100) if min_segment['mean'] != 0 else 0
                    
                    if abs(diff_percentage) > 20:  # 20%以上の差
                        insight = Insight(
                            insight_id=f"segment_{self.insight_counter}",
                            type=InsightType.SEGMENT,
                            title=f"{cat_col}によるパフォーマンス差",
                            description=f"{max_segment[cat_col]}が最高パフォーマンス（{min_segment[cat_col]}より{abs(diff_percentage):.1f}%高い）",
                            supporting_data={
                                'category_column': cat_col,
                                'metric_column': num_col,
                                'top_segment': max_segment.to_dict(),
                                'bottom_segment': min_segment.to_dict(),
                                'difference_percentage': float(diff_percentage)
                            },
                            confidence=0.85,
                            priority=InsightPriority.HIGH,
                            business_impact=f"セグメント間で大きなパフォーマンス差",
                            recommended_actions=[
                                f"{max_segment[cat_col]}のベストプラクティスを分析",
                                f"{min_segment[cat_col]}の改善施策を検討",
                                "リソース配分の最適化"
                            ],
                            visualization_suggestion={
                                'chart_type': 'bar',
                                'x': cat_col,
                                'y': num_col,
                                'aggregate': 'mean'
                            }
                        )
                        insights.append(insight)
                        self.insight_counter += 1
        
        return insights
    
    def _generate_llm_insights(self, data: pd.DataFrame, analysis_results: Dict[str, Any], context: Dict[str, Any]) -> List[Insight]:
        """LLMによる高度なインサイト生成"""
        insights = []
        
        # データサマリーの準備
        data_summary = {
            'shape': data.shape,
            'columns': list(data.columns),
            'dtypes': data.dtypes.to_dict(),
            'describe': data.describe().to_dict() if self._has_numeric_data(data) else {},
            'sample': data.head(10).to_dict()
        }
        
        # プロンプトの生成
        prompt = self.prompt_manager.get_prompt(
            'generate_insights',
            analysis_results=json.dumps(analysis_results, ensure_ascii=False, default=str),
            data_context=json.dumps(data_summary, ensure_ascii=False, default=str),
            business_goals=json.dumps(context.get('business_goals', {}), ensure_ascii=False)
        )
        
        messages = [
            SystemMessage(content="あなたはデータ分析の専門家です。"),
            HumanMessage(content=prompt)
        ]
        
        try:
            response = self.llm.invoke(messages)
            llm_insights = self._parse_llm_insights(response.content)
            
            for llm_insight in llm_insights:
                insight = Insight(
                    insight_id=f"llm_{self.insight_counter}",
                    type=InsightType.PREDICTION,  # LLM生成は予測的インサイトとして分類
                    title=llm_insight.get('title', 'AIによる発見'),
                    description=llm_insight.get('description', ''),
                    supporting_data=llm_insight.get('supporting_data', {}),
                    confidence=llm_insight.get('confidence', 0.7),
                    priority=self._map_priority(llm_insight.get('priority', 'medium')),
                    business_impact=llm_insight.get('business_impact', ''),
                    recommended_actions=llm_insight.get('recommended_actions', [])
                )
                insights.append(insight)
                self.insight_counter += 1
        except Exception as e:
            print(f"LLMインサイト生成エラー: {e}")
        
        return insights
    
    def _parse_llm_insights(self, response: str) -> List[Dict[str, Any]]:
        """LLMレスポンスの解析"""
        try:
            # JSON部分を抽出
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]
            
            result = json.loads(response)
            
            if isinstance(result, list):
                return result
            elif isinstance(result, dict) and 'insights' in result:
                return result['insights']
            else:
                return []
        except:
            return []
    
    def _prioritize_insights(self, insights: List[Insight], context: Dict[str, Any]) -> List[Insight]:
        """インサイトの優先順位付け"""
        # ビジネス目標との関連性でスコアリング
        business_goals = context.get('business_goals', [])
        
        for insight in insights:
            score = 0
            
            # 信頼度によるスコア
            score += insight.confidence * 30
            
            # 優先度によるスコア
            priority_scores = {
                InsightPriority.CRITICAL: 40,
                InsightPriority.HIGH: 30,
                InsightPriority.MEDIUM: 20,
                InsightPriority.LOW: 10
            }
            score += priority_scores.get(insight.priority, 0)
            
            # ビジネス目標との関連性
            for goal in business_goals:
                if goal.lower() in insight.description.lower():
                    score += 10
            
            # アクションの具体性
            if len(insight.recommended_actions) > 0:
                score += 10
            
            # スコアを保存
            insight.supporting_data['priority_score'] = score
        
        # スコアでソート
        insights.sort(key=lambda x: x.supporting_data.get('priority_score', 0), reverse=True)
        
        return insights
    
    def _generate_executive_summary(self, insights: List[Insight], context: Dict[str, Any]) -> str:
        """エグゼクティブサマリーの生成"""
        if not insights:
            return "分析からは特筆すべきインサイトは発見されませんでした。"
        
        # 上位3つのインサイトをサマリー化
        top_insights = insights[:3]
        
        summary_parts = []
        summary_parts.append(f"分析から{len(insights)}個の重要なインサイトが発見されました。")
        
        for insight in top_insights:
            summary_parts.append(f"特に、{insight.description}")
        
        if insights[0].recommended_actions:
            summary_parts.append(f"最優先で{insights[0].recommended_actions[0]}することを推奨します。")
        
        return " ".join(summary_parts)
    
    def _extract_key_findings(self, insights: List[Insight]) -> List[str]:
        """主要な発見事項の抽出"""
        key_findings = []
        
        # タイプ別に最も重要なインサイトを抽出
        for insight_type in InsightType:
            type_insights = [i for i in insights if i.type == insight_type]
            if type_insights:
                top_insight = type_insights[0]
                key_findings.append(top_insight.title)
        
        return key_findings[:5]  # 上位5つまで
    
    def _aggregate_recommendations(self, insights: List[Insight]) -> List[Dict[str, Any]]:
        """推奨事項の集約"""
        recommendation_map = {}
        
        for insight in insights:
            for action in insight.recommended_actions:
                if action not in recommendation_map:
                    recommendation_map[action] = {
                        'action': action,
                        'supporting_insights': [],
                        'total_confidence': 0,
                        'priority': InsightPriority.LOW
                    }
                
                recommendation_map[action]['supporting_insights'].append(insight.insight_id)
                recommendation_map[action]['total_confidence'] += insight.confidence
                
                # 最高優先度を採用
                if insight.priority.value < recommendation_map[action]['priority'].value:
                    recommendation_map[action]['priority'] = insight.priority
        
        # 信頼度でソート
        recommendations = list(recommendation_map.values())
        recommendations.sort(key=lambda x: x['total_confidence'], reverse=True)
        
        return recommendations[:10]  # 上位10個
    
    def _assess_trend_impact(self, column: str, change_rate: float) -> str:
        """トレンドの影響評価"""
        if abs(change_rate) > 50:
            return "非常に大きな変化があり、戦略的対応が必要"
        elif abs(change_rate) > 20:
            return "顕著な変化があり、注意深い監視が必要"
        else:
            return "緩やかな変化で、継続的な観察を推奨"
    
    def _generate_trend_actions(self, column: str, trend_type: str, change_rate: float) -> List[str]:
        """トレンドに対するアクション生成"""
        actions = []
        
        if trend_type == "positive" and change_rate > 20:
            actions.append("成長要因の分析と強化")
            actions.append("リソースの追加投入を検討")
        elif trend_type == "negative" and change_rate < -20:
            actions.append("下降要因の特定と対策")
            actions.append("改善施策の早急な実施")
        
        actions.append("詳細な要因分析の実施")
        actions.append("将来予測モデルの構築")
        
        return actions
    
    def _assess_correlation_impact(self, col1: str, col2: str, correlation: float) -> str:
        """相関の影響評価"""
        if abs(correlation) > 0.9:
            return f"{col1}と{col2}は非常に強く関連しており、一方の改善が他方に大きく影響"
        elif abs(correlation) > 0.7:
            return f"{col1}と{col2}は関連しており、統合的な管理が有効"
        else:
            return f"{col1}と{col2}に関連性があり、考慮が必要"
    
    def _generate_correlation_actions(self, col1: str, col2: str, relationship_type: str) -> List[str]:
        """相関に対するアクション生成"""
        actions = []
        
        if relationship_type == "positive":
            actions.append(f"{col1}の改善による{col2}への相乗効果を活用")
        else:
            actions.append(f"{col1}と{col2}のバランス最適化")
        
        actions.append("因果関係の詳細分析")
        actions.append("予測モデルへの組み込み")
        
        return actions
    
    def _map_priority(self, priority_str: str) -> InsightPriority:
        """文字列を優先度にマッピング"""
        mapping = {
            'critical': InsightPriority.CRITICAL,
            'high': InsightPriority.HIGH,
            'medium': InsightPriority.MEDIUM,
            'low': InsightPriority.LOW
        }
        return mapping.get(priority_str.lower(), InsightPriority.MEDIUM)
    
    def export_report(self, report: InsightReport, format: str = 'json') -> str:
        """レポートのエクスポート"""
        if format == 'json':
            report_dict = {
                'report_id': report.report_id,
                'generated_at': report.generated_at.isoformat(),
                'executive_summary': report.executive_summary,
                'key_findings': report.key_findings,
                'insights': [
                    {
                        'insight_id': i.insight_id,
                        'type': i.type.value,
                        'title': i.title,
                        'description': i.description,
                        'confidence': i.confidence,
                        'priority': i.priority.value,
                        'business_impact': i.business_impact,
                        'recommended_actions': i.recommended_actions,
                        'supporting_data': i.supporting_data
                    }
                    for i in report.insights
                ],
                'recommendations': report.recommendations,
                'metadata': report.metadata
            }
            return json.dumps(report_dict, indent=2, ensure_ascii=False, default=str)
        
        elif format == 'markdown':
            md = f"# インサイトレポート\n\n"
            md += f"**レポートID**: {report.report_id}\n"
            md += f"**生成日時**: {report.generated_at.strftime('%Y-%m-%d %H:%M')}\n\n"
            
            md += "## エグゼクティブサマリー\n\n"
            md += report.executive_summary + "\n\n"
            
            md += "## 主要な発見\n\n"
            for finding in report.key_findings:
                md += f"- {finding}\n"
            md += "\n"
            
            md += "## インサイト詳細\n\n"
            for i, insight in enumerate(report.insights[:10], 1):
                md += f"### {i}. {insight.title}\n\n"
                md += f"**タイプ**: {insight.type.value}\n"
                md += f"**優先度**: {insight.priority.value}\n"
                md += f"**信頼度**: {insight.confidence:.0%}\n\n"
                md += f"{insight.description}\n\n"
                md += f"**ビジネスへの影響**: {insight.business_impact}\n\n"
                
                if insight.recommended_actions:
                    md += "**推奨アクション**:\n"
                    for action in insight.recommended_actions:
                        md += f"- {action}\n"
                    md += "\n"
            
            if report.recommendations:
                md += "## 統合推奨事項\n\n"
                for rec in report.recommendations[:5]:
                    md += f"- {rec['action']} (信頼度: {rec['total_confidence']:.1f})\n"
            
            return md
        
        else:
            raise ValueError(f"Unsupported format: {format}")


if __name__ == "__main__":
    # テスト実行
    import pandas as pd
    import numpy as np
    
    # サンプルデータ生成
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=100)
    data = pd.DataFrame({
        'date': dates,
        'sales': np.cumsum(np.random.normal(100, 20, 100)) + 1000,
        'customers': np.random.poisson(50, 100),
        'category': np.random.choice(['A', 'B', 'C'], 100),
        'region': np.random.choice(['East', 'West', 'North', 'South'], 100),
        'satisfaction': np.random.normal(4, 0.5, 100)
    })
    
    # いくつかの特徴を追加
    data.loc[data['category'] == 'A', 'sales'] *= 1.2  # カテゴリAは売上が高い
    data.loc[80:85, 'sales'] *= 2  # 異常値
    
    analysis_results = {
        'type': 'time_series_analysis',
        'period': '2024-01-01 to 2024-04-10',
        'metrics_analyzed': ['sales', 'customers', 'satisfaction']
    }
    
    context = {
        'business_goals': ['売上向上', '顧客満足度改善', 'オペレーション効率化']
    }
    
    # インサイト生成
    generator = InsightGenerator()
    report = generator.generate_insights(data, analysis_results, context)
    
    print(f"インサイト生成完了: {len(report.insights)}個のインサイト")
    print(f"\nエグゼクティブサマリー:\n{report.executive_summary}")
    print(f"\n主要な発見:")
    for finding in report.key_findings:
        print(f"- {finding}")
    
    # レポート保存
    with open("insight_report.md", "w", encoding="utf-8") as f:
        f.write(generator.export_report(report, format='markdown'))
    
    print("\nレポートを insight_report.md に保存しました")