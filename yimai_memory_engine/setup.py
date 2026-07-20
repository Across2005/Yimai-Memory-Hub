from setuptools import setup, find_packages

setup(
    name="yimai_memory_engine",
    version="0.1.0",
    description="Local self-evolving Agent memory system",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[],
    extras_require={"crypto": ["cryptography>=42.0"]},
)
