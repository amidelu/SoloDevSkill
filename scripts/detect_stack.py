#!/usr/bin/env python3
"""Detect a project's tech stack from manifests (no model tokens spent on discovery).

Usage: detect_stack.py [project_dir] [--json] [--depth N]

Prints a compact brief: every sub-project (monorepo aware) with language, frameworks, package
manager, state/routing hints, and the lint/test/build commands, plus existing AGENTS.md/CLAUDE.md/docs
and git state. The `tags` line feeds find_skills.py / search_registry.py.
"""
import argparse
import json
import os
import re
import subprocess
import sys

try:
    import tomllib
except ImportError:  # python < 3.11
    tomllib = None

SKIP_DIRS = {".git", "node_modules", "build", "dist", ".dart_tool", ".venv", "venv", "env", "__pycache__", "target",
             ".next", ".gradle", "Pods", ".idea", ".cache", "coverage", ".pub-cache", "vendor", ".turbo", ".claude",
             ".agent", ".agents", ".gemini"}
MANIFESTS = {"pubspec.yaml", "package.json", "pyproject.toml", "requirements.txt", "Cargo.toml", "go.mod", "pom.xml",
             "build.gradle", "build.gradle.kts", "Gemfile", "composer.json", "Package.swift", "mix.exs", "deno.json",
             "setup.py", "Pipfile"}


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def has(d, *names):
    return any(os.path.exists(os.path.join(d, n)) for n in names)


def find_manifests(root, depth):
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        level = 0 if rel == "." else rel.count(os.sep) + 1
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")] if level < depth else []
        if "pubspec.yaml" in filenames:  # android/ios/... are Flutter's native shells, not separate projects
            dirnames[:] = [d for d in dirnames if d not in ("android", "ios", "macos", "windows", "linux", "web")]
        names = [f for f in filenames if f in MANIFESTS or f.endswith((".csproj", ".sln"))]
        if names:
            found.append((dirpath, names))
    return found


def pick(deps, table):
    return list(dict.fromkeys(label for key, label in table if any(d == key or d.startswith(key) for d in deps)))


# ---- per-ecosystem detectors --------------------------------------------------------------------------------
def flutter_project(d):
    t = read(os.path.join(d, "pubspec.yaml"))
    deps = set(re.findall(r"^\s{2}([a-z0-9_]+):", t, re.M))
    flutter = "flutter" in deps or re.search(r"^\s+sdk:\s*flutter", t, re.M) is not None
    p = {"language": "Dart", "framework": "Flutter" if flutter else "Dart", "ui": flutter}
    p["state"] = pick(deps, [("flutter_riverpod", "Riverpod"), ("riverpod", "Riverpod"), ("flutter_bloc", "BLoC"),
                             ("bloc", "BLoC"), ("provider", "Provider"), ("get", "GetX"), ("mobx", "MobX"),
                             ("stacked", "Stacked"), ("signals", "Signals")])
    p["routing"] = pick(deps, [("go_router", "go_router"), ("auto_route", "auto_route"), ("beamer", "beamer")])
    p["libs"] = pick(deps, [("dio", "dio"), ("http", "http"), ("drift", "drift"), ("hive", "hive"), ("isar", "isar"),
                            ("freezed", "freezed"), ("json_serializable", "json_serializable"),
                            ("get_it", "get_it"), ("injectable", "injectable"), ("firebase_core", "firebase"),
                            ("retrofit", "retrofit"), ("flutter_secure_storage", "secure_storage")])
    p["pm"] = "flutter pub" if flutter else "dart pub"
    cmd = "flutter" if flutter else "dart"
    p["cmds"] = {"install": f"{cmd} pub get", "lint": f"{cmd} analyze", "format": "dart format .",
                 "test": "flutter test" if flutter else "dart test"}
    if "build_runner" in deps:
        p["cmds"]["codegen"] = "dart run build_runner build --delete-conflicting-outputs"
    p["tests"] = "flutter_test" if flutter else "test"
    if "mocktail" in deps: p["tests"] += " + mocktail"
    if "mockito" in deps: p["tests"] += " + mockito"
    if os.path.isdir(os.path.join(d, "integration_test")): p["tests"] += " + integration_test"
    p["platforms"] = [x for x in ("android", "ios", "web", "macos", "windows", "linux") if os.path.isdir(os.path.join(d, x))]
    return p


