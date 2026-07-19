"""
Imperial Reader - Extension Manager
Loads and manages extensions mimicking Tachiyomi/Mihon's repo.json system.
"""

import os
import sys
import json
import importlib.util
import requests
from typing import List, Dict, Optional
from dataclasses import dataclass

EXTENSIONS_DIR = os.path.expanduser("~/.imperial_reader/extensions")
REPO_CACHE_DIR = os.path.expanduser("~/.imperial_reader/repos")
os.makedirs(EXTENSIONS_DIR, exist_ok=True)
os.makedirs(REPO_CACHE_DIR, exist_ok=True)

@dataclass
class ExtensionInfo:
    name: str
    package: str
    version_code: int
    version_name: str
    lang: str
    sources: List[Dict]
    path: str = ""
    enabled: bool = True
    is_builtin: bool = False

class ExtensionManager:
    def __init__(self):
        self.extensions: Dict[str, ExtensionInfo] = {}
        self.loaded_sources: Dict[str, object] = {}
        self._load_builtin_extensions()
        self._load_user_extensions()

    def _load_builtin_extensions(self):
        builtin_dir = os.path.join(os.path.dirname(__file__), "../extensions")
        if os.path.exists(builtin_dir):
            for filename in os.listdir(builtin_dir):
                if filename.endswith(".py") and not filename.startswith("_"):
                    self._load_extension_file(os.path.join(builtin_dir, filename), builtin=True)

    def _load_user_extensions(self):
        for filename in os.listdir(EXTENSIONS_DIR):
            if filename.endswith(".py"):
                self._load_extension_file(os.path.join(EXTENSIONS_DIR, filename), builtin=False)

    def _load_extension_file(self, path: str, builtin: bool = False):
        try:
            spec = importlib.util.spec_from_file_location("ext_module", path)
            module = importlib.util.module_from_spec(spec)
            sys.modules["ext_module"] = module
            spec.loader.exec_module(module)

            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (isinstance(attr, type) and hasattr(attr, 'name') and hasattr(attr, 'base_url')):
                    instance = attr()
                    info = ExtensionInfo(
                        name=getattr(instance, 'name', attr_name),
                        package=f"imperial.extension.{instance.lang}.{attr_name.lower()}",
                        version_code=getattr(module, '__version_code__', 1),
                        version_name=getattr(module, '__version_name__', "1.0"),
                        lang=instance.lang,
                        sources=[{"name": instance.name, "id": instance.id}],
                        path=path, is_builtin=builtin
                    )
                    self.extensions[instance.id] = info
                    self.loaded_sources[instance.id] = instance
        except Exception as e:
            print(f"[!] Failed to load extension {path}: {e}")

    def add_repo(self, repo_url: str) -> bool:
        try:
            response = requests.get(repo_url, timeout=15)
            data = response.json()
            repo_name = data.get("meta", {}).get("name", "Unknown Repo")
            cache_file = os.path.join(REPO_CACHE_DIR, f"{self._sanitize_name(repo_name)}.json")
            with open(cache_file, 'w') as f:
                json.dump(data, f)
            for ext in data.get("extensions", []):
                self._install_python_extension(ext)
            return True
        except Exception as e:
            print(f"[!] Failed to add repo {repo_url}: {e}")
            return False

    def _install_python_extension(self, ext_data: Dict):
        try:
            apk_url = ext_data.get("apk", "")
            if apk_url.endswith(".py"):
                resp = requests.get(apk_url, timeout=30)
                filename = f"{ext_data['pkg'].split('.')[-1]}.py"
                filepath = os.path.join(EXTENSIONS_DIR, filename)
                with open(filepath, 'wb') as f:
                    f.write(resp.content)
                self._load_extension_file(filepath, builtin=False)
        except Exception as e:
            print(f"[!] Extension install failed: {e}")

    def _sanitize_name(self, name: str) -> str:
        return "".join(c if c.isalnum() else "_" for c in name)

    def get_source(self, source_id: str):
        return self.loaded_sources.get(source_id)

    def get_all_sources(self) -> List:
        return list(self.loaded_sources.values())

    def get_sources_by_lang(self, lang: str) -> List:
        return [s for s in self.loaded_sources.values() if s.lang == lang]

    def toggle_extension(self, source_id: str, enabled: bool):
        if source_id in self.extensions:
            self.extensions[source_id].enabled = enabled

ext_manager = ExtensionManager()
