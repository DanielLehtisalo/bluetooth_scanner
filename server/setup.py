import os
import subprocess
import sys
import venv
import shutil
import json

VENV_DIR = "venv"

def main():
    if not os.path.exists(VENV_DIR):
        print(f"Creating virtual environment in '{VENV_DIR}'")
        venv.create(VENV_DIR, with_pip=True)
    else:
        print(f"Virtual environment '{VENV_DIR}' already exists.")

    if os.name == "nt":  # Windows
        venv_python = os.path.join(VENV_DIR, "Scripts", "python.exe")
    else:  # macOS and Linux
        venv_python = os.path.join(VENV_DIR, "bin", "python")

    if os.path.exists("requirements.txt"):
        print("Installing dependencies from requirements.txt...")
        subprocess.run(
            [venv_python, "-m", "pip", "install", "-r", "requirements.txt"],
            check=True,
        )
        print("\nDependencies installed complete.")
    else:
        print("No requirements.txt found. Skipping package installation.")
    print("Setup completed.")

if __name__ == "__main__":
    main()