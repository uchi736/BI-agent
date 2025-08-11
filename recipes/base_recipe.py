"""
分析レシピの基底クラス
再利用可能な分析パターンの定義
"""

from typing import Dict, Any, List, Optional, Callable, Tuple
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from enum import Enum
import json


class ParameterType(Enum):
    """パラメータタイプ"""
    STRING = "string"
    NUMBER = "number"
    DATE = "date"
    BOOLEAN = "boolean"
    LIST = "list"
    DICT = "dict"


@dataclass
class RecipeParameter:
    """レシピパラメータの定義"""
    name: str
    type: ParameterType
    description: str
    required: bool = True
    default_value: Any = None
    validation: Optional[Callable] = None
    options: Optional[List[Any]] = None
    
    def validate(self, value: Any) -> bool:
        """パラメータ値の検証"""
        # 必須チェック
        if self.required and value is None:
            return False
        
        # 型チェック
        if value is not None:
            if self.type == ParameterType.STRING and not isinstance(value, str):
                return False
            elif self.type == ParameterType.NUMBER and not isinstance(value, (int, float)):
                return False
            elif self.type == ParameterType.BOOLEAN and not isinstance(value, bool):
                return False
            elif self.type == ParameterType.LIST and not isinstance(value, list):
                return False
            elif self.type == ParameterType.DICT and not isinstance(value, dict):
                return False
        
        # オプションチェック
        if self.options and value not in self.options:
            return False
        
        # カスタム検証
        if self.validation and not self.validation(value):
            return False
        
        return True


@dataclass
class RecipeStep:
    """レシピのステップ定義"""
    step_id: str
    name: str
    description: str
    operation: str  # SQL, Python, Visualization等
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    output_schema: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式に変換"""
        return {
            'step_id': self.step_id,
            'name': self.name,
            'description': self.description,
            'operation': self.operation,
            'parameters': self.parameters,
            'dependencies': self.dependencies,
            'output_schema': self.output_schema
        }


class AnalysisRecipe(ABC):
    """分析レシピの基底クラス"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.parameters: List[RecipeParameter] = []
        self.steps: List[RecipeStep] = []
        self.metadata: Dict[str, Any] = {}
        self._initialize()
    
    @abstractmethod
    def _initialize(self):
        """レシピの初期化（パラメータとステップの定義）"""
        pass
    
    @abstractmethod
    def generate_sql(self, params: Dict[str, Any]) -> str:
        """SQLクエリの生成"""
        pass
    
    @abstractmethod
    def suggest_visualization(self, data: Any) -> Dict[str, Any]:
        """推奨される可視化の提案"""
        pass
    
    def validate_parameters(self, params: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """パラメータの検証"""
        errors = []
        
        for param_def in self.parameters:
            param_value = params.get(param_def.name)
            
            # デフォルト値の適用
            if param_value is None and param_def.default_value is not None:
                params[param_def.name] = param_def.default_value
                param_value = param_def.default_value
            
            # 検証
            if not param_def.validate(param_value):
                errors.append(f"Invalid parameter '{param_def.name}': {param_value}")
        
        return len(errors) == 0, errors
    
    def get_required_tables(self) -> List[str]:
        """必要なテーブルのリストを返す"""
        tables = []
        for step in self.steps:
            if 'table' in step.parameters:
                tables.append(step.parameters['table'])
        return list(set(tables))
    
    def get_execution_plan(self) -> List[RecipeStep]:
        """実行計画（ステップの順序）を返す"""
        # 依存関係に基づいてトポロジカルソート
        sorted_steps = []
        visited = set()
        
        def visit(step_id: str):
            if step_id in visited:
                return
            
            step = next((s for s in self.steps if s.step_id == step_id), None)
            if not step:
                return
            
            for dep in step.dependencies:
                visit(dep)
            
            visited.add(step_id)
            sorted_steps.append(step)
        
        for step in self.steps:
            visit(step.step_id)
        
        return sorted_steps
    
    def export_recipe(self, format: str = 'json') -> str:
        """レシピのエクスポート"""
        recipe_data = {
            'name': self.name,
            'description': self.description,
            'parameters': [
                {
                    'name': p.name,
                    'type': p.type.value,
                    'description': p.description,
                    'required': p.required,
                    'default': p.default_value,
                    'options': p.options
                }
                for p in self.parameters
            ],
            'steps': [step.to_dict() for step in self.steps],
            'metadata': self.metadata
        }
        
        if format == 'json':
            return json.dumps(recipe_data, indent=2, ensure_ascii=False)
        elif format == 'yaml':
            import yaml
            return yaml.dump(recipe_data, allow_unicode=True, default_flow_style=False)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def clone(self, new_name: str) -> 'AnalysisRecipe':
        """レシピのクローンを作成"""
        cloned = self.__class__(new_name, self.description)
        cloned.parameters = self.parameters.copy()
        cloned.steps = self.steps.copy()
        cloned.metadata = self.metadata.copy()
        return cloned


class RecipeRegistry:
    """レシピレジストリ（レシピの管理）"""
    
    def __init__(self):
        self.recipes: Dict[str, AnalysisRecipe] = {}
    
    def register(self, recipe: AnalysisRecipe):
        """レシピを登録"""
        self.recipes[recipe.name] = recipe
    
    def get(self, name: str) -> Optional[AnalysisRecipe]:
        """レシピを取得"""
        return self.recipes.get(name)
    
    def list_recipes(self) -> List[str]:
        """登録されているレシピのリスト"""
        return list(self.recipes.keys())
    
    def search(self, keyword: str) -> List[AnalysisRecipe]:
        """キーワードでレシピを検索"""
        results = []
        keyword_lower = keyword.lower()
        
        for recipe in self.recipes.values():
            if (keyword_lower in recipe.name.lower() or 
                keyword_lower in recipe.description.lower()):
                results.append(recipe)
        
        return results
    
    def recommend_recipe(self, user_query: str, data_profile: Dict[str, Any]) -> Optional[AnalysisRecipe]:
        """ユーザークエリとデータプロファイルに基づいてレシピを推奨"""
        query_lower = user_query.lower()
        
        # キーワードマッチング
        keyword_scores = {}
        for name, recipe in self.recipes.items():
            score = 0
            
            # レシピ名との一致
            if recipe.name.lower() in query_lower:
                score += 10
            
            # 説明との一致
            for word in recipe.description.lower().split():
                if word in query_lower:
                    score += 1
            
            # メタデータキーワードとの一致
            for keyword in recipe.metadata.get('keywords', []):
                if keyword.lower() in query_lower:
                    score += 2
            
            if score > 0:
                keyword_scores[name] = score
        
        # データプロファイルとの適合性チェック
        compatibility_scores = {}
        for name, recipe in self.recipes.items():
            score = 0
            
            # 必要なテーブルが存在するか
            required_tables = recipe.get_required_tables()
            available_tables = set(data_profile.get('tables', []))
            if all(table in available_tables for table in required_tables):
                score += 5
            
            compatibility_scores[name] = score
        
        # 総合スコアの計算
        total_scores = {}
        for name in set(keyword_scores.keys()) | set(compatibility_scores.keys()):
            total_scores[name] = keyword_scores.get(name, 0) + compatibility_scores.get(name, 0)
        
        # 最高スコアのレシピを返す
        if total_scores:
            best_recipe_name = max(total_scores, key=total_scores.get)
            return self.recipes[best_recipe_name]
        
        return None


# グローバルレジストリ
recipe_registry = RecipeRegistry()