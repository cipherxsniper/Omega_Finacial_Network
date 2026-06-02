#!/usr/bin/env python3
import os
import json
import re
from typing import Dict, List, Set, Any
from pathlib import Path

class OmegaRepoScanner:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.inventory = {
            "ledger_engines": [],
            "orchestration_scripts": [],
            "telegram_bots": [],
            "sql_access_layers": [],
            "other_scripts": [],
            "configs": [],
            "docs": []
        }
        self.dependency_graph = {}
        self.pipeline_map = []

    def categorize_file(self, file_path: Path):
        name = file_path.name.lower()
        content = ""
        
        # Read a snippet for detection if it's a script
        if file_path.suffix in ['.py', '.sh', '.sql']:
            try:
                with open(file_path, 'r', errors='ignore') as f:
                    content = f.read(2000)
            except:
                pass

        # Detection Logic
        if "ledger" in name or "bank" in name or "balance" in name or "transaction" in name:
            self.inventory["ledger_engines"].append(str(file_path))
        elif "bot" in name or "telegram" in name:
            self.inventory["telegram_bots"].append(str(file_path))
        elif "run_" in name or "pipeline" in name or "launcher" in name or "daemon" in name:
            self.inventory["orchestration_scripts"].append(str(file_path))
        elif file_path.suffix == '.sql' or "psycopg2" in content or "sqlite3" in content:
            self.inventory["sql_access_layers"].append(str(file_path))
        elif file_path.suffix in ['.py', '.sh']:
            self.inventory["other_scripts"].append(str(file_path))
        elif file_path.suffix in ['.json', '.env', '.yaml', '.yml', '.csv']:
            self.inventory["configs"].append(str(file_path))
        elif file_path.suffix in ['.md', '.txt', '.pdf']:
            self.inventory["docs"].append(str(file_path))

    def build_dependencies(self, file_path: Path):
        if file_path.suffix != '.py':
            return

        try:
            with open(file_path, 'r', errors='ignore') as f:
                content = f.read()
            
            # Find imports
            imports = re.findall(r'^(?:from|import)\s+([\w\.]+)', content, re.MULTILINE)
            rel_path = str(file_path.relative_to(self.root_dir))
            self.dependency_graph[rel_path] = list(set(imports))
        except:
            pass

    def scan(self):
        if not self.root_dir.exists():
            print(f"Error: Directory {self.root_dir} not found.")
            return

        for root, dirs, files in os.walk(self.root_dir):
            # Skip hidden dirs and __pycache__
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
            
            for file in files:
                file_path = Path(root) / file
                self.categorize_file(file_path)
                self.build_dependencies(file_path)

        # Build simple pipeline map from orchestration scripts
        for script in self.inventory["orchestration_scripts"]:
            self.pipeline_map.append({
                "stage": Path(script).name,
                "path": script,
                "type": "orchestration"
            })

    def output_json(self):
        output = {
            "repository": str(self.root_dir),
            "inventory": self.inventory,
            "dependency_graph": self.dependency_graph,
            "pipeline_map": self.pipeline_map
        }
        print(json.dumps(output, indent=2))
        with open("omega_repo_intelligence.json", "w") as f:
            json.dump(output, f, indent=2)

def main():
    # Use the root directory as provided in the request
    # Since I'm in a sandbox and Omega-Production might not be physically present,
    # I'll default to the current dir or a specified path if it exists.
    target_dir = "/Omega-Production"
    if not os.path.exists(target_dir):
        # Fallback for demonstration if the directory doesn't exist in sandbox
        target_dir = "/home/ubuntu"
        
    scanner = OmegaRepoScanner(target_dir)
    scanner.scan()
    scanner.output_json()

if __name__ == "__main__":
    main()
