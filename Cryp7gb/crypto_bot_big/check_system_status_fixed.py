#!/usr/bin/env python
"""
System Status Checker for Institutional Crypto Trading System

This script checks the status of all system services and reports their status.
"""

import asyncio
import logging
import os
import sys
import time
import aiohttp
import socket

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Service registry configuration
REGISTRY_HOST = "localhost"
REGISTRY_PORT = 8500

async def check_service_registry():
    """Check if the service registry is running."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"http://{REGISTRY_HOST}:{REGISTRY_PORT}/services") as response:
                if response.status == 200:
                    logger.info("Service registry is running")
                    return True, await response.json()
                else:
                    logger.error(f"Service registry returned status {response.status}")
                    return False, None
    except Exception as e:
        logger.error(f"Error connecting to service registry: {e}")
        return False, None

async def check_services(registry_data):
    """Check the status of all services."""
    services = registry_data.get('services', [])
    
    if not services:
        logger.warning("No services registered with the service registry")
        return
    
    # Group services by name
    service_groups = {}
    for service in services:
        name = service.get('name')
        if name not in service_groups:
            service_groups[name] = []
        service_groups[name].append(service)
    
    # Print service status
    print("\nService Status:")
    print("=" * 80)
    print(f"{'Service Name':<20} {'Instances':<10} {'Healthy':<10} {'Host':<15} {'Port':<8}")
    print("-" * 80)
    
    for name, instances in service_groups.items():
        healthy_count = sum(1 for s in instances if s.get('healthy', False))
        host = instances[0].get('host', 'unknown')
        port = instances[0].get('port', 'unknown')
        
        print(f"{name:<20} {len(instances):<10} {healthy_count:<10} {host:<15} {port:<8}")
    
    print("=" * 80)

async def check_service_health(services):
    """Check the health of each service."""
    for service in services:
        name = service.get('name')
        host = service.get('host')
        port = service.get('port')
        health_url = service.get('health_check_url')
        
        if not health_url:
            continue
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(health_url) as response:
                    if response.status == 200:
                        logger.info(f"Service {name} is healthy")
                    else:
                        logger.warning(f"Service {name} returned status {response.status}")
        except Exception as e:
            logger.warning(f"Error checking health of service {name}: {e}")

async def check_process_status():
    """Check the status of system processes."""
    try:
        import psutil
        
        print("\nProcess Status:")
        print("=" * 80)
        print(f"{'Process Name':<30} {'PID':<10} {'CPU %':<10} {'Memory %':<10} {'Status':<10}")
        print("-" * 80)
        
        # Look for Python processes
        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'status']):
            try:
                # Check if it's a Python process related to our system
                cmdline = proc.cmdline()
                if len(cmdline) >= 2 and 'python' in cmdline[0].lower():
                    # Check if it's one of our services
                    cmd = ' '.join(cmdline)
                    if 'src.services' in cmd or 'src.infrastructure' in cmd:
                        # Get process info
                        proc_info = proc.as_dict(['pid', 'name', 'status'])
                        
                        # Get service name from command line
                        service_name = "unknown"
                        for arg in cmdline:
                            if 'src.services' in arg:
                                parts = arg.split('.')
                                if len(parts) >= 3:
                                    service_name = parts[2]
                                break
                            elif 'src.infrastructure' in arg:
                                parts = arg.split('.')
                                if len(parts) >= 3:
                                    service_name = parts[2]
                                break
                        
                        # Get CPU and memory usage
                        cpu_percent = proc.cpu_percent(interval=0.1)
                        memory_percent = proc.memory_percent()
                        
                        print(f"{service_name:<30} {proc_info['pid']:<10} {cpu_percent:<10.1f} {memory_percent:<10.1f} {proc_info['status']:<10}")
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        print("=" * 80)
    
    except ImportError:
        logger.warning("psutil not installed, cannot check process status")

async def check_log_files():
    """Check log files for errors."""
    log_dir = "logs"
    if not os.path.exists(log_dir):
        logger.warning(f"Log directory {log_dir} not found")
        return
    
    print("\nLog File Analysis:")
    print("=" * 80)
    print(f"{'Log File':<30} {'Size (KB)':<10} {'Error Count':<15} {'Warning Count':<15}")
    print("-" * 80)
    
    for filename in os.listdir(log_dir):
        if not filename.endswith('.log'):
            continue
        
        filepath = os.path.join(log_dir, filename)
        size_kb = os.path.getsize(filepath) / 1024
        
        # Count errors and warnings
        error_count = 0
        warning_count = 0
        
        try:
            with open(filepath, 'r') as f:
                for line in f:
                    if 'ERROR' in line:
                        error_count += 1
                    elif 'WARNING' in line:
                        warning_count += 1
        except Exception as e:
            logger.warning(f"Error reading log file {filename}: {e}")
        
        print(f"{filename:<30} {size_kb:<10.1f} {error_count:<15} {warning_count:<15}")
    
    print("=" * 80)

async def main():
    """Run the system status checker."""
    print("\n" + "=" * 80)
    print("INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM STATUS CHECKER")
    print("=" * 80)
    
    # Check service registry
    registry_running, registry_data = await check_service_registry()
    
    if registry_running:
        # Check services
        await check_services(registry_data)
        
        # Check service health
        await check_service_health(registry_data.get('services', []))
    else:
        print("\nService registry is not running. Cannot check service status.")
    
    # Check process status
    await check_process_status()
    
    # Check log files
    await check_log_files()
    
    print("\nSystem status check completed.")

if __name__ == "__main__":
    asyncio.run(main())
