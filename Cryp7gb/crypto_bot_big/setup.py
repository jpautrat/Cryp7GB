from setuptools import setup, find_packages

setup(
    name="crypto_trading_system",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "fastapi",
        "uvicorn",
        "aiohttp",
        "aiokafka",
        "numpy",
        "pandas",
        "torch",
        "scikit-learn",
        "matplotlib",
        "python-dotenv",
        "pydantic",
        "aiodns",
        "asyncio",
    ],
)
