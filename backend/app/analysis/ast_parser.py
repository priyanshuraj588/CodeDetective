import ast
from pathlib import PurePosixPath


def module(path):
    return path[:-3].replace("/", ".").removesuffix(".__init__")


def parse(path, body):
    root = module(path)
    nodes = [
        {
            "id": root,
            "path": path,
            "start": 1,
            "end": max(1, len(body.splitlines())),
            "kind": "module",
        }
    ]
    refs = []
    aliases = {}
    try:
        tree = ast.parse(body)
    except (SyntaxError, ValueError, RecursionError) as exc:
        return {"nodes": nodes, "refs": [], "error": str(exc), "aliases": {}}

    stack = [(tree, 0)]
    count = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if count > 50000 or depth > 100:
            raise ValueError("AST complexity limit")
        stack.extend((child, depth + 1) for child in ast.iter_child_nodes(node))

    class Visitor(ast.NodeVisitor):
        scope = root

        def ref(self, target, kind, line):
            refs.append([self.scope, target, kind, line])

        def visit_Import(self, n):
            for item in n.names:
                if item.asname:
                    aliases[item.asname] = item.name
                self.ref(item.name, "IMPORTS", n.lineno)

        def visit_ImportFrom(self, n):
            parts = path[:-3].split("/")[: -n.level] if n.level else []
            if n.module:
                parts.append(n.module)
            for item in n.names:
                target = ".".join(parts + [item.name])
                aliases[item.asname or item.name] = target
                self.ref(target, "IMPORTS", n.lineno)

        def visit_Call(self, n):
            if isinstance(n.func, (ast.Name, ast.Attribute)):
                self.ref(ast.unparse(n.func), "CALLS", n.lineno)
            self.generic_visit(n)

        def definition(self, n):
            parent = self.scope
            name = parent + "." + n.name
            if any(x["id"] == name for x in nodes):
                name += f"@{n.lineno}"
            self.ref(name, "DEFINES", n.lineno)
            self.scope = name
            cls = isinstance(n, ast.ClassDef)
            kind = (
                "class"
                if cls
                else "method"
                if any(x["id"] == parent and x["kind"] == "class" for x in nodes)
                else "function"
            )
            decorators = [ast.unparse(d) for d in n.decorator_list]
            routes = []
            for d in n.decorator_list:
                if (
                    isinstance(d, ast.Call)
                    and isinstance(d.func, ast.Attribute)
                    and d.func.attr
                    in ("get", "post", "put", "patch", "delete", "route", "api_route")
                    and d.args
                    and isinstance(d.args[0], ast.Constant)
                ):
                    route = f"{d.func.attr.upper()} {d.args[0].value}"
                    routes.append(route)
                    self.ref("api:" + route, "EXPOSES_API", d.lineno)
            nodes.append(
                {
                    "id": name,
                    "path": path,
                    "start": min([n.lineno] + [d.lineno for d in n.decorator_list]),
                    "end": n.end_lineno,
                    "kind": kind,
                    "parameters": None if cls else ast.unparse(n.args),
                    "decorators": decorators,
                    "routes": routes,
                }
            )
            if cls:
                for base in n.bases:
                    self.ref(ast.unparse(base), "INHERITS", n.lineno)
            self.generic_visit(n)
            self.scope = parent

        visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = definition

    Visitor().visit(tree)
    return {"nodes": nodes, "refs": refs, "aliases": aliases, "error": None}


def is_test(path):
    p = PurePosixPath(path)
    return p.name.startswith("test_") or p.name.endswith("_test.py") or "tests" in p.parts
