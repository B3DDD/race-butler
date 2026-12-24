"""执行 python scripts/seed_demo.py 或 python -m app.seed 初始化演示数据。"""

if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.seed import seed_demo

    seed_demo()
