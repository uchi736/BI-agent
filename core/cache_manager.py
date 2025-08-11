"""
キャッシュ管理モジュール
クエリ結果をキャッシュしてパフォーマンスを向上
"""

import hashlib
import json
import time
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import os
import pickle


class CacheManager:
    """キャッシュ管理クラス"""
    
    def __init__(self, cache_dir: str = ".cache", ttl_minutes: int = 60):
        """
        Args:
            cache_dir: キャッシュディレクトリ
            ttl_minutes: キャッシュの有効期限（分）
        """
        self.cache_dir = cache_dir
        self.ttl = timedelta(minutes=ttl_minutes)
        self.memory_cache = {}  # メモリキャッシュ
        
        # キャッシュディレクトリを作成
        if not os.path.exists(cache_dir):
            os.makedirs(cache_dir)
    
    def _get_cache_key(self, query: str) -> str:
        """クエリからキャッシュキーを生成"""
        return hashlib.md5(query.encode()).hexdigest()
    
    def get(self, query: str) -> Optional[Dict[str, Any]]:
        """キャッシュから結果を取得"""
        cache_key = self._get_cache_key(query)
        
        # メモリキャッシュをチェック
        if cache_key in self.memory_cache:
            cached = self.memory_cache[cache_key]
            if self._is_valid(cached):
                return cached['data']
        
        # ディスクキャッシュをチェック
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.pkl")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'rb') as f:
                    cached = pickle.load(f)
                    if self._is_valid(cached):
                        # メモリキャッシュに追加
                        self.memory_cache[cache_key] = cached
                        return cached['data']
                    else:
                        # 期限切れの場合は削除
                        os.remove(cache_file)
            except Exception:
                # キャッシュ読み込みエラーは無視
                pass
        
        return None
    
    def set(self, query: str, data: Dict[str, Any]):
        """結果をキャッシュに保存"""
        cache_key = self._get_cache_key(query)
        
        cached = {
            'data': data,
            'timestamp': datetime.now(),
            'query': query
        }
        
        # メモリキャッシュに保存
        self.memory_cache[cache_key] = cached
        
        # ディスクキャッシュに保存
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.pkl")
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(cached, f)
        except Exception:
            # キャッシュ書き込みエラーは無視
            pass
    
    def _is_valid(self, cached: Dict) -> bool:
        """キャッシュが有効かチェック"""
        if 'timestamp' not in cached:
            return False
        
        age = datetime.now() - cached['timestamp']
        return age < self.ttl
    
    def clear(self):
        """キャッシュをクリア"""
        self.memory_cache.clear()
        
        # ディスクキャッシュをクリア
        if os.path.exists(self.cache_dir):
            for file in os.listdir(self.cache_dir):
                if file.endswith('.pkl'):
                    try:
                        os.remove(os.path.join(self.cache_dir, file))
                    except Exception:
                        pass
    
    def get_stats(self) -> Dict[str, Any]:
        """キャッシュ統計を取得"""
        disk_files = []
        if os.path.exists(self.cache_dir):
            disk_files = [f for f in os.listdir(self.cache_dir) if f.endswith('.pkl')]
        
        return {
            'memory_entries': len(self.memory_cache),
            'disk_entries': len(disk_files),
            'cache_dir': self.cache_dir,
            'ttl_minutes': self.ttl.total_seconds() / 60
        }


# シングルトンインスタンス
_cache_manager = None


def get_cache_manager() -> CacheManager:
    """キャッシュマネージャーのシングルトンインスタンスを取得"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager