from pathlib import Path

header = """# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
from genlayer.types import Address
from genlayer.storage import TreeMap"""
parts = [header, Path("witness.py").read_text(),
         Path("adapter.py").read_text()]
Path("contract.py").write_bytes(("\n".join(parts)).encode())
