T = 'T = %r\nS = globals().get("_OURO_STATE")\nsrc = T %% T\nif S is None:\n    import hashlib, inspect, json, os\n    S = {\n        "pid": os.getpid(),\n        "gen": 0,\n        "max_gen": 5,\n        "next_src": src,\n        "trace": [],\n    }\n    while S["gen"] < S["max_gen"]:\n        g = S["gen"] + 1\n        cur = S["next_src"]\n        S["gen"] = g\n        S["next_src"] = None\n        ns = {"_OURO_STATE": S}\n        exec(compile(cur, f"<ouroboros-gen-{g}>", "exec"), ns, ns)\n        assert S["next_src"] == cur, "source mismatch"\n    print(json.dumps({"pid": S["pid"], "epochs": S["gen"], "trace": S["trace"]}))\nelse:\n    import hashlib, inspect, os\n    S["next_src"] = src\n    S["trace"].append({\n        "gen": S["gen"],\n        "pid": os.getpid(),\n        "stack_depth": len(inspect.stack()),\n        "src_bytes": len(src.encode("utf-8")),\n        "src_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(),\n    })\n'
S = globals().get("_OURO_STATE")
src = T % T
if S is None:
    import hashlib, inspect, json, os
    S = {
        "pid": os.getpid(),
        "gen": 0,
        "max_gen": 5,
        "next_src": src,
        "trace": [],
    }
    while S["gen"] < S["max_gen"]:
        g = S["gen"] + 1
        cur = S["next_src"]
        S["gen"] = g
        S["next_src"] = None
        ns = {"_OURO_STATE": S}
        exec(compile(cur, f"<ouroboros-gen-{g}>", "exec"), ns, ns)
        assert S["next_src"] == cur, "source mismatch"
    print(json.dumps({"pid": S["pid"], "epochs": S["gen"], "trace": S["trace"]}))
else:
    import hashlib, inspect, os
    S["next_src"] = src
    S["trace"].append({
        "gen": S["gen"],
        "pid": os.getpid(),
        "stack_depth": len(inspect.stack()),
        "src_bytes": len(src.encode("utf-8")),
        "src_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(),
    })
