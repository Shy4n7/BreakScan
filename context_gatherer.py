"""
context_gatherer.py — Repository Context Gatherer for BreakScan

Scans a repository, builds dependency maps, and gathers context for AI-powered
impact analysis. Uses only Python standard library.
"""

import os
import ast
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional


# Directories and files to ignore during scanning
IGNORE_PATTERNS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv",
    "build", "dist", ".pytest_cache", ".mypy_cache", "htmlcov",
    ".tox", ".eggs"
}


def should_ignore(path: str) -> bool:
    """Check if a path, relative to the repo root, should be ignored."""
    path_parts = Path(path).parts
    for part in path_parts:
        if part in IGNORE_PATTERNS or part.endswith('.egg-info') or (part.startswith('.') and part != '.bob'):
            return True
    return False


def scan_repository(repo_path: str) -> List[str]:
    """
    Scan repository and return list of all non-ignored files.
    
    Args:
        repo_path: Root directory of the repository
        
    Returns:
        List of relative file paths
    """
    files = []
    repo_path = os.path.abspath(repo_path)
    
    for root, dirs, filenames in os.walk(repo_path):
        # Remove ignored directories from dirs list (modifies in-place)
        dirs[:] = [d for d in dirs if not should_ignore(os.path.relpath(os.path.join(root, d), repo_path))]
        
        for filename in filenames:
            full_path = os.path.join(root, filename)
            rel_path = os.path.relpath(full_path, repo_path)
            if not should_ignore(rel_path):
                files.append(rel_path)
    
    return sorted(files)


def parse_python_imports(file_path: str, repo_root: str) -> Set[str]:
    """
    Parse Python file and extract imported modules that exist in the repo.
    
    Args:
        file_path: Absolute path to Python file
        repo_root: Root directory of the repository
        
    Returns:
        Set of relative paths to imported files within the repo
    """
    imports = set()
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            tree = ast.parse(f.read(), filename=file_path)
    except (SyntaxError, UnicodeDecodeError, FileNotFoundError):
        return imports
    
    for node in ast.walk(tree):
        module_names = []
        
        if isinstance(node, ast.Import):
            # import module
            module_names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            # from module import something
            if node.module:
                module_names = [node.module]
        
        # Convert module names to file paths
        for module_name in module_names:
            # Convert module.submodule to module/submodule.py
            module_path = module_name.replace('.', os.sep)
            
            # Try both .py file and __init__.py in directory
            possible_paths = [
                os.path.join(repo_root, f"{module_path}.py"),
                os.path.join(repo_root, module_path, "__init__.py"),
            ]
            
            for possible_path in possible_paths:
                if os.path.exists(possible_path):
                    rel_path = os.path.relpath(possible_path, repo_root)
                    imports.add(rel_path)
                    break
    
    return imports


def build_dependency_map(repo_path: str, python_files: List[str]) -> Dict[str, Dict[str, Set[str]]]:
    """
    Build a dependency map for all Python files in the repository.
    
    Args:
        repo_path: Root directory of the repository
        python_files: List of relative paths to Python files
        
    Returns:
        Dict mapping file paths to their dependencies:
        {
            "file.py": {
                "imports": {"dep1.py", "dep2.py"},
                "imported_by": {"user1.py", "user2.py"}
            }
        }
    """
    dep_map = {}
    repo_path = os.path.abspath(repo_path)
    
    # Initialize map for all Python files
    for py_file in python_files:
        dep_map[py_file] = {"imports": set(), "imported_by": set()}
    
    # Build imports relationships
    for py_file in python_files:
        full_path = os.path.join(repo_path, py_file)
        imports = parse_python_imports(full_path, repo_path)
        dep_map[py_file]["imports"] = imports
        
        # Update imported_by for each imported file
        for imported_file in imports:
            if imported_file in dep_map:
                dep_map[imported_file]["imported_by"].add(py_file)
    
    return dep_map


def find_related_tests(target_file: str, all_files: List[str]) -> List[str]:
    """
    Find test files related to the target file.
    
    Args:
        target_file: Relative path to target file
        all_files: List of all files in repository
        
    Returns:
        List of test file paths
    """
    tests = []
    
    # Extract module name from target file
    # e.g., "lib/predict_forecast.py" -> "predict_forecast"
    target_name = Path(target_file).stem
    
    # Look for test files matching patterns
    test_patterns = [
        f"test_{target_name}.py",
        f"{target_name}_test.py",
        f"test_{target_name}_",  # test_predict_forecast_pbt.py
    ]
    
    for file_path in all_files:
        filename = os.path.basename(file_path)
        # Check if it's in a tests directory and matches patterns
        if "test" in file_path.lower():
            for pattern in test_patterns:
                if pattern in filename:
                    tests.append(file_path)
                    break
    
    return sorted(tests)