def node_project(d):
    try:
        pkg = json.loads(read(os.path.join(d, "package.json")) or "{}")
    except json.JSONDecodeError:
        pkg = {}
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    ts = "typescript" in deps or has(d, "tsconfig.json")
    fw = pick(deps, [("next", "Next.js"), ("react-native", "React Native"), ("expo", "Expo"), ("react", "React"),
                     ("vue", "Vue"), ("nuxt", "Nuxt"), ("svelte", "Svelte"), ("@angular/core", "Angular"),
                     ("@nestjs/core", "NestJS"), ("express", "Express"), ("fastify", "Fastify"), ("hono", "Hono"),
                     ("electron", "Electron"), ("vite", "Vite"), ("astro", "Astro"), ("remix", "Remix")])
    ui = any(f in fw for f in ("Next.js", "React", "Vue", "Nuxt", "Svelte", "Angular", "React Native", "Expo", "Astro", "Remix"))
    pm = ("pnpm" if has(d, "pnpm-lock.yaml") else "yarn" if has(d, "yarn.lock") else "bun" if has(d, "bun.lockb", "bun.lock")
          else "npm")
    run = {"npm": "npm run", "pnpm": "pnpm", "yarn": "yarn", "bun": "bun run"}[pm]
    scripts = pkg.get("scripts", {})
    cmds = {"install": f"{pm} install"}
    for k in ("lint", "format", "typecheck", "test", "build", "dev"):
        if k in scripts: cmds[k] = f"{run} {k}"
    if "test" in scripts and pm == "npm": cmds["test"] = "npm test"
    tests = pick(deps, [("vitest", "vitest"), ("jest", "jest"), ("@playwright/test", "playwright"), ("cypress", "cypress"),
                        ("@testing-library", "testing-library"), ("mocha", "mocha")])
    return {"language": "TypeScript" if ts else "JavaScript", "framework": ", ".join(fw) or "Node.js", "ui": ui,
            "state": pick(deps, [("zustand", "Zustand"), ("@reduxjs/toolkit", "Redux Toolkit"), ("redux", "Redux"),
                                 ("mobx", "MobX"), ("jotai", "Jotai"), ("pinia", "Pinia"), ("@tanstack/react-query", "TanStack Query"),
                                 ("@ngrx", "NgRx")]),
            "routing": pick(deps, [("react-router", "react-router"), ("@tanstack/react-router", "TanStack Router"), ("vue-router", "vue-router")]),
            "libs": pick(deps, [("tailwindcss", "tailwind"), ("prisma", "prisma"), ("drizzle-orm", "drizzle"), ("typeorm", "typeorm"),
                                ("mongoose", "mongoose"), ("zod", "zod"), ("axios", "axios"), ("trpc", "trpc"), ("@supabase", "supabase"),
                                ("firebase", "firebase")]),
            "pm": pm, "cmds": cmds, "tests": " + ".join(tests) or "none detected", "platforms": []}


