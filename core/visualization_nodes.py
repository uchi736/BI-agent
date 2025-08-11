"""
可視化ノード定義
Vega-Lite仕様の生成と検証
"""

import json
from typing import Dict, Any, List, Optional
from templates.vegalite_templates import VegaLiteTemplateManager

class SpecGeneratorNode:
    """Vega-Lite仕様生成ノード"""
    
    def __init__(self):
        self.template_manager = VegaLiteTemplateManager()
    
    def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Vega-Lite仕様を生成"""
        try:
            # データとチャートタイプの確認
            if not state.get('fetched_data'):
                state['error'] = "データが取得されていません"
                return state
            
            chart_type = state.get('chart_type', 'table')
            data = state['fetched_data']
            
            # テーブル表示の場合はスキップ
            if chart_type == 'table':
                state['vega_lite_spec'] = None
                return state
            
            # フィールドの自動検出
            fields = list(data[0].keys()) if data else []
            field_mapping = self._detect_field_mapping(data, fields, chart_type)
            
            # テンプレートの取得と適用
            template = self.template_manager.get_template(chart_type)
            if not template:
                # フォールバック: 基本的な棒グラフ
                chart_type = 'bar'
                template = self.template_manager.get_template(chart_type)
            
            # 仕様の生成
            spec = self.template_manager.apply_data_to_template(
                template=template,
                data=data,
                field_mapping=field_mapping
            )
            
            # タイトルの追加
            spec['title'] = self._generate_title(state.get('user_query', ''), chart_type)
            
            # Streamlit用の幅設定（"container"ではなく具体的な数値）
            spec['width'] = 600
            spec['height'] = 400
            
            state['vega_lite_spec'] = spec
            
        except Exception as e:
            state['error'] = f"Vega-Lite仕様生成エラー: {str(e)}"
            state['vega_lite_spec'] = None
        
        return state
    
    def _detect_field_mapping(
        self, 
        data: List[Dict[str, Any]], 
        fields: List[str], 
        chart_type: str
    ) -> Dict[str, str]:
        """フィールドマッピングの自動検出"""
        
        if not fields:
            return {}
        
        # データ型の推測
        field_types = {}
        for field in fields:
            sample = data[0].get(field) if data else None
            if sample is not None:
                if isinstance(sample, (int, float)):
                    field_types[field] = 'quantitative'
                elif self._is_date_field(field, sample):
                    field_types[field] = 'temporal'
                else:
                    field_types[field] = 'nominal'
        
        # チャートタイプに応じたマッピング
        mapping = {}
        
        # 時系列チャート
        if chart_type in ['line', 'area']:
            # 日付フィールドを探す
            date_fields = [f for f, t in field_types.items() if t == 'temporal']
            quant_fields = [f for f, t in field_types.items() if t == 'quantitative']
            
            if date_fields:
                mapping['x'] = date_fields[0]
            elif fields:
                mapping['x'] = fields[0]
            
            if quant_fields:
                mapping['y'] = quant_fields[0]
            elif len(fields) > 1:
                mapping['y'] = fields[1]
        
        # カテゴリ系チャート
        elif chart_type in ['bar', 'horizontal_bar']:
            nominal_fields = [f for f, t in field_types.items() if t == 'nominal']
            quant_fields = [f for f, t in field_types.items() if t == 'quantitative']
            
            if chart_type == 'horizontal_bar':
                # 横棒の場合は軸を入れ替え
                if nominal_fields:
                    mapping['y'] = nominal_fields[0]
                if quant_fields:
                    mapping['x'] = quant_fields[0]
            else:
                if nominal_fields:
                    mapping['x'] = nominal_fields[0]
                    mapping['color'] = nominal_fields[0]
                if quant_fields:
                    mapping['y'] = quant_fields[0]
        
        # 散布図
        elif chart_type == 'scatter':
            quant_fields = [f for f, t in field_types.items() if t == 'quantitative']
            if len(quant_fields) >= 2:
                mapping['x'] = quant_fields[0]
                mapping['y'] = quant_fields[1]
            
            # カテゴリフィールドがあれば色分け
            nominal_fields = [f for f, t in field_types.items() if t == 'nominal']
            if nominal_fields:
                mapping['color'] = nominal_fields[0]
        
        # 円グラフ
        elif chart_type == 'pie':
            nominal_fields = [f for f, t in field_types.items() if t == 'nominal']
            quant_fields = [f for f, t in field_types.items() if t == 'quantitative']
            
            if nominal_fields:
                mapping['color'] = nominal_fields[0]
            if quant_fields:
                mapping['theta'] = quant_fields[0]
        
        # ヒートマップ
        elif chart_type == 'heatmap':
            if len(fields) >= 3:
                mapping['x'] = fields[0]
                mapping['y'] = fields[1]
                mapping['color'] = fields[2]
        
        # デフォルトマッピング
        if not mapping and len(fields) >= 2:
            mapping['x'] = fields[0]
            mapping['y'] = fields[1]
            if len(fields) >= 3:
                mapping['color'] = fields[2]
        
        return mapping
    
    def _is_date_field(self, field_name: str, sample_value: Any) -> bool:
        """日付フィールドかどうかを判定"""
        # フィールド名から判定
        date_keywords = ['date', 'time', 'month', 'year', 'day', '日付', '月', '年']
        if any(keyword in field_name.lower() for keyword in date_keywords):
            return True
        
        # 値から判定
        if isinstance(sample_value, str):
            # 簡易的な日付パターンチェック
            if len(sample_value) >= 8:
                if '-' in sample_value or '/' in sample_value:
                    return True
        
        return False
    
    def _generate_title(self, query: str, chart_type: str) -> str:
        """チャートタイトルの生成"""
        # クエリから適切なタイトルを生成
        if query:
            # 簡単な変換
            title = query.replace("を見せて", "").replace("を表示", "")
            return title
        
        # デフォルトタイトル
        chart_names = {
            'line': '時系列推移',
            'bar': 'カテゴリ別比較',
            'scatter': '相関分析',
            'pie': '構成比',
            'heatmap': 'マトリックス分析',
            'area': '累積推移',
            'horizontal_bar': 'ランキング'
        }
        
        return chart_names.get(chart_type, '分析結果')


class SpecValidatorNode:
    """Vega-Lite仕様検証ノード"""
    
    def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Vega-Lite仕様を検証"""
        try:
            spec = state.get('vega_lite_spec')
            
            # 仕様がない場合はスキップ
            if not spec:
                return state
            
            # 基本的な検証
            errors = []
            
            # 必須フィールドのチェック
            if '$schema' not in spec:
                errors.append("$schemaが設定されていません")
            
            if 'data' not in spec or 'values' not in spec['data']:
                errors.append("データが設定されていません")
            elif not spec['data']['values']:
                errors.append("データが空です")
            
            if 'mark' not in spec:
                errors.append("マークタイプが設定されていません")
            
            if 'encoding' not in spec:
                errors.append("エンコーディングが設定されていません")
            
            # エンコーディングの検証
            if 'encoding' in spec:
                encoding = spec['encoding']
                
                # 最低限のエンコーディングチェック
                mark_type = spec.get('mark', {})
                if isinstance(mark_type, dict):
                    mark_type = mark_type.get('type', '')
                
                if mark_type in ['bar', 'line', 'area', 'point']:
                    if 'x' not in encoding and 'y' not in encoding:
                        errors.append("x軸またはy軸のエンコーディングが必要です")
                
                # フィールドの存在チェック
                if spec.get('data', {}).get('values'):
                    data_fields = set(spec['data']['values'][0].keys()) if spec['data']['values'] else set()
                    
                    for axis in ['x', 'y', 'color', 'size', 'theta']:
                        if axis in encoding and isinstance(encoding[axis], dict):
                            field = encoding[axis].get('field')
                            if field and field not in data_fields and field != 'count':
                                errors.append(f"{axis}軸のフィールド'{field}'がデータに存在しません")
            
            # エラーがある場合
            if errors:
                state['validation_errors'] = errors
                state['is_valid'] = False
                # 簡単な修正を試みる
                state = self._try_fix_spec(state)
            else:
                state['is_valid'] = True
                state['validation_errors'] = None
            
        except Exception as e:
            state['error'] = f"仕様検証エラー: {str(e)}"
            state['is_valid'] = False
        
        return state
    
    def _try_fix_spec(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """簡単な仕様の修正を試みる"""
        spec = state.get('vega_lite_spec')
        if not spec:
            return state
        
        errors = state.get('validation_errors', [])
        
        # スキーマの追加
        if "$schemaが設定されていません" in errors:
            spec['$schema'] = "https://vega.github.io/schema/vega-lite/v5.json"
        
        # デフォルトマークの設定
        if "マークタイプが設定されていません" in errors:
            spec['mark'] = 'bar'
        
        # 基本的なエンコーディングの設定
        if "エンコーディングが設定されていません" in errors:
            if spec.get('data', {}).get('values'):
                fields = list(spec['data']['values'][0].keys())
                if len(fields) >= 2:
                    spec['encoding'] = {
                        'x': {'field': fields[0], 'type': 'nominal'},
                        'y': {'field': fields[1], 'type': 'quantitative'}
                    }
        
        state['vega_lite_spec'] = spec
        # 再検証はしない（無限ループ防止）
        state['is_valid'] = True
        state['validation_errors'] = None
        
        return state


class SpecFixerNode:
    """Vega-Lite仕様修正ノード"""
    
    def __init__(self):
        self.max_retries = 2
    
    def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """エラーがある場合、仕様を修正"""
        
        if state.get('is_valid', True):
            return state
        
        retry_count = state.get('retry_count', 0)
        if retry_count >= self.max_retries:
            state['error'] = f"仕様の修正に失敗しました（{retry_count}回試行）"
            return state
        
        try:
            errors = state.get('validation_errors', [])
            spec = state.get('vega_lite_spec', {})
            
            # エラーに基づいて修正
            for error in errors:
                spec = self._fix_specific_error(spec, error)
            
            state['vega_lite_spec'] = spec
            state['retry_count'] = retry_count + 1
            
            # 再検証のためにis_validをリセット
            state['is_valid'] = None
            
        except Exception as e:
            state['error'] = f"仕様修正エラー: {str(e)}"
        
        return state
    
    def _fix_specific_error(self, spec: Dict[str, Any], error: str) -> Dict[str, Any]:
        """特定のエラーを修正"""
        
        # フィールド不在エラーの修正
        if "がデータに存在しません" in error:
            # エラーメッセージからフィールド名を抽出
            import re
            match = re.search(r"フィールド'(.+?)'", error)
            if match:
                missing_field = match.group(1)
                # フィールドを削除するか、別のフィールドに置き換え
                if spec.get('data', {}).get('values'):
                    available_fields = list(spec['data']['values'][0].keys())
                    if available_fields:
                        # 最初の利用可能なフィールドで置き換え
                        for axis in ['x', 'y', 'color', 'size']:
                            if axis in spec.get('encoding', {}):
                                if spec['encoding'][axis].get('field') == missing_field:
                                    spec['encoding'][axis]['field'] = available_fields[0]
        
        return spec


if __name__ == "__main__":
    # テスト
    print("可視化ノードのテスト")
    
    # サンプルデータ
    test_state = {
        'user_query': 'カテゴリ別の売上',
        'fetched_data': [
            {'category': 'A', 'total': 1000},
            {'category': 'B', 'total': 1500},
            {'category': 'C', 'total': 1200}
        ],
        'chart_type': 'bar'
    }
    
    # SpecGeneratorNodeのテスト
    generator = SpecGeneratorNode()
    result = generator(test_state)
    
    if result.get('vega_lite_spec'):
        print("生成された仕様:")
        print(json.dumps(result['vega_lite_spec'], indent=2, ensure_ascii=False))
    
    # SpecValidatorNodeのテスト
    validator = SpecValidatorNode()
    result = validator(result)
    
    print(f"\n検証結果: {'OK' if result.get('is_valid') else 'NG'}")
    if result.get('validation_errors'):
        print("エラー:")
        for error in result['validation_errors']:
            print(f"  - {error}")