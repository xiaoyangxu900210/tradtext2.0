import atexit
import time
import subprocess
import sys  # 添加这一行

processes = []

def cleanup_processes():
    print("正在关闭所有服务...")
    for p in processes:
        try: p.terminate()
        except ProcessLookupError: pass
    time.sleep(2)
    for p in processes:
        if p.poll() is None: p.kill()
    print("所有服务已关闭。")

atexit.register(cleanup_processes)

def main():
    print("="*50 + "\n自动化交易系统启动器\n" + "="*50)
    python_executable = sys.executable
    backend_command = [python_executable, "main.py"]
    frontend_command = [python_executable, "-m", "streamlit", "run", "dashboard.py"]
    
    try:
        print("\n[1/2] 正在启动后台交易核心 (main.py)...")
        backend_process = subprocess.Popen(backend_command)
        processes.append(backend_process)
        print(f"✅ 后台服务已启动，进程PID: {backend_process.pid}")
        
        time.sleep(3)
        
        print("\n[2/2] 正在启动前端可视化看板 (dashboard.py)...")
        frontend_process = subprocess.Popen(frontend_command)
        processes.append(frontend_process)
        print(f"✅ 前端服务已启动，进程PID: {frontend_process.pid}")
        
        print("\n" + "="*50)
        print("所有服务均已启动！\n👉 按下 Ctrl+C 即可安全关闭所有服务。")
        print("="*50 + "\n")
        
        backend_process.wait()
        
    except KeyboardInterrupt:
        print("\n检测到 Ctrl+C，正在准备关闭...")
    except Exception as e:
        print(f"\n启动过程中发生错误: {e}")

if __name__ == "__main__":
    main()  # 添加这一行