# Detect OS type
UNAME_S := $(shell uname -s)

ifeq ($(OS),Windows_NT)
    PYTHON = python
    PIP = venv/Scripts/pip.exe
    UVICORN = venv/Scripts/uvicorn.exe
else ifeq ($(UNAME_S),Linux)
    PYTHON = python3
    PIP = venv/bin/pip
    UVICORN = venv/bin/uvicorn
else ifeq ($(UNAME_S),Darwin)
    PYTHON = python3
    PIP = venv/bin/pip
    UVICORN = venv/bin/uvicorn
endif

install:
	@echo "📦 Creating virtual environment..."
	$(PYTHON) -m venv venv
	@echo "Upgrading pip..."
	$(PYTHON) -m pip install --upgrade pip
	@echo "Installing dependencies..."
	$(PIP) install -r requirements.txt
	@echo "✅ Dependencies installed!"


run:
	@echo "🚀 Starting FastAPI app..."
	$(UVICORN) main:app --reload

freeze:
	@echo "🧊 Freezing dependencies..."
	$(PIP) freeze > requirements.txt
	@echo "✅ requirements.txt updated!"

clean:
	@echo "🧹 Removing virtual environment..."
	if [ -d "venv" ]; then rm -rf venv; fi
	@echo "✅ Virtual environment removed!"

test:
	@echo "🧪 Running tests..."
	$(PYTHON) -m pytest -v models/tests/
