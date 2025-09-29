#!/usr/bin/env python3

import subprocess
import sys
import os
import time
from multiprocessing import Process

def start_redis():
    """Check if Redis server is running."""
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, db=0)
        r.ping()
        print("Redis is already running.")
        return True
    except:
        print("Redis not running.  start Redis server")
        
        return False

def start_celery_worker():
    """Start Celery worker process."""
    print("Starting Celery worker...")
    try:
        subprocess.run([
            sys.executable, "-m", "celery", "worker", 
            "-A", "app.services.background_jobs.celery_app",
            "--loglevel=info",
            "--pool=solo"  
        ])
    except KeyboardInterrupt:
        print("Celery worker stopped.")
    except Exception as e:
        print(f"Error starting Celery worker: {e}")

def start_fastapi():
    """Start FastAPI server."""
    print("Starting FastAPI server...")
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", "app.main:app",
            "--host", "0.0.0.0",
            "--port", "8001",
            "--reload"
        ])
    except KeyboardInterrupt:
        print("FastAPI server stopped.")
    except Exception as e:
        print(f"Error starting FastAPI server: {e}")

# This is the main function
 
def main():
    
    print("Financial Document Analyzer - Startup")
    print("=" * 50)
    # Check Redis availability
    redis_available = start_redis()
    
    mode = os.getenv("START_MODE", "full")
    if len(sys.argv) > 1:
        mode = sys.argv[1]
    if mode == "api-only":
        print("Starting in API-only mode.")
        start_fastapi()
    elif mode == "worker-only":
        if not redis_available:
            print("Cannot start worker without Redis.")
            sys.exit(1)
        print("Starting in Worker-only mode.")
        start_celery_worker()
    elif mode == "full":
        if not redis_available:
            print("Starting without redis background jobs")
            start_fastapi()
        else:
            print("Starting api")
           
            worker_process = Process(target=start_celery_worker)
            worker_process.start()
            # Give worker time to start
            time.sleep(2)
            try:
                
                start_fastapi()
            finally:
                
                print("Stopping background worker...")
                worker_process.terminate()
                worker_process.join(timeout=5)
                if worker_process.is_alive():
                    worker_process.kill()
    else:
        print("Invalid mode. Use: api-only, worker-only, or full")
        print("Example: python start.py full")
        sys.exit(1)

if __name__ == "__main__":
    main()