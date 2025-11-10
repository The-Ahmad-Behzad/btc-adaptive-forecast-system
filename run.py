#!/usr/bin/env python3
"""
Single command to run everything without Docker
Usage: python run.py
"""
import os
import sys
import subprocess
import time
import signal
import platform
import shutil
from pathlib import Path

# Colors for output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    CYAN = '\033[96m'
    RESET = '\033[0m'

def print_colored(text, color=Colors.RESET):
    """Print colored text (works on Windows 10+ with ANSI support)"""
    if platform.system() == 'Windows':
        # Enable ANSI colors on Windows
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except:
            pass
    print(f"{color}{text}{Colors.RESET}")

def check_mongodb():
    """Check if MongoDB is running"""
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', 27017))
        sock.close()
        return result == 0
    except:
        return False

def start_mongodb_docker():
    """Try to start MongoDB using Docker"""
    try:
        # Check if container already exists
        result = subprocess.run(
            ['docker', 'ps', '-a', '--filter', 'name=mongodb', '--format', '{{.Names}}'],
            capture_output=True, text=True, timeout=5
        )
        if 'mongodb' in result.stdout:
            # Container exists, start it
            subprocess.run(['docker', 'start', 'mongodb'], 
                         capture_output=True, timeout=10)
            print_colored("    ✓ Started existing MongoDB container", Colors.GREEN)
        else:
            # Create new container
            subprocess.run([
                'docker', 'run', '-d', '-p', '27017:27017',
                '--name', 'mongodb', 'mongo:6.0'
            ], capture_output=True, timeout=10)
            print_colored("    ✓ Started MongoDB in Docker", Colors.GREEN)
        time.sleep(3)
        return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False

def setup_env():
    """Create .env file if it doesn't exist"""
    env_file = Path('.env')
    if not env_file.exists():
        print_colored("[2/4] Creating .env file...", Colors.YELLOW)
        env_file.write_text("MONGO_URI=mongodb://localhost:27017/\nMONGO_DB=bitcoin_forecast\n")
        print_colored("    ✓ Created .env file", Colors.GREEN)

def setup_python():
    """Setup Python virtual environment"""
    venv_path = Path('venv')
    if not venv_path.exists():
        print_colored("[3/4] Setting up Python environment...", Colors.YELLOW)
        subprocess.run([sys.executable, '-m', 'venv', 'venv'], check=True)
        print_colored("    ✓ Created virtual environment", Colors.GREEN)
        # Wait a moment for venv to be fully created
        time.sleep(1)
    
    # Get Python executable path
    if platform.system() == 'Windows':
        python = Path('venv/Scripts/python.exe')
    else:
        python = Path('venv/bin/python')
    
    # Verify Python exists
    if not python.exists():
        print_colored(f"    ✗ Python not found at {python}", Colors.RED)
        raise FileNotFoundError(f"Python executable not found at {python}")
    
    # Install dependencies using python -m pip (more reliable)
    if not Path('venv/.installed').exists():
        print_colored("    Installing Python dependencies...", Colors.YELLOW)
        subprocess.run([str(python), '-m', 'pip', 'install', '-q', '-r', 'requirements.txt'], check=True)
        Path('venv/.installed').touch()
        print_colored("    ✓ Python dependencies installed", Colors.GREEN)
    
    return python

