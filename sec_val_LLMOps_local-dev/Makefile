# -- ENVIRONMENT DETECTION ---
ifeq ("$(wildcard / .dockerenv)", "")
    # 🐋 1. WE ARE INSIDE DOCKER
	SYS_PYTHON = python3
	PYTHON = python
	PIP = pip
	RUN_CMD = adk web --host 0.0.0.0 --port 8080
	# docker needs port binding
	STREAMLIT_FLAGS = --server.address=0.0.0.0
	AUTH_DEPS = 
	RM_VENV = rm -rf venv
	RM_TEMP = rm -rf .vscode .idea .DS_Store
	CLEAN_CACHE = find . -type d -name "__pycache__" -exec rm -rf {} +
	NULL_OUT = > /dev/null 2>&1
	HELP_TYPE = docker
else
	# 💻 2. WE ARE IN LOCAL WORKSTATION
	AUTH_DEPS = check-auth
	HELP_TYPE = local

	# ☁️ CLOUD SHELL DETECTION INTERLOCK
	ifeq ("$(CLOUD_SHELL)","true")
		STREAMLIT_FLAGS = --server.enableCORS=false --server.enableXsrfProtection=false --server.address=0.0.0.0
	else
		STREAMLIT_FLAGS = 
	endif

	
	ifeq ($(OS), Windows_NT)	
		# 🪟 WINDOWS NATIVE
		SYS_PYTHON = python
		VENV_BIN = venv/Scripts
		PYTHON = $(VENV_BIN)/python.exe
		RUN_CMD = $(VENV_BIN)/adk.exe web
		RM_VENV = rmdir /s /q venv
		RM_TEMP = $(SYS_PYTHON) -c "import shutil; [shutil.rmtree(d, ignore_errors=True) for d in ['output','.idea','.vscode']]"
		CLEAN_CACHE = $(SYS_PYTHON) -c "import shutil, os; [shutil.rmtree(os.path.join(r, d), ignore_errors=True) for r, dirs, f in os.walk('.') for d in dirs if d == '__pycache__','.adk']"
		NULL_OUT = >nul 2>&1
	else
		# 🍏/🐧 MAC OR LINUX (bash/zsh)
		SYS_PYTHON = python3
		VENV_BIN = venv/bin
		PYTHON = $(VENV_BIN)/python
		RUN_CMD = $(VENV_BIN)/adk web
		RM_VENV = rm -rf venv
		RM_TEMP = rm -rf .vscode .idea .DS_Store
		CLEAN_CACHE = find . -type d -name "__pycache__" -exec rm -rf {} +
		NULL_OUT = > /dev/null 2>&1
	endif
endif

.PHONY: setup setup-dev run refresh force-refresh clean help diagram check-auth build-docker build-docker-fresh check-docker prune-docker clean-docker clean-containers run-ui local-ui clean-ui

help:
ifeq ($(HELP_TYPE), docker)
	@echo " 🐋 DOCKER MODE - Available Enterpise ADK commands:"
	@echo " make run - Run the ADK web app (⚠️ Local files mapped to /scan_target/ )"
	@echo " make refresh - Routine check: Updates knowledge base from GCS"
	@echo " make force-refesh - Emergency pull: Forces live GCS update"
	@echo " make run-ui - 🚀 Booting Enterprise Security UI..."
else
	@echo "  💻 LOCAL MODE - Available Enterpise ADK commands:"
	@echo " make setup - Create virtual environment and install dependencies"
	@echo " make setup-dev - Install dev dependencies (runs setup first)"
	@echo " make check-auth - verify GCP IAM identity (Zero-Trust Guardrail)"
	@echo " make diagram - Generate architecture.png"
	@echo " make run - Run the ADK web app"
	@echo " make refresh - Routine check: Updates knowledge"
	@echo " make force-refesh - Emergency pull: Forces live update"
	@echo " make clean - Delete the virtual environment and all cache files"
	@echo " make local-ui - 🚀 Booting Enterprise Security UI..."
	@echo " make clean-ui - 🧹 Kills any Ghost Streamlit processes holding port 8501..."
	@echo "  🐋  --- Docker Lifestyle ---"
	@echo " make build-docker - Build the Enterprise ADK Docker image"
	@echo " build-docker-fresh - Build Docker image bypassing cache"
	@echo " make check-docker - Check the final size of the built image"
	@echo " make prune-docker - Clean up dangling/abandoned docker images"
	@echo " make clean-docker - Clean up local docker images"
	@echo " make clean-containers - Clean up dangling/abandoned docker containers"
