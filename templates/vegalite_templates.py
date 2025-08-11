"""
Vega-Liteテンプレート定義
基本的なチャートテンプレートとヘルパー関数
"""

from typing import Dict, Any, List, Optional
import json

class VegaLiteTemplateManager:
    """Vega-Liteテンプレート管理クラス"""
    
    def __init__(self):
        """テンプレートの初期化"""
        self.templates = {
            "line": self._create_line_template(),
            "bar": self._create_bar_template(),
            "scatter": self._create_scatter_template(),
            "heatmap": self._create_heatmap_template(),
            "stacked_bar": self._create_stacked_bar_template(),
            "area": self._create_area_template(),
            "pie": self._create_pie_template(),
            "horizontal_bar": self._create_horizontal_bar_template(),
            "boxplot": self._create_boxplot_template(),
            "histogram": self._create_histogram_template()
        }
    
    def _create_line_template(self) -> Dict[str, Any]:
        """折れ線グラフテンプレート"""
        return {
            "description": "時系列推移",
            "data_format": {
                "required_fields": ["date", "value"],
                "optional_fields": ["category"]
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {
                    "type": "line",
                    "point": True,
                    "tooltip": True
                },
                "encoding": {
                    "x": {
                        "field": None,  # 動的に設定
                        "type": "temporal",
                        "title": "日付",
                        "axis": {"format": "%Y-%m"}
                    },
                    "y": {
                        "field": None,  # 動的に設定
                        "type": "quantitative",
                        "title": "値",
                        "axis": {"format": ",.0f"}
                    },
                    "color": {
                        "field": None,  # オプション：カテゴリ分け
                        "type": "nominal",
                        "legend": {"title": "カテゴリ"}
                    }
                },
                "width": 600,
                "height": 400,
                "config": {
                    "view": {"strokeWidth": 0},
                    "axis": {"grid": True}
                }
            }
        }
    
    def _create_bar_template(self) -> Dict[str, Any]:
        """棒グラフテンプレート"""
        return {
            "description": "カテゴリ別比較",
            "data_format": {
                "required_fields": ["category", "value"],
                "optional_fields": []
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {
                    "type": "bar",
                    "tooltip": True
                },
                "encoding": {
                    "x": {
                        "field": None,  # 動的に設定
                        "type": "nominal",
                        "title": "カテゴリ",
                        "axis": {"labelAngle": -45}
                    },
                    "y": {
                        "field": None,  # 動的に設定
                        "type": "quantitative",
                        "title": "値",
                        "axis": {"format": ",.0f"}
                    },
                    "color": {
                        "field": None,  # x fieldと同じにすることが多い
                        "type": "nominal",
                        "legend": None
                    }
                },
                "width": 600,
                "height": 400
            }
        }
    
    def _create_scatter_template(self) -> Dict[str, Any]:
        """散布図テンプレート"""
        return {
            "description": "相関分析",
            "data_format": {
                "required_fields": ["x", "y"],
                "optional_fields": ["category", "size"]
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {
                    "type": "point",
                    "tooltip": True,
                    "filled": True,
                    "size": 100
                },
                "encoding": {
                    "x": {
                        "field": None,  # 動的に設定
                        "type": "quantitative",
                        "title": "X軸",
                        "scale": {"zero": False}
                    },
                    "y": {
                        "field": None,  # 動的に設定
                        "type": "quantitative",
                        "title": "Y軸",
                        "scale": {"zero": False}
                    },
                    "color": {
                        "field": None,  # オプション：カテゴリ分け
                        "type": "nominal"
                    },
                    "size": {
                        "field": None,  # オプション：サイズマッピング
                        "type": "quantitative"
                    }
                },
                "width": 600,
                "height": 400
            }
        }
    
    def _create_heatmap_template(self) -> Dict[str, Any]:
        """ヒートマップテンプレート"""
        return {
            "description": "マトリックス表示",
            "data_format": {
                "required_fields": ["x", "y", "value"],
                "optional_fields": []
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": "rect",
                "encoding": {
                    "x": {
                        "field": None,  # 動的に設定
                        "type": "nominal",
                        "title": "X軸"
                    },
                    "y": {
                        "field": None,  # 動的に設定
                        "type": "nominal",
                        "title": "Y軸"
                    },
                    "color": {
                        "field": None,  # 動的に設定（値フィールド）
                        "type": "quantitative",
                        "scale": {
                            "scheme": "blues"
                        },
                        "legend": {"title": "値"}
                    },
                    "tooltip": [
                        {"field": None, "type": "nominal"},
                        {"field": None, "type": "nominal"},
                        {"field": None, "type": "quantitative", "format": ",.0f"}
                    ]
                },
                "width": 600,
                "height": 400,
                "config": {
                    "view": {"strokeWidth": 0},
                    "axis": {"grid": False}
                }
            }
        }
    
    def _create_stacked_bar_template(self) -> Dict[str, Any]:
        """積み上げ棒グラフテンプレート"""
        return {
            "description": "積み上げ棒グラフ",
            "data_format": {
                "required_fields": ["x", "y", "stack_category"],
                "optional_fields": []
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": "bar",
                "encoding": {
                    "x": {
                        "field": None,  # 動的に設定
                        "type": "nominal",
                        "title": "カテゴリ"
                    },
                    "y": {
                        "field": None,  # 動的に設定
                        "type": "quantitative",
                        "title": "合計値",
                        "stack": "normalize"  # または "zero"
                    },
                    "color": {
                        "field": None,  # 動的に設定（積み上げカテゴリ）
                        "type": "nominal",
                        "legend": {"title": "分類"}
                    },
                    "tooltip": [
                        {"field": None, "type": "nominal"},
                        {"field": None, "type": "nominal"},
                        {"field": None, "type": "quantitative", "format": ",.0f"}
                    ]
                },
                "width": 600,
                "height": 400
            }
        }
    
    def _create_area_template(self) -> Dict[str, Any]:
        """面グラフテンプレート"""
        return {
            "description": "面グラフ（時系列累積）",
            "data_format": {
                "required_fields": ["date", "value"],
                "optional_fields": ["category"]
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {
                    "type": "area",
                    "line": True,
                    "opacity": 0.7
                },
                "encoding": {
                    "x": {
                        "field": None,  # 動的に設定
                        "type": "temporal",
                        "title": "日付"
                    },
                    "y": {
                        "field": None,  # 動的に設定
                        "type": "quantitative",
                        "title": "値",
                        "stack": "zero"
                    },
                    "color": {
                        "field": None,  # オプション：カテゴリ分け
                        "type": "nominal"
                    }
                },
                "width": 600,
                "height": 400
            }
        }
    
    def _create_pie_template(self) -> Dict[str, Any]:
        """円グラフテンプレート"""
        return {
            "description": "円グラフ（構成比）",
            "data_format": {
                "required_fields": ["category", "value"],
                "optional_fields": []
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {
                    "type": "arc",
                    "innerRadius": 0,
                    "tooltip": True
                },
                "encoding": {
                    "theta": {
                        "field": None,  # 動的に設定（値フィールド）
                        "type": "quantitative",
                        "stack": True
                    },
                    "color": {
                        "field": None,  # 動的に設定（カテゴリフィールド）
                        "type": "nominal",
                        "legend": {"title": "カテゴリ"}
                    },
                    "tooltip": [
                        {"field": None, "type": "nominal", "title": "カテゴリ"},
                        {"field": None, "type": "quantitative", "title": "値", "format": ",.0f"}
                    ]
                },
                "width": 400,
                "height": 400
            }
        }
    
    def _create_horizontal_bar_template(self) -> Dict[str, Any]:
        """横棒グラフテンプレート"""
        return {
            "description": "横棒グラフ（ランキング表示）",
            "data_format": {
                "required_fields": ["category", "value"],
                "optional_fields": []
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {
                    "type": "bar",
                    "tooltip": True
                },
                "encoding": {
                    "y": {
                        "field": None,  # 動的に設定（カテゴリ）
                        "type": "nominal",
                        "title": "カテゴリ",
                        "sort": "-x"
                    },
                    "x": {
                        "field": None,  # 動的に設定（値）
                        "type": "quantitative",
                        "title": "値",
                        "axis": {"format": ",.0f"}
                    },
                    "color": {
                        "field": None,  # y fieldと同じにすることが多い
                        "type": "nominal",
                        "legend": None
                    }
                },
                "width": 600,
                "height": 400
            }
        }
    
    def _create_boxplot_template(self) -> Dict[str, Any]:
        """箱ひげ図テンプレート"""
        return {
            "description": "箱ひげ図（分布確認）",
            "data_format": {
                "required_fields": ["category", "value"],
                "optional_fields": []
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {
                    "type": "boxplot",
                    "extent": "min-max"
                },
                "encoding": {
                    "x": {
                        "field": None,  # 動的に設定（カテゴリ）
                        "type": "nominal",
                        "title": "カテゴリ"
                    },
                    "y": {
                        "field": None,  # 動的に設定（値）
                        "type": "quantitative",
                        "title": "値"
                    },
                    "color": {
                        "field": None,  # x fieldと同じにすることが多い
                        "type": "nominal",
                        "legend": None
                    }
                },
                "width": 600,
                "height": 400
            }
        }
    
    def _create_histogram_template(self) -> Dict[str, Any]:
        """ヒストグラムテンプレート"""
        return {
            "description": "ヒストグラム（度数分布）",
            "data_format": {
                "required_fields": ["value"],
                "optional_fields": []
            },
            "spec_template": {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "mark": {
                    "type": "bar",
                    "tooltip": True
                },
                "encoding": {
                    "x": {
                        "field": None,  # 動的に設定
                        "type": "quantitative",
                        "bin": {"maxbins": 20},
                        "title": "値"
                    },
                    "y": {
                        "aggregate": "count",
                        "type": "quantitative",
                        "title": "件数"
                    }
                },
                "width": 600,
                "height": 400
            }
        }
    
    def get_template(self, chart_type: str) -> Dict[str, Any]:
        """指定したチャートタイプのテンプレートを取得"""
        return self.templates.get(chart_type, self.templates["bar"])
    
    def apply_data_to_template(self, template: Dict[str, Any], 
                              data: List[Dict[str, Any]], 
                              field_mapping: Dict[str, str]) -> Dict[str, Any]:
        """データをテンプレートに適用"""
        spec = template["spec_template"].copy()
        
        # データを設定
        spec["data"] = {"values": data}
        
        # フィールドマッピングを適用
        for template_field, data_field in field_mapping.items():
            self._apply_field_mapping(spec, template_field, data_field)
        
        return spec
    
    def _apply_field_mapping(self, spec: Dict[str, Any], 
                            template_field: str, 
                            data_field: str):
        """フィールドマッピングを再帰的に適用"""
        if isinstance(spec, dict):
            for key, value in spec.items():
                if key == "field" and value is None:
                    spec[key] = data_field
                elif isinstance(value, (dict, list)):
                    self._apply_field_mapping(value, template_field, data_field)
        elif isinstance(spec, list):
            for item in spec:
                if isinstance(item, dict):
                    self._apply_field_mapping(item, template_field, data_field)
    
    def validate_spec(self, spec: Dict[str, Any]) -> bool:
        """Vega-Lite仕様の基本的な検証"""
        required_keys = ["$schema", "data", "mark", "encoding"]
        
        for key in required_keys:
            if key not in spec:
                return False
        
        # データの存在確認
        if "values" not in spec["data"] or not spec["data"]["values"]:
            return False
        
        # エンコーディングの確認
        if not spec["encoding"]:
            return False
        
        return True