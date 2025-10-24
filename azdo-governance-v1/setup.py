#!/usr/bin/env python3
"""
Setup script for Azure DevOps Governance Platform v1.0
"""

import os
import sys
from pathlib import Path
from setuptools import setup, find_packages

# Read version
VERSION = "1.0.0"

# Read long description
with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

# Read requirements
with open("requirements.txt", "r", encoding="utf-8") as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="azdo-governance",
    version=VERSION,
    description="Azure DevOps Governance Analysis Platform",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Your Organization",
    author_email="governance@company.com",
    url="https://github.com/yourorg/azdo-governance",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "azdo-governance=src.main:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "Topic :: Software Development :: Quality Assurance",
        "Topic :: Office/Business :: Project Management",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    keywords="azure devops governance analysis metrics reporting",
)


def post_install():
    """Post-installation setup"""
    print("\n" + "="*60)
    print("Azure DevOps Governance Platform v1.0 - Installation")
    print("="*60)
    
    # Create required directories
    directories = ["data", "logs", "reports", "config"]
    for directory in directories:
        path = Path(directory)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            print(f"✓ Created directory: {directory}/")
    
    # Check for configuration
    config_file = Path("config/config.yaml")
    if not config_file.exists():
        print("\n⚠️  No configuration file found!")
        print("   Please create config/config.yaml or copy from config template")
    else:
        print("\n✓ Configuration file found")
    
    print("\n" + "="*60)
    print("Installation Complete!")
    print("="*60)
    print("\nNext steps:")
    print("1. Configure your Azure DevOps settings in config/config.yaml")
    print("2. Set your PAT token:")
    print("   - Development: export AZDO_PAT='your-token'")
    print("   - Production: Store in Azure Key Vault")
    print("3. Run the analysis:")
    print("   python -m src.main")
    print("\nFor detailed instructions, see README.md")
    print("="*60 + "\n")


if __name__ == "__main__":
    if "install" in sys.argv:
        setup()
        post_install()
    else:
        setup()