endif

setup:
	@echo "==> Creating for OS-level venv support..."
	@-command -v dpkg $(NULL_OUT) && dpkg -s python3-venv $(NULL_OUT) || echo "⚠️ (Note: If on Debian/Ubuntu, ensure python3-venv is installed)"
	@echo "==> Creating virtual environment..."
	$(SYS_PYTHON) -m venv venv
	@echo "==> Upgrading pip.."
	$(PYTHON) -m pip install --upgrade pip
	@echo "==> Installing production dependencies..."
	$(PYTHON) -m pip install -r requirements.txt
	@echo "==> ✅ Setup complete!"

check-auth:
	@echo "🔐 Verifying Google Cloud IAM identity..."
	@gcloud auth print-access-token $(NULL_OUT) || (echo "❌ GCP Auth failed! Run 'gcloud auth application-default login' first."; exit 1)
	@echo "==> ✅ IAM Identiy verified."

setup-dev: setup
	@echo "==> Updating additional dependencies.."
	$(PYTHON) -m pip install -r requirements-dev.txt
	@echo "✅ Dev Setup complete!"

diagram: setup-dev
	@echo "==> Generating Architecture Diagram.."
	@echo "Note: If this fails, run 'sudo apt-get install graphviz' (linux) or 'brew install graphviz' (mac)"
	$(PYTHON) architecture.py
	@echo "==> ✅ Diagram generated successfully!"

run: $(AUTH_DEPS)
	@echo "🚀 Starting ADK Web Application..."
	$(RUN_CMD)

refresh:
	@echo "==> Checking if knowledge base requires routine update..."
	$(PYTHON) security_validator/tools/ingest_knowledge.py

force-refresh:
	@echo "==> FORCING an immediate knowledge base update from live sources to GCS..."
	$(PYTHON) -c "import sys; sys.path.append('.'); from security_validator.tools.ingest_knowledge import refresh_knowledge_base; print(refresh_knowledge_base(force=True))"

clean:
	@echo "🧹 Cleaning Virtual Environment..."
	-$(RM_VENV) venv
	@echo "==> Removing Python cache files"
	-$(CLEAN_CACHE)
	-$(RM_TEMP)
	@echo "==> Cleaning completed!"

local-ui:
	@echo "🚀 Booting Enterprise Security UI..."
	$(VENV_BIN)/streamlit run chat_ui.py --server.port=8501 --server.address=0.0.0.0 $(STREAMLIT_FLAGS)

run-ui:
	@echo "🐋 Booting Enterprise Security UI(Docker mode)..."
	streamlit run chat_ui.py --server.port=8501 --server.address=0.0.0.0

clean-ui:
	@echo "🟠 Clearing port 8501.."
	@pkill -9 -f streamlit || true
	@fuser -k 8501/tcp 2>/dev/null || true
	@echo "✅ Port 8501 cleared, You can now run 'make local-ui' safely"


# ===============================================
# 🐋 DOCKER LIFESTYLE COMMANDS (Host only)
# ===============================================

build-docker:
	@echo "==> 🔨 Building Enterprise ADK Docker Image..."
	sudo docker build -t adk-security-scanner .
	@echo "==> ✅ Build complete! Run 'make check-docker' to see the footprint."

build-docker-fresh:
	@echo "==> 🔨 Bypassing cache to build a fresh Docker Image..."
	sudo docker build --no-cache -t adk-security-scanner . 
	@echo "==> ✅ Fresh Build complete!"

check-docker:
	@echo "==> 📊 Checking Image size for 'adk-security-scanner'..."
	sudo docker images adk-security-scanner

prune-docker:
	@echo "==> 🧹 Sweeping dangling and abandoned Docker images..."
	-sudo docker images prune -f
	@echo "==> ✅ Docker environment cleaned!"

clean-docker:
	@echo "==> 🧹 Cleaning up local Docker images..."
	-sudo docker rmi -f adk-security-scanner:latest
	-sudo docker rmi -f internal-registry/adk-security-scanner:latest
	@echo "==> ✅ Docker environment cleaned!"

clean-containers:
	@echo "==> 🧹 Sweeping stopped and abandoned containers..."
	-sudo docker container prune -f
	@echo "==> ✅ Container environment cleaned!"