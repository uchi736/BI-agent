"""
エラーハンドリングとロギングモジュール
"""

import logging
import sys
import traceback
from typing import Dict, Any, Optional, Callable
from functools import wraps
from datetime import datetime
import os


# ログディレクトリの作成
LOG_DIR = "logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)


class ErrorHandler:
    """エラーハンドリングクラス"""
    
    def __init__(self, logger_name: str = "bi_agent"):
        self.logger = self._setup_logger(logger_name)
        self.error_history = []
    
    def _setup_logger(self, name: str) -> logging.Logger:
        """ロガーのセットアップ"""
        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)
        
        # ファイルハンドラー
        log_file = os.path.join(LOG_DIR, f"{name}_{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # コンソールハンドラー（エラーのみ）
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.ERROR)
        
        # フォーマッター
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # ハンドラーを追加
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def handle_error(self, error: Exception, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """エラーを処理して標準化された応答を返す"""
        error_id = f"ERR_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        error_info = {
            'error_id': error_id,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'timestamp': datetime.now().isoformat(),
            'context': context or {}
        }
        
        # エラー履歴に追加
        self.error_history.append(error_info)
        
        # ログに記録
        self.logger.error(f"Error {error_id}: {error}", exc_info=True)
        if context:
            self.logger.error(f"Context: {context}")
        
        # ユーザーフレンドリーなメッセージを生成
        user_message = self._get_user_friendly_message(error)
        
        return {
            'success': False,
            'error': user_message,
            'error_id': error_id,
            'technical_details': str(error) if os.getenv('DEBUG') else None
        }
    
    def _get_user_friendly_message(self, error: Exception) -> str:
        """ユーザーフレンドリーなエラーメッセージを生成"""
        error_mappings = {
            'FileNotFoundError': 'ファイルが見つかりません',
            'PermissionError': 'アクセス権限がありません',
            'ConnectionError': 'データベースに接続できません',
            'ValueError': '入力値が正しくありません',
            'KeyError': '必要な情報が不足しています',
            'TimeoutError': '処理がタイムアウトしました',
            'MemoryError': 'メモリが不足しています',
            'ImportError': '必要なモジュールが見つかりません',
            'AttributeError': 'プログラムエラーが発生しました',
            'TypeError': 'データ型が正しくありません',
            'RuntimeError': '実行時エラーが発生しました',
            'SyntaxError': 'SQL構文にエラーがあります',
            'OperationalError': 'データベース操作でエラーが発生しました',
            'DataError': 'データ処理でエラーが発生しました',
            'IntegrityError': 'データ整合性エラーが発生しました',
            'ProgrammingError': 'SQLエラーが発生しました',
            'NotSupportedError': 'この操作はサポートされていません',
            'InternalError': '内部エラーが発生しました',
            'InterfaceError': 'インターフェースエラーが発生しました',
            'DatabaseError': 'データベースエラーが発生しました'
        }
        
        error_type = type(error).__name__
        base_message = error_mappings.get(error_type, 'エラーが発生しました')
        
        # 特定のエラーメッセージに対する追加処理
        error_str = str(error).lower()
        if 'api' in error_str or 'key' in error_str:
            return f"{base_message}。APIキーの設定を確認してください。"
        elif 'timeout' in error_str:
            return f"{base_message}。しばらく待ってから再試行してください。"
        elif 'connection' in error_str or 'connect' in error_str:
            return f"{base_message}。ネットワーク接続を確認してください。"
        elif 'not found' in error_str:
            return f"{base_message}。指定されたリソースが見つかりません。"
        elif 'permission' in error_str or 'denied' in error_str:
            return f"{base_message}。アクセス権限を確認してください。"
        elif 'column' in error_str or 'table' in error_str:
            return f"{base_message}。テーブルまたはカラムが存在しません。"
        
        return base_message
    
    def log_info(self, message: str, data: Any = None):
        """情報ログを記録"""
        self.logger.info(message)
        if data:
            self.logger.debug(f"Data: {data}")
    
    def log_warning(self, message: str, data: Any = None):
        """警告ログを記録"""
        self.logger.warning(message)
        if data:
            self.logger.debug(f"Data: {data}")
    
    def log_debug(self, message: str, data: Any = None):
        """デバッグログを記録"""
        self.logger.debug(message)
        if data:
            self.logger.debug(f"Data: {data}")
    
    def get_error_history(self, limit: int = 10) -> list:
        """エラー履歴を取得"""
        return self.error_history[-limit:]
    
    def clear_error_history(self):
        """エラー履歴をクリア"""
        self.error_history.clear()


def with_error_handling(handler: ErrorHandler = None):
    """エラーハンドリングデコレータ"""
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            error_handler = handler or ErrorHandler()
            try:
                return func(*args, **kwargs)
            except Exception as e:
                context = {
                    'function': func.__name__,
                    'args': str(args)[:100],  # 長すぎる場合は切り詰め
                    'kwargs': str(kwargs)[:100]
                }
                return error_handler.handle_error(e, context)
        return wrapper
    return decorator


# シングルトンインスタンス
_error_handler = None


def get_error_handler() -> ErrorHandler:
    """エラーハンドラーのシングルトンインスタンスを取得"""
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandler()
    return _error_handler