def python_project(d):
    text = read(os.path.join(d, "pyproject.toml"))
    reqs = read(os.path.join(d, "requirements.txt")) + read(os.path.join(d, "Pipfile"))
    deps_txt = text + "\n" + reqs
    if tomllib and text:
        try:
            data = tomllib.loads(text)
            parts = list(data.get("project", {}).get("dependencies", []))
            for g in data.get("dependency-groups", {}).values(): parts += [x for x in g if isinstance(x, str)]
            parts += list(data.get("tool", {}).get("poetry", {}).get("dependencies", {}))
            parts += list(data.get("tool", {}).get("poetry", {}).get("group", {}).get("dev", {}).get("dependencies", {}))
            deps_txt = "\n".join(parts) + "\n" + reqs + "\n" + " ".join(data.get("tool", {}).keys())
        except Exception:
            pass
    deps = set(re.findall(r"[A-Za-z][A-Za-z0-9_.-]*", deps_txt.lower()))
    pm = ("uv" if has(d, "uv.lock") or "[tool.uv]" in text else "poetry" if has(d, "poetry.lock") or "tool.poetry" in text
          else "pipenv" if has(d, "Pipfile") else "pip")
    pre = {"uv": "uv run ", "poetry": "poetry run ", "pipenv": "pipenv run ", "pip": ""}[pm]
    tests = [n for n in ("pytest", "unittest", "tox", "nox", "hypothesis") if n in deps]
    cmds = {"install": {"uv": "uv sync", "poetry": "poetry install", "pipenv": "pipenv install --dev", "pip": "pip install -r requirements.txt"}[pm],
            "test": f"{pre}pytest" if "pytest" in deps or not tests else f"{pre}python -m unittest"}
    if "ruff" in deps: cmds["lint"] = f"{pre}ruff check ."; cmds["format"] = f"{pre}ruff format ."
    elif "flake8" in deps: cmds["lint"] = f"{pre}flake8"
    if "mypy" in deps: cmds["typecheck"] = f"{pre}mypy ."
    elif "pyright" in deps: cmds["typecheck"] = f"{pre}pyright"
    fw = [l for k, l in (("fastapi", "FastAPI"), ("django", "Django"), ("flask", "Flask"), ("streamlit", "Streamlit"),
                         ("pytorch", "PyTorch"), ("torch", "PyTorch"), ("tensorflow", "TensorFlow"), ("pandas", "pandas"),
                         ("scrapy", "Scrapy"), ("celery", "Celery"), ("typer", "Typer"), ("click", "Click")) if k in deps]
    return {"language": "Python", "framework": ", ".join(dict.fromkeys(fw)) or "plain Python", "ui": "streamlit" in deps,
            "state": [], "routing": [],
            "libs": [l for k, l in (("sqlalchemy", "SQLAlchemy"), ("alembic", "alembic"), ("pydantic", "pydantic"),
                                    ("sqlmodel", "SQLModel"), ("httpx", "httpx"), ("requests", "requests"), ("asyncpg", "asyncpg")) if k in deps],
            "pm": pm, "cmds": cmds, "tests": " + ".join(tests) or "none detected", "platforms": []}


def simple_project(lang, framework, pm, cmds, tests, d=None, ui=False):
    return {"language": lang, "framework": framework, "ui": ui, "state": [], "routing": [], "libs": [], "pm": pm,
            "cmds": cmds, "tests": tests, "platforms": []}


def detect_dir(d, names):
    ps = []
    if "pubspec.yaml" in names: ps.append(flutter_project(d))
    if "package.json" in names: ps.append(node_project(d))
    if any(n in names for n in ("pyproject.toml", "requirements.txt", "setup.py", "Pipfile")): ps.append(python_project(d))
    if "Cargo.toml" in names:
        ps.append(simple_project("Rust", "Cargo", "cargo", {"install": "cargo fetch", "lint": "cargo clippy", "format": "cargo fmt",
                                                             "test": "cargo test", "build": "cargo build"}, "cargo test"))
    if "go.mod" in names:
        ps.append(simple_project("Go", "Go modules", "go", {"lint": "go vet ./...", "format": "gofmt -l .", "test": "go test ./...",
                                                             "build": "go build ./..."}, "go test"))
    if "pom.xml" in names:
        ps.append(simple_project("Java", "Maven", "mvn", {"build": "mvn package", "test": "mvn test"}, "JUnit (assumed)"))
    if any(n.startswith("build.gradle") for n in names):
        kt = "kotlin" in read(os.path.join(d, "build.gradle.kts")).lower() + read(os.path.join(d, "build.gradle")).lower()
        android = "com.android" in read(os.path.join(d, "build.gradle.kts")) + read(os.path.join(d, "build.gradle"))
        ps.append(simple_project("Kotlin" if kt else "Java", "Android" if android else "Gradle", "gradle",
                                 {"build": "./gradlew build", "test": "./gradlew test", "lint": "./gradlew lint" if android else "./gradlew check"},
                                 "JUnit (assumed)", ui=android))
    if "Package.swift" in names:
        ps.append(simple_project("Swift", "SwiftPM", "swift", {"build": "swift build", "test": "swift test"}, "XCTest"))
    if "Gemfile" in names:
        ps.append(simple_project("Ruby", "Rails" if "rails" in read(os.path.join(d, "Gemfile")) else "Ruby", "bundler",
                                 {"install": "bundle install", "test": "bundle exec rspec"}, "rspec/minitest"))
    if "composer.json" in names:
        ps.append(simple_project("PHP", "Laravel" if "laravel" in read(os.path.join(d, "composer.json")) else "PHP", "composer",
                                 {"install": "composer install", "test": "composer test"}, "PHPUnit"))
    if any(n.endswith(".csproj") for n in names):
        ps.append(simple_project("C#", ".NET", "dotnet", {"build": "dotnet build", "test": "dotnet test"}, "xUnit/NUnit (assumed)"))
    if "mix.exs" in names:
        ps.append(simple_project("Elixir", "Mix", "mix", {"install": "mix deps.get", "test": "mix test"}, "ExUnit"))
    return ps


