#!/bin/bash
# Shopsphere Standalone Project Setup & Run Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}🛍️  ShopSphere - Standalone Project Setup${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}\n"

# Check Python version
echo -e "${BLUE}🔍 Checking Python version...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.10+${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo -e "${GREEN}✅ Python ${PYTHON_VERSION} found${NC}\n"

# Create virtual environment if it doesn't exist
if [ ! -d "$PROJECT_ROOT/venv" ]; then
    echo -e "${BLUE}📦 Creating virtual environment...${NC}"
    python3 -m venv "$PROJECT_ROOT/venv"
    echo -e "${GREEN}✅ Virtual environment created${NC}\n"
else
    echo -e "${GREEN}✅ Virtual environment already exists${NC}\n"
fi

# Activate virtual environment
echo -e "${BLUE}🔌 Activating virtual environment...${NC}"
source "$PROJECT_ROOT/venv/bin/activate"
echo -e "${GREEN}✅ Virtual environment activated${NC}\n"

# Upgrade pip
echo -e "${BLUE}⬆️  Upgrading pip...${NC}"
pip install --upgrade pip > /dev/null 2>&1
echo -e "${GREEN}✅ pip upgraded${NC}\n"

# Install requirements
echo -e "${BLUE}📚 Installing dependencies...${NC}"
if [ -f "$SCRIPT_DIR/requirements.txt" ]; then
    pip install -r "$SCRIPT_DIR/requirements.txt"
    echo -e "${GREEN}✅ Dependencies installed${NC}\n"
else
    echo -e "${RED}❌ requirements.txt not found${NC}"
    exit 1
fi

# Check for .env file
echo -e "${BLUE}🔐 Checking Groq API configuration...${NC}"
if [ -z "$GROQ_API_KEY" ]; then
    echo -e "${YELLOW}⚠️  GROQ_API_KEY environment variable not set${NC}"
    
    if [ -f "$PROJECT_ROOT/.env" ]; then
        echo -e "${GREEN}✅ Found .env file, loading variables...${NC}"
        set -a
        source "$PROJECT_ROOT/.env"
        set +a
    else
        echo -e "${YELLOW}   Or create a .env file:${NC}"
        echo -e "${BLUE}   cp .env.example .env${NC}"
        echo -e "${BLUE}   # Then edit .env and add: GROQ_API_KEY=gsk_...${NC}\n"
    fi
else
    echo -e "${GREEN}✅ GROQ_API_KEY is set${NC}\n"
fi

# Run test environment script if available
if [ -f "$SCRIPT_DIR/test_env.py" ]; then
    echo -e "${BLUE}🧪 Running environment test...${NC}"
    python "$SCRIPT_DIR/test_env.py"
    echo ""
fi

# Display startup info
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}🚀 Starting ShopSphere Streamlit Application${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}\n"

echo -e "${YELLOW}📍 The app will be available at:${NC}"
echo -e "${BLUE}   http://localhost:8501${NC}\n"

echo -e "${YELLOW}💡 Tips:${NC}"
echo -e "   • Press Ctrl+C to stop the server"
echo -e "   • Changes to .py files will auto-reload"
echo -e "   • Check terminal for debug information"
echo -e "   • View usage stats in Settings → Usage Statistics\n"

# Launch Streamlit app
cd "$SCRIPT_DIR"
streamlit run streamlit_app.py --server.headless true

# Deactivate virtual environment on exit
deactivate 2>/dev/null || true
