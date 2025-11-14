# ==============================
# 🧠 PROJECT STRUCTURE VARIABLES
# ==============================
FRONTEND_DIR := frontend
BACKEND_DIR := backend

# Detect OS type
UNAME_S := $(shell uname -s)

# Accept runtime environment variables
export GENAI_API_KEY

# Detect OS: Windows vs macOS/Linux
ifeq ($(OS),Windows_NT)
    PYTHON = python
    PIP = venv/Scripts/pip.exe
    UVICORN = venv/Scripts/uvicorn.exe
else
    # macOS or Linux
    PYTHON = python3
    PIP = venv/bin/pip
    UVICORN = venv/bin/uvicorn
endif

PACKAGE_MANAGER := npm

# Default target
.DEFAULT_GOAL := help

# ===========================
# FRONTEND TASKS
# ===========================
frontend-install:
	@echo "Installing frontend dependencies..."
	cd $(FRONTEND_DIR) && $(PACKAGE_MANAGER) install

frontend-build:
	@echo "Building frontend..."
	cd $(FRONTEND_DIR) && $(PACKAGE_MANAGER) run build

frontend-dev:
	@echo "Starting frontend dev server..."
	cd $(FRONTEND_DIR) && $(PACKAGE_MANAGER) run dev

frontend-clean:
	@echo "Cleaning frontend..."
	cd $(FRONTEND_DIR) && rm -rf node_modules
	cd $(FRONTEND_DIR) && $(PACKAGE_MANAGER) install

# ===========================
# BACKEND TASKS
# ===========================
backend-install:
	@echo "Creating virtual environment..."
	cd $(BACKEND_DIR) && $(PYTHON) -m venv venv
	@echo "Upgrading pip..."
	cd $(BACKEND_DIR) && $(PYTHON) -m pip install --upgrade pip
	@echo "Installing backend dependencies..."
	cd $(BACKEND_DIR) && $(PIP) install -r requirements.txt
	@echo "Backend dependencies installed!"

backend-run:
	@echo "Starting FastAPI backend..."
	cd $(BACKEND_DIR) && GENAI_API_KEY=$(GENAI_API_KEY) $(UVICORN) main:app --reload

backend-freeze:
	@echo "Freezing backend dependencies..."
	cd $(BACKEND_DIR) && $(PIP) freeze > requirements.txt

backend-clean:
	@echo "🧹 Removing backend virtual environment..."
	if [ -d "$(BACKEND_DIR)/venv" ]; then rm -rf $(BACKEND_DIR)/venv; fi

backend-test:
	@echo "🧪 Running backend tests..."
	cd $(BACKEND_DIR) && $(PYTHON) -m pytest -v models/tests/

# ===========================
# 🚀 FULL STACK TASKS
# ===========================
install: backend-install frontend-install
	@echo "All dependencies installed!"

run: frontend-build
	@echo "Starting full stack app..."
	cd $(BACKEND_DIR) && GENAI_API_KEY=$(GENAI_API_KEY) $(UVICORN) main:app --reload

clean: backend-clean frontend-clean
	@echo "🧹 Cleaned both frontend and backend!"

# ===========================
# HELP
# ===========================
help:
	@echo ""
	@echo "Full Stack Makefile Commands"
	@echo ""
	@echo "Frontend:"
	@echo "  make frontend-install   - Install frontend dependencies"
	@echo "  make frontend-build     - Build frontend"
	@echo "  make frontend-dev       - Run frontend dev server"
	@echo "  make frontend-clean     - Clean frontend"
	@echo ""
	@echo "Backend:"
	@echo "  make backend-install    - Setup backend venv & install deps"
	@echo "  make backend-run        - Run FastAPI backend"
	@echo "  make backend-test       - Run backend tests"
	@echo "  make backend-clean      - Clean backend venv"
	@echo ""
	@echo "Full Stack:"
	@echo "  make install            - Install both frontend & backend"
	@echo "  make build              - Build frontend and copy to backend/static"
	@echo "  make run                - Run full stack app"
	@echo "  make clean              - Clean both frontend & backend"
	@echo ""