def setup_node():
    """Setup Node.js dependencies"""
    frontend_path = Path('frontend')
    node_modules = frontend_path / 'node_modules'
    
    # Find npm executable
    npm_cmd = shutil.which('npm')
    if not npm_cmd:
        print_colored("    ⚠ npm not found. Skipping Node.js setup.", Colors.YELLOW)
        print_colored("    Please install Node.js and run 'npm install' in the frontend directory", Colors.YELLOW)
        return
    
    if not node_modules.exists():
        print_colored("[4/4] Setting up Node environment...", Colors.YELLOW)
        if platform.system() == 'Windows':
            subprocess.run(['cmd', '/c', 'npm', 'install'], 
                          cwd=str(frontend_path), check=True,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run([npm_cmd, 'install'], 
                          cwd=str(frontend_path), check=True,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print_colored("    ✓ Node dependencies installed", Colors.GREEN)

def start_backend(python_exe):
    """Start backend server"""
    if platform.system() == 'Windows':
        return subprocess.Popen(
            [str(python_exe), '-m', 'backend.app'],
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
    else:
        return subprocess.Popen(
            [str(python_exe), '-m', 'backend.app'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

def start_frontend():
    """Start frontend server"""
    frontend_path = Path('frontend')
    
    # Check if node_modules exists
    if not (frontend_path / 'node_modules').exists():
        raise FileNotFoundError(
            "Frontend dependencies not installed. Run 'npm install' in the frontend directory first."
        )
    
    # Find npm executable
    npm_cmd = shutil.which('npm')
    if not npm_cmd:
        raise FileNotFoundError("npm not found. Please install Node.js and ensure it's in your PATH.")
    
    if platform.system() == 'Windows':
        # Use cmd.exe to run npm (more reliable on Windows)
        # Use /k to keep window open so we can see errors
        return subprocess.Popen(
            ['cmd', '/k', 'npm', 'run', 'dev'],
            cwd=str(frontend_path),
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
    else:
        return subprocess.Popen(
            [npm_cmd, 'run', 'dev'],
            cwd=str(frontend_path),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

def main():
    """Main function"""
    print_colored("========================================", Colors.CYAN)
    print_colored("Bitcoin Forecast - Starting All Services", Colors.CYAN)
    print_colored("========================================", Colors.CYAN)
    print()
    
    # Check MongoDB
    print_colored("[1/4] Checking MongoDB...", Colors.YELLOW)
    if check_mongodb():
        print_colored("    ✓ MongoDB is running", Colors.GREEN)
    else:
        print_colored("    MongoDB not running, attempting to start...", Colors.YELLOW)
        if start_mongodb_docker():
            print_colored("    ✓ MongoDB started", Colors.GREEN)
        else:
            print_colored("    ⚠ MongoDB not running. Please start it manually:", Colors.RED)
            print_colored("       docker run -d -p 27017:27017 --name mongodb mongo:6.0", Colors.YELLOW)
            print_colored("       Or install MongoDB locally", Colors.YELLOW)
    
    # Setup
    setup_env()
    python_exe = setup_python()
    setup_node()
    
    print()
    print_colored("========================================", Colors.CYAN)
    print_colored("Starting Services...", Colors.CYAN)
    print_colored("========================================", Colors.CYAN)
    print()
    print_colored("Backend:  http://localhost:5000", Colors.CYAN)
    print_colored("Frontend: http://localhost:5173", Colors.CYAN)
    print()
    print_colored("Press Ctrl+C to stop all services", Colors.YELLOW)
    print()
    
    # Start services
    try:
        backend_proc = start_backend(python_exe)
        time.sleep(2)
        
        # Check backend started successfully
        if backend_proc.poll() is not None:
            print_colored("✗ Backend failed to start. Check the backend window for errors.", Colors.RED)
            return
        
        frontend_proc = start_frontend()
        time.sleep(2)  # Give frontend time to start
        
        # Check frontend started successfully
        if frontend_proc.poll() is not None:
            print_colored("✗ Frontend failed to start. Check the frontend window for errors.", Colors.RED)
            print_colored("  Make sure you've run 'npm install' in the frontend directory.", Colors.YELLOW)
            backend_proc.terminate()
            return
        
        print_colored("✓ Services started!", Colors.GREEN)
        print()
        print_colored("Note: Check the separate console windows for service logs.", Colors.YELLOW)
        print()
        
    except FileNotFoundError as e:
        print_colored(f"✗ Error: {e}", Colors.RED)
        return
    except Exception as e:
        print_colored(f"✗ Unexpected error: {e}", Colors.RED)
        return
    
    # Wait for interrupt
    try:
        while True:
            time.sleep(2)
            # Check if processes are still running (less frequent checks)
            if backend_proc.poll() is not None:
                print_colored("⚠ Backend process ended unexpectedly", Colors.YELLOW)
                break
            if frontend_proc.poll() is not None:
                print_colored("⚠ Frontend process ended unexpectedly", Colors.YELLOW)
                print_colored("  Check the frontend console window for error details", Colors.YELLOW)
                break
    except KeyboardInterrupt:
        print()
        print_colored("Stopping services...", Colors.YELLOW)
        backend_proc.terminate()
        frontend_proc.terminate()
        time.sleep(1)
        backend_proc.kill()
        frontend_proc.kill()
        print_colored("✓ Services stopped", Colors.GREEN)

if __name__ == '__main__':
    main()

