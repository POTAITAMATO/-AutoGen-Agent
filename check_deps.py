try:
    import fastapi
    import openai
    import uvicorn
    import jinja2
    print("ALL_OK")
except ImportError as e:
    print(f"MISSING: {e}")
