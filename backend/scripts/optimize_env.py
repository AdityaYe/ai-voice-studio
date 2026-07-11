import sys
import subprocess
import os
import torch
import importlib.util

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
try:
    from core.config import config_manager
    HAS_CONFIG = True
except ImportError:
    config_manager = None
    HAS_CONFIG = False

def print_header(text):
    print(f"\n{'='*50}")
    print(f"   {text}")
    print(f"{'='*50}")

def check_tool(name, version_cmd, install_help):
    print(f"[+] Checking {name}...")
    if config_manager is not None:
        path = config_manager.get_path(name.lower())
    else:
        path = name.lower()
    try:
        subprocess.check_call([path] + version_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"[✓] {name} is installed and accessible at: {path}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f"[!] {name} not found or not working correctly.")
        print(f"    {install_help}")
        return False

def main():
    print_header("AI Voice Studio Environment Optimizer")
    
    print(f"[i] OS: {sys.platform}")
    print(f"[i] Python: {sys.version.split()[0]}")
    has_cuda = torch.cuda.is_available()
    print(f"[i] CUDA Available: {'Yes' if has_cuda else 'No'}")
    if has_cuda:
        print(f"    - Version: {torch.version.cuda}")
        print(f"    - Device: {torch.cuda.get_device_name(0)}")

    ffmpeg_help = "Install via winget: 'winget install ffmpeg' or visit ffmpeg.org"
    sox_help = "Install via winget: 'winget install sox' or visit sox.sourceforge.net"
    
    check_tool("FFmpeg", ["-version"], ffmpeg_help)
    check_tool("SoX", ["--help"], sox_help)

    if has_cuda:
        print("\n[+] Checking Flash Attention...")
        
        flash_attn_available = importlib.util.find_spec("flash_attn") is not None
        
        if flash_attn_available:
            print("[✓] Flash Attention is already installed.")
        else:
            print("[i] Flash Attention not found. Running dynamic installer...")

        try:
            subprocess.run(
                [
                    sys.executable,
                    os.path.join(
                        os.path.dirname(__file__),
                        "install_flash_attn.py",
                    ),
                ],
                input=b"y\n",
                check=True,
            )
        except Exception as e:
            print(f"[!] Flash Attention installation attempt failed: {e}")

    print("\n[+] Checking VibeVoice utilities...")
    try:
        subprocess.check_call([sys.executable, os.path.join(os.path.dirname(__file__), "install_vibevoice_utils.py")])
    except Exception as e:
        print(f"[!] VibeVoice utils setup failed: {e}")

    print_header("Optimization Check Complete")
    print("If all tools are [✓], AI Voice Studio is ready for high-performance synthesis.")

if __name__ == "__main__":
    main()