def architecture_hint(d):
    """Folder-structure clues, so the model follows existing layering rather than inventing its own."""
    src = next((s for s in ("lib", "src", "app") if os.path.isdir(os.path.join(d, s))), None)
    if not src: return ""
    base = os.path.join(d, src)
    try:
        subs = sorted(x for x in os.listdir(base) if os.path.isdir(os.path.join(base, x)) and not x.startswith("."))
    except OSError:
        return ""
    if subs == ["src"]:
        src, base = src + "/src", os.path.join(base, "src")
        subs = sorted(x for x in os.listdir(base) if os.path.isdir(os.path.join(base, x)) and not x.startswith("."))
    return f"{src}/: " + ", ".join(subs[:14]) if subs else ""


def git_info(root):
    def run(*a):
        try:
            return subprocess.run(["git", "-C", root, *a], capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception:
            return ""
    if run("rev-parse", "--is-inside-work-tree") != "true": return None
    return {"branch": run("rev-parse", "--abbrev-ref", "HEAD"), "dirty_files": len([l for l in run("status", "--porcelain").splitlines() if l])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--depth", type=int, default=3)
    a = ap.parse_args()
    root, depth = os.path.abspath(a.project_dir), a.depth
    projects = []
    for d, names in find_manifests(root, depth):
        for p in detect_dir(d, names):
            p["path"] = os.path.relpath(d, root)
            p["arch"] = architecture_hint(d)
            projects.append(p)
    ctx = {"AGENTS.md": os.path.exists(os.path.join(root, "AGENTS.md")),
           "CLAUDE.md": has(root, "CLAUDE.md", os.path.join(".claude", "CLAUDE.md")),
           "docs/": os.path.isdir(os.path.join(root, "docs")), "README": has(root, "README.md", "README")}
    tags = []
    for p in projects:
        tags += [p["language"], p["framework"].split(", ")[0] if p["framework"] else "", *p["state"], *p["routing"][:1]]
        if p["framework"] == "Flutter": tags.append("dart")
        tags += p["framework"].split(", ")
    tags = list(dict.fromkeys(t.lower() for t in tags if t and t.lower() not in ("plain python", "node.js")))
    out = {"root": root, "projects": projects, "context_files": ctx, "git": git_info(root), "tags": tags,
           "kind": "monorepo/multi-project" if len(projects) > 1 else "single project" if projects else "no manifest found"}
    if a.json:
        print(json.dumps(out, indent=2)); return
    print(f"# Project stack brief: {root}\nKind: {out['kind']}")
    for p in projects:
        print(f"\n## {p['path']}  —  {p['language']} / {p['framework']}")
        print(f"- package manager: {p['pm']}")
        if p["state"]: print(f"- state management: {', '.join(p['state'])}")
        if p["routing"]: print(f"- routing: {', '.join(p['routing'])}")
        if p["libs"]: print(f"- notable libs: {', '.join(p['libs'])}")
        print(f"- has UI layer: {'yes' if p['ui'] else 'no'}" + (f"  (platforms: {', '.join(p['platforms'])})" if p["platforms"] else ""))
        print(f"- tests: {p['tests']}")
        print("- commands: " + "; ".join(f"{k}=`{v}`" for k, v in p["cmds"].items()))
        if p["arch"]: print(f"- layout: {p['arch']}")
    print("\n## Project context files")
    print("- " + ", ".join(f"{k}: {'present' if v else 'MISSING'}" for k, v in ctx.items()))
    if out["git"]: print(f"- git: branch `{out['git']['branch']}`, {out['git']['dirty_files']} uncommitted file(s)")
    print(f"\ntags: {','.join(tags)}")


if __name__ == "__main__":
    main()
