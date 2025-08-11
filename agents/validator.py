"""
多層検証エージェント
データ品質、ビジネスロジック、可視化の妥当性を検証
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
from prompts.validator_prompts import ValidatorPromptManager, ValidationRulePromptManager


class ValidationLevel(Enum):
    """検証レベル"""
    DATA_QUALITY = "data_quality"
    BUSINESS_LOGIC = "business_logic"
    STATISTICAL = "statistical"
    VISUALIZATION = "visualization"


class ValidationStatus(Enum):
    """検証ステータス"""
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"
    SKIPPED = "skipped"


@dataclass
class ValidationCheck:
    """個別の検証チェック"""
    check_id: str
    name: str
    level: ValidationLevel
    status: ValidationStatus
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    impact: str = "low"  # low, medium, high, critical
    suggestions: List[str] = field(default_factory=list)


@dataclass
class ValidationResult:
    """検証結果"""
    validation_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    overall_status: ValidationStatus = ValidationStatus.PASS
    checks: List[ValidationCheck] = field(default_factory=list)
    quality_score: float = 100.0
    passed_checks: int = 0
    failed_checks: int = 0
    warning_checks: int = 0
    recommendations: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class MultiLayerValidator:
    """多層検証を実行するエージェント"""
    
    def __init__(self):
        self.prompt_manager = ValidatorPromptManager()
        self.rule_prompt_manager = ValidationRulePromptManager()
        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.2  # 検証は確実性重視で低温度
        )
        self.validation_rules = {}
    
    def validate(self, 
                data: pd.DataFrame,
                context: Dict[str, Any],
                levels: Optional[List[ValidationLevel]] = None) -> ValidationResult:
        """多層検証の実行"""
        
        if levels is None:
            levels = list(ValidationLevel)
        
        validation_id = f"val_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        result = ValidationResult(validation_id=validation_id)
        
        # 各レベルの検証を実行
        for level in levels:
            if level == ValidationLevel.DATA_QUALITY:
                checks = self._validate_data_quality(data, context)
            elif level == ValidationLevel.BUSINESS_LOGIC:
                checks = self._validate_business_logic(data, context)
            elif level == ValidationLevel.STATISTICAL:
                checks = self._validate_statistical(data, context)
            elif level == ValidationLevel.VISUALIZATION:
                checks = self._validate_visualization(data, context)
            else:
                continue
            
            result.checks.extend(checks)
        
        # 結果の集計
        result = self._aggregate_results(result)
        
        # 推奨事項の生成
        result.recommendations = self._generate_recommendations(result)
        
        return result
    
    def _validate_data_quality(self, data: pd.DataFrame, context: Dict[str, Any]) -> List[ValidationCheck]:
        """データ品質の検証"""
        checks = []
        
        # NULL値チェック
        null_check = self._check_null_values(data)
        checks.append(null_check)
        
        # データ型一貫性チェック
        type_check = self._check_data_types(data)
        checks.append(type_check)
        
        # 重複チェック
        duplicate_check = self._check_duplicates(data)
        checks.append(duplicate_check)
        
        # 範囲チェック
        range_checks = self._check_value_ranges(data)
        checks.extend(range_checks)
        
        # データ鮮度チェック
        if 'date_columns' in context:
            freshness_check = self._check_data_freshness(data, context['date_columns'])
            checks.append(freshness_check)
        
        return checks
    
    def _check_null_values(self, data: pd.DataFrame) -> ValidationCheck:
        """NULL値のチェック"""
        null_counts = data.isnull().sum()
        null_percentage = (null_counts / len(data) * 100)
        
        high_null_cols = null_percentage[null_percentage > 50].to_dict()
        medium_null_cols = null_percentage[(null_percentage > 20) & (null_percentage <= 50)].to_dict()
        
        if high_null_cols:
            status = ValidationStatus.FAIL
            message = f"高NULL率のカラムが検出されました: {list(high_null_cols.keys())}"
            impact = "high"
        elif medium_null_cols:
            status = ValidationStatus.WARNING
            message = f"中程度のNULL率のカラムが検出されました: {list(medium_null_cols.keys())}"
            impact = "medium"
        else:
            status = ValidationStatus.PASS
            message = "NULL値は許容範囲内です"
            impact = "low"
        
        return ValidationCheck(
            check_id="null_check",
            name="NULL値チェック",
            level=ValidationLevel.DATA_QUALITY,
            status=status,
            message=message,
            details={
                "high_null_columns": high_null_cols,
                "medium_null_columns": medium_null_cols,
                "null_summary": null_percentage.to_dict()
            },
            impact=impact,
            suggestions=["高NULL率のカラムは削除または補完を検討"] if high_null_cols else []
        )
    
    def _check_data_types(self, data: pd.DataFrame) -> ValidationCheck:
        """データ型の一貫性チェック"""
        issues = []
        
        for col in data.columns:
            if data[col].dtype == 'object':
                # 数値として解釈可能か確認
                try:
                    pd.to_numeric(data[col].dropna(), errors='raise')
                    issues.append(f"{col}: 数値として保存可能な文字列型")
                except:
                    pass
                
                # 日付として解釈可能か確認
                try:
                    sample = data[col].dropna().head(10)
                    if len(sample) > 0:
                        pd.to_datetime(sample, errors='raise')
                        issues.append(f"{col}: 日付として保存可能な文字列型")
                except:
                    pass
        
        if issues:
            status = ValidationStatus.WARNING
            message = "データ型の最適化が可能です"
            suggestions = ["適切なデータ型への変換を推奨"]
        else:
            status = ValidationStatus.PASS
            message = "データ型は適切です"
            suggestions = []
        
        return ValidationCheck(
            check_id="type_check",
            name="データ型チェック",
            level=ValidationLevel.DATA_QUALITY,
            status=status,
            message=message,
            details={"issues": issues},
            impact="low",
            suggestions=suggestions
        )
    
    def _check_duplicates(self, data: pd.DataFrame) -> ValidationCheck:
        """重複チェック"""
        duplicate_count = data.duplicated().sum()
        duplicate_percentage = (duplicate_count / len(data) * 100)
        
        if duplicate_percentage > 10:
            status = ValidationStatus.WARNING
            message = f"重複レコードが多数検出されました: {duplicate_count}件 ({duplicate_percentage:.1f}%)"
            impact = "medium"
            suggestions = ["重複レコードの削除を検討"]
        elif duplicate_count > 0:
            status = ValidationStatus.WARNING
            message = f"重複レコードが検出されました: {duplicate_count}件"
            impact = "low"
            suggestions = []
        else:
            status = ValidationStatus.PASS
            message = "重複レコードはありません"
            impact = "low"
            suggestions = []
        
        return ValidationCheck(
            check_id="duplicate_check",
            name="重複チェック",
            level=ValidationLevel.DATA_QUALITY,
            status=status,
            message=message,
            details={
                "duplicate_count": int(duplicate_count),
                "duplicate_percentage": float(duplicate_percentage)
            },
            impact=impact,
            suggestions=suggestions
        )
    
    def _check_value_ranges(self, data: pd.DataFrame) -> List[ValidationCheck]:
        """値の範囲チェック"""
        checks = []
        
        for col in data.select_dtypes(include=[np.number]).columns:
            col_data = data[col].dropna()
            if len(col_data) == 0:
                continue
            
            # 負の値チェック（金額系カラムの場合）
            if any(keyword in col.lower() for keyword in ['amount', 'price', 'cost', 'revenue']):
                negative_count = (col_data < 0).sum()
                if negative_count > 0:
                    checks.append(ValidationCheck(
                        check_id=f"range_check_{col}",
                        name=f"{col}の範囲チェック",
                        level=ValidationLevel.DATA_QUALITY,
                        status=ValidationStatus.WARNING,
                        message=f"{col}に負の値が含まれています: {negative_count}件",
                        details={"negative_count": int(negative_count)},
                        impact="medium",
                        suggestions=[f"{col}の負の値を確認"]
                    ))
            
            # 外れ値チェック（IQR法）
            Q1 = col_data.quantile(0.25)
            Q3 = col_data.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = col_data[(col_data < lower_bound) | (col_data > upper_bound)]
            outlier_percentage = len(outliers) / len(col_data) * 100
            
            if outlier_percentage > 5:
                checks.append(ValidationCheck(
                    check_id=f"outlier_check_{col}",
                    name=f"{col}の外れ値チェック",
                    level=ValidationLevel.DATA_QUALITY,
                    status=ValidationStatus.WARNING,
                    message=f"{col}に外れ値が多数検出されました: {outlier_percentage:.1f}%",
                    details={
                        "outlier_count": len(outliers),
                        "outlier_percentage": float(outlier_percentage),
                        "lower_bound": float(lower_bound),
                        "upper_bound": float(upper_bound)
                    },
                    impact="medium",
                    suggestions=[f"{col}の外れ値処理を検討"]
                ))
        
        return checks
    
    def _check_data_freshness(self, data: pd.DataFrame, date_columns: List[str]) -> ValidationCheck:
        """データ鮮度チェック"""
        freshness_issues = []
        
        for col in date_columns:
            if col in data.columns:
                try:
                    dates = pd.to_datetime(data[col].dropna())
                    if len(dates) > 0:
                        latest_date = dates.max()
                        days_old = (datetime.now() - latest_date).days
                        
                        if days_old > 30:
                            freshness_issues.append(f"{col}: 最新データが{days_old}日前")
                except:
                    pass
        
        if freshness_issues:
            status = ValidationStatus.WARNING
            message = "データの鮮度に問題があります"
            impact = "medium"
            suggestions = ["データの更新を確認"]
        else:
            status = ValidationStatus.PASS
            message = "データは最新です"
            impact = "low"
            suggestions = []
        
        return ValidationCheck(
            check_id="freshness_check",
            name="データ鮮度チェック",
            level=ValidationLevel.DATA_QUALITY,
            status=status,
            message=message,
            details={"issues": freshness_issues},
            impact=impact,
            suggestions=suggestions
        )
    
    def _validate_business_logic(self, data: pd.DataFrame, context: Dict[str, Any]) -> List[ValidationCheck]:
        """ビジネスロジックの検証"""
        checks = []
        
        # ビジネスルールの取得
        business_rules = context.get('business_rules', {})
        
        # LLMによる検証
        if business_rules:
            prompt = self.prompt_manager.get_prompt(
                'business_logic_validation',
                data=data.head(100).to_dict(),
                business_rules=json.dumps(business_rules, ensure_ascii=False),
                context=json.dumps(context, ensure_ascii=False)
            )
            
            messages = [
                SystemMessage(content="あなたはビジネスアナリストです。"),
                HumanMessage(content=prompt)
            ]
            
            response = self.llm.invoke(messages)
            
            # レスポンスの解析
            try:
                validation_result = self._parse_llm_response(response.content)
                
                for issue in validation_result.get('violations', []):
                    checks.append(ValidationCheck(
                        check_id=f"business_{len(checks)}",
                        name=issue.get('rule', 'ビジネスルール'),
                        level=ValidationLevel.BUSINESS_LOGIC,
                        status=ValidationStatus.WARNING,
                        message=issue.get('description', ''),
                        details=issue,
                        impact=issue.get('impact', 'medium'),
                        suggestions=issue.get('suggestions', [])
                    ))
            except:
                pass
        
        # 基本的なビジネスロジックチェック
        # 売上の妥当性チェック
        if 'amount' in data.columns:
            amount_check = self._check_amount_validity(data)
            checks.append(amount_check)
        
        return checks
    
    def _check_amount_validity(self, data: pd.DataFrame) -> ValidationCheck:
        """金額の妥当性チェック"""
        if 'amount' not in data.columns:
            return ValidationCheck(
                check_id="amount_validity",
                name="金額妥当性チェック",
                level=ValidationLevel.BUSINESS_LOGIC,
                status=ValidationStatus.SKIPPED,
                message="金額カラムが存在しません",
                impact="low"
            )
        
        amounts = data['amount'].dropna()
        
        # 異常に大きな金額のチェック
        mean = amounts.mean()
        std = amounts.std()
        threshold = mean + 3 * std
        
        extreme_values = amounts[amounts > threshold]
        
        if len(extreme_values) > 0:
            status = ValidationStatus.WARNING
            message = f"異常に大きな金額が検出されました: {len(extreme_values)}件"
            impact = "high"
            suggestions = ["極端な金額の取引を確認"]
        else:
            status = ValidationStatus.PASS
            message = "金額は妥当な範囲内です"
            impact = "low"
            suggestions = []
        
        return ValidationCheck(
            check_id="amount_validity",
            name="金額妥当性チェック",
            level=ValidationLevel.BUSINESS_LOGIC,
            status=status,
            message=message,
            details={
                "threshold": float(threshold),
                "extreme_count": len(extreme_values),
                "max_value": float(amounts.max()) if len(amounts) > 0 else 0
            },
            impact=impact,
            suggestions=suggestions
        )
    
    def _validate_statistical(self, data: pd.DataFrame, context: Dict[str, Any]) -> List[ValidationCheck]:
        """統計的検証"""
        checks = []
        
        # 数値カラムの正規性検定
        for col in data.select_dtypes(include=[np.number]).columns:
            normality_check = self._check_normality(data[col], col)
            if normality_check:
                checks.append(normality_check)
        
        # 相関の検証
        correlation_check = self._check_correlations(data)
        if correlation_check:
            checks.append(correlation_check)
        
        return checks
    
    def _check_normality(self, series: pd.Series, col_name: str) -> Optional[ValidationCheck]:
        """正規性検定"""
        clean_series = series.dropna()
        
        if len(clean_series) < 20:
            return None
        
        # Shapiro-Wilk検定
        try:
            statistic, p_value = stats.shapiro(clean_series.sample(min(5000, len(clean_series))))
            
            if p_value < 0.05:
                status = ValidationStatus.WARNING
                message = f"{col_name}は正規分布に従っていません (p={p_value:.4f})"
                suggestions = ["対数変換等の正規化を検討"]
            else:
                status = ValidationStatus.PASS
                message = f"{col_name}は正規分布に従っています"
                suggestions = []
            
            return ValidationCheck(
                check_id=f"normality_{col_name}",
                name=f"{col_name}の正規性検定",
                level=ValidationLevel.STATISTICAL,
                status=status,
                message=message,
                details={
                    "statistic": float(statistic),
                    "p_value": float(p_value)
                },
                impact="low",
                suggestions=suggestions
            )
        except:
            return None
    
    def _check_correlations(self, data: pd.DataFrame) -> Optional[ValidationCheck]:
        """相関関係の検証"""
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) < 2:
            return None
        
        corr_matrix = data[numeric_cols].corr()
        
        # 高相関ペアの検出
        high_corr_pairs = []
        for i in range(len(corr_matrix)):
            for j in range(i+1, len(corr_matrix)):
                corr_value = corr_matrix.iloc[i, j]
                if abs(corr_value) > 0.9:
                    high_corr_pairs.append({
                        'col1': corr_matrix.index[i],
                        'col2': corr_matrix.columns[j],
                        'correlation': float(corr_value)
                    })
        
        if high_corr_pairs:
            status = ValidationStatus.WARNING
            message = f"高い相関を持つペアが検出されました: {len(high_corr_pairs)}組"
            impact = "medium"
            suggestions = ["多重共線性の問題を確認", "変数選択を検討"]
        else:
            status = ValidationStatus.PASS
            message = "相関関係は適切な範囲内です"
            impact = "low"
            suggestions = []
        
        return ValidationCheck(
            check_id="correlation_check",
            name="相関関係チェック",
            level=ValidationLevel.STATISTICAL,
            status=status,
            message=message,
            details={"high_correlation_pairs": high_corr_pairs},
            impact=impact,
            suggestions=suggestions
        )
    
    def _validate_visualization(self, data: pd.DataFrame, context: Dict[str, Any]) -> List[ValidationCheck]:
        """可視化の妥当性検証"""
        checks = []
        
        vega_spec = context.get('vega_spec')
        if not vega_spec:
            return checks
        
        # チャートタイプとデータの適合性チェック
        chart_type = vega_spec.get('mark', {})
        if isinstance(chart_type, dict):
            chart_type = chart_type.get('type', '')
        
        compatibility_check = self._check_chart_data_compatibility(chart_type, data, vega_spec)
        checks.append(compatibility_check)
        
        # 軸の妥当性チェック
        axis_check = self._check_axis_validity(vega_spec, data)
        if axis_check:
            checks.append(axis_check)
        
        return checks
    
    def _check_chart_data_compatibility(self, chart_type: str, data: pd.DataFrame, vega_spec: Dict) -> ValidationCheck:
        """チャートとデータの適合性チェック"""
        issues = []
        
        # データ量とチャートタイプの適合性
        if len(data) > 1000 and chart_type in ['scatter', 'point']:
            issues.append("大量データに対して散布図は不適切（パフォーマンス問題）")
        
        if len(data) < 2 and chart_type in ['line', 'area']:
            issues.append("データポイントが少なすぎて線グラフは不適切")
        
        # エンコーディングの妥当性
        encoding = vega_spec.get('encoding', {})
        for axis, config in encoding.items():
            if isinstance(config, dict) and 'field' in config:
                field = config['field']
                if field not in data.columns:
                    issues.append(f"{axis}軸のフィールド'{field}'がデータに存在しません")
        
        if issues:
            status = ValidationStatus.WARNING
            message = "チャートとデータの適合性に問題があります"
            impact = "medium"
            suggestions = ["適切なチャートタイプの選択を検討"]
        else:
            status = ValidationStatus.PASS
            message = "チャートとデータは適切にマッチしています"
            impact = "low"
            suggestions = []
        
        return ValidationCheck(
            check_id="chart_compatibility",
            name="チャート適合性チェック",
            level=ValidationLevel.VISUALIZATION,
            status=status,
            message=message,
            details={"issues": issues},
            impact=impact,
            suggestions=suggestions
        )
    
    def _check_axis_validity(self, vega_spec: Dict, data: pd.DataFrame) -> Optional[ValidationCheck]:
        """軸の妥当性チェック"""
        encoding = vega_spec.get('encoding', {})
        issues = []
        
        # Y軸が負の値を含む場合のチェック
        y_field = encoding.get('y', {}).get('field')
        if y_field and y_field in data.columns:
            if pd.api.types.is_numeric_dtype(data[y_field]):
                if (data[y_field] < 0).any():
                    mark_type = vega_spec.get('mark', '')
                    if isinstance(mark_type, dict):
                        mark_type = mark_type.get('type', '')
                    if mark_type in ['bar', 'area']:
                        issues.append("負の値を含むデータに対して積み上げグラフは不適切")
        
        if issues:
            return ValidationCheck(
                check_id="axis_validity",
                name="軸妥当性チェック",
                level=ValidationLevel.VISUALIZATION,
                status=ValidationStatus.WARNING,
                message="軸設定に問題があります",
                details={"issues": issues},
                impact="low",
                suggestions=["軸の設定を見直し"]
            )
        
        return None
    
    def _aggregate_results(self, result: ValidationResult) -> ValidationResult:
        """結果の集計"""
        for check in result.checks:
            if check.status == ValidationStatus.PASS:
                result.passed_checks += 1
            elif check.status == ValidationStatus.FAIL:
                result.failed_checks += 1
            elif check.status == ValidationStatus.WARNING:
                result.warning_checks += 1
        
        # 全体ステータスの決定
        if result.failed_checks > 0:
            result.overall_status = ValidationStatus.FAIL
        elif result.warning_checks > 0:
            result.overall_status = ValidationStatus.WARNING
        else:
            result.overall_status = ValidationStatus.PASS
        
        # 品質スコアの計算
        total_checks = len(result.checks)
        if total_checks > 0:
            penalty = (result.failed_checks * 20 + result.warning_checks * 5)
            result.quality_score = max(0, 100 - penalty)
        
        return result
    
    def _generate_recommendations(self, result: ValidationResult) -> List[str]:
        """推奨事項の生成"""
        recommendations = []
        
        # 重要度の高い失敗から推奨事項を生成
        critical_failures = [c for c in result.checks if c.status == ValidationStatus.FAIL and c.impact in ['high', 'critical']]
        for check in critical_failures[:3]:  # 上位3つ
            recommendations.extend(check.suggestions)
        
        # 警告からも推奨事項を追加
        high_warnings = [c for c in result.checks if c.status == ValidationStatus.WARNING and c.impact == 'high']
        for check in high_warnings[:2]:  # 上位2つ
            recommendations.extend(check.suggestions)
        
        # 重複を削除
        recommendations = list(dict.fromkeys(recommendations))
        
        return recommendations
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """LLMレスポンスの解析"""
        try:
            # JSON部分を抽出
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]
            
            return json.loads(response)
        except:
            return {}
    
    def export_report(self, result: ValidationResult, format: str = 'json') -> str:
        """検証レポートのエクスポート"""
        if format == 'json':
            report_dict = {
                'validation_id': result.validation_id,
                'timestamp': result.timestamp.isoformat(),
                'overall_status': result.overall_status.value,
                'quality_score': result.quality_score,
                'summary': {
                    'passed': result.passed_checks,
                    'failed': result.failed_checks,
                    'warnings': result.warning_checks
                },
                'checks': [
                    {
                        'check_id': check.check_id,
                        'name': check.name,
                        'level': check.level.value,
                        'status': check.status.value,
                        'message': check.message,
                        'impact': check.impact,
                        'suggestions': check.suggestions,
                        'details': check.details
                    }
                    for check in result.checks
                ],
                'recommendations': result.recommendations
            }
            return json.dumps(report_dict, indent=2, ensure_ascii=False)
        
        elif format == 'markdown':
            md = f"# 検証レポート\n\n"
            md += f"**ID**: {result.validation_id}\n"
            md += f"**実行日時**: {result.timestamp.strftime('%Y-%m-%d %H:%M')}\n"
            md += f"**全体ステータス**: {result.overall_status.value}\n"
            md += f"**品質スコア**: {result.quality_score:.1f}/100\n\n"
            
            md += "## サマリー\n"
            md += f"- ✅ 成功: {result.passed_checks}\n"
            md += f"- ❌ 失敗: {result.failed_checks}\n"
            md += f"- ⚠️ 警告: {result.warning_checks}\n\n"
            
            if result.failed_checks > 0:
                md += "## 失敗項目\n"
                for check in result.checks:
                    if check.status == ValidationStatus.FAIL:
                        md += f"### {check.name}\n"
                        md += f"- **影響度**: {check.impact}\n"
                        md += f"- **メッセージ**: {check.message}\n"
                        if check.suggestions:
                            md += f"- **提案**: {', '.join(check.suggestions)}\n"
                        md += "\n"
            
            if result.recommendations:
                md += "## 推奨事項\n"
                for rec in result.recommendations:
                    md += f"- {rec}\n"
            
            return md
        
        else:
            raise ValueError(f"Unsupported format: {format}")


if __name__ == "__main__":
    # テスト実行
    import pandas as pd
    
    # サンプルデータ
    data = pd.DataFrame({
        'date': pd.date_range('2024-01-01', periods=100),
        'amount': np.random.normal(1000, 200, 100),
        'category': np.random.choice(['A', 'B', 'C'], 100),
        'quantity': np.random.poisson(5, 100)
    })
    
    # いくつかの問題を追加
    data.loc[10:20, 'amount'] = np.nan  # NULL値
    data.loc[80:85, 'amount'] = 10000  # 外れ値
    
    context = {
        'business_rules': {
            'amount_range': [0, 5000],
            'required_fields': ['date', 'amount', 'category']
        },
        'date_columns': ['date']
    }
    
    # 検証実行
    validator = MultiLayerValidator()
    result = validator.validate(data, context)
    
    print(f"検証完了: {result.overall_status.value}")
    print(f"品質スコア: {result.quality_score:.1f}/100")
    print(f"チェック結果: 成功={result.passed_checks}, 失敗={result.failed_checks}, 警告={result.warning_checks}")
    
    # レポート保存
    with open("validation_report.json", "w", encoding="utf-8") as f:
        f.write(validator.export_report(result, format='json'))
    
    print("\nレポートを validation_report.json に保存しました")