def read_file_safe(file_path: str, max_chars: Optional[int] = None) -> str:
    """
    Safely read file content with optional truncation.
    
    Args:
        file_path: Path to file
        max_chars: Maximum characters to read (None for no limit)
        
    Returns:
        File content (possibly truncated)
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if max_chars and len(content) > max_chars:
                return content[:max_chars] + f"\n\n... (truncated, {len(content) - max_chars} more chars)"
            return content
    except (FileNotFoundError, UnicodeDecodeError, PermissionError) as e:
        return f"[Error reading file: {e}]"


def read_agents_rules(repo_path: str) -> str:
    """
    Read AGENTS.md and all .bob/rules-*/ files.
    
    Args:
        repo_path: Root directory of the repository
        
    Returns:
        Combined content of all agent rules
    """
    rules_content = []
    repo_path = os.path.abspath(repo_path)
    
    # Read main AGENTS.md
    agents_md = os.path.join(repo_path, "AGENTS.md")
    if os.path.exists(agents_md):
        content = read_file_safe(agents_md, max_chars=3000)
        rules_content.append(f"=== AGENTS.md ===\n{content}")
    
    # Read .bob/rules-*/ files
    bob_dir = os.path.join(repo_path, ".bob")
    if os.path.exists(bob_dir):
        for rules_subdir in os.listdir(bob_dir):
            if rules_subdir.startswith("rules-"):
                rules_path = os.path.join(bob_dir, rules_subdir)
                if os.path.isdir(rules_path):
                    for filename in os.listdir(rules_path):
                        if filename.endswith(".md"):
                            file_path = os.path.join(rules_path, filename)
                            content = read_file_safe(file_path, max_chars=2000)
                            rules_content.append(f"=== .bob/{rules_subdir}/{filename} ===\n{content}")
    
    return "\n\n".join(rules_content) if rules_content else "[No AGENTS.md or .bob/rules-*/ files found]"


def gather_context(repo_path: str, target_file: Optional[str] = None) -> str:
    """
    Gather complete repository context for impact analysis.
    
    Args:
        repo_path: Root directory of the repository
        target_file: Optional relative path to target file being changed
        
    Returns:
        Formatted context string for AI analysis
    """
    repo_path = os.path.abspath(repo_path)
    output = []
    
    # Header
    output.append("=== REPO CONTEXT ===")
    output.append(f"Target File: {target_file if target_file else 'not specified'}")
    output.append(f"Repo Root: {repo_path}")
    output.append("")
    
    # Scan file tree
    all_files = scan_repository(repo_path)
    python_files = [f for f in all_files if f.endswith('.py')]
    
    output.append("FILE TREE:")
    for file_path in all_files:
        output.append(f"  {file_path}")
    output.append("")
    
    # Build dependency map
    dep_map = build_dependency_map(repo_path, python_files)
    
    # Target file analysis
    if target_file:
        target_file_norm = target_file.replace('\\', '/')
        
        # Find matching file (handle path separators)
        matching_files = [f for f in python_files if f.replace('\\', '/') == target_file_norm]
        
        if matching_files:
            target_file = matching_files[0]
            deps = dep_map.get(target_file, {"imports": set(), "imported_by": set()})
            related_tests = find_related_tests(target_file, all_files)
            
            output.append("DEPENDENCY MAP (target file only):")
            output.append(f"Imports: {', '.join(sorted(deps['imports'])) if deps['imports'] else 'none'}")
            output.append(f"Imported By: {', '.join(sorted(deps['imported_by'])) if deps['imported_by'] else 'none'}")
            output.append(f"Related Tests: {', '.join(related_tests) if related_tests else 'none'}")
            output.append("")
        else:
            output.append("DEPENDENCY MAP (target file only):")
            output.append(f"[Target file '{target_file}' not found in repository]")
            output.append("")
    else:
        output.append("DEPENDENCY MAP (target file only):")
        output.append("[No target file specified]")
        output.append("")
    
    # AGENTS.md rules
    rules = read_agents_rules(repo_path)
    output.append("AGENTS.MD RULES:")
    output.append(rules)
    output.append("")
    
    # Target file content
    if target_file and target_file in python_files:
        target_path = os.path.join(repo_path, target_file)
        content = read_file_safe(target_path)
        output.append("TARGET FILE CONTENT:")
        output.append(f"--- {target_file} ---")
        output.append(content)
        output.append("")
        
        # Direct dependent contents
        deps = dep_map.get(target_file, {"imports": set(), "imported_by": set()})
        if deps["imported_by"]:
            output.append("DIRECT DEPENDENT CONTENTS:")
            for dep_file in sorted(deps["imported_by"]):
                dep_path = os.path.join(repo_path, dep_file)
                content = read_file_safe(dep_path, max_chars=2000)
                output.append(f"--- {dep_file} ---")
                output.append(content)
                output.append("")
    else:
        output.append("TARGET FILE CONTENT:")
        output.append("[No target file specified or file not found]")
        output.append("")
        output.append("DIRECT DEPENDENT CONTENTS:")
        output.append("[No target file specified]")
        output.append("")
    
    return "\n".join(output)


def main():
    """CLI entry point for context_gatherer.py"""
    # Set stdout to UTF-8 encoding to handle Unicode characters
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', newline='\n')
    
    if len(sys.argv) < 2:
        print("Usage: python context_gatherer.py <repo_path> [target_file]", file=sys.stderr)
        print("", file=sys.stderr)
        print("Example:", file=sys.stderr)
        print("  python context_gatherer.py . lib/predict_forecast.py", file=sys.stderr)
        sys.exit(1)
    
    repo_path = sys.argv[1]
    target_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    if not os.path.exists(repo_path):
        print(f"Error: Repository path '{repo_path}' does not exist", file=sys.stderr)
        sys.exit(1)
    
    context = gather_context(repo_path, target_file)
    print(context)


if __name__ == "__main__":
    main()

# Made with Bob
