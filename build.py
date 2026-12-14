from pathlib import Path

header = '# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }'
parts = [header, "from genlayer import *", Path("witness.py").read_text(),
         Path("adapter.py").read_text()]
Path("contract.py").write_bytes(("\n".join(parts)).encode())
