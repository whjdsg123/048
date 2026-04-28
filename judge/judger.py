import os
import tempfile
import time
import subprocess
import shutil
import threading
import logging
from pathlib import Path
from datetime import datetime
from django.conf import settings
import docker

logger = logging.getLogger(__name__)


class DockerHealthChecker:
    _instance = None
    _lock = threading.Lock()
    _last_check = None
    _check_interval = 30
    _is_healthy = True
    _consecutive_failures = 0
    _max_failures = 3
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self._client = None
    
    def get_client(self):
        if self._client is None:
            try:
                self._client = docker.from_env(timeout=10)
            except Exception as e:
                logger.error(f"Failed to create Docker client: {e}")
                self._is_healthy = False
                raise
        return self._client
    
    def check_docker_health(self):
        now = time.time()
        if self._last_check and (now - self._last_check) < self._check_interval:
            return self._is_healthy
        
        with self._lock:
            if self._last_check and (now - self._last_check) < self._check_interval:
                return self._is_healthy
            
            try:
                client = self.get_client()
                client.ping()
                self._is_healthy = True
                self._consecutive_failures = 0
                logger.info("Docker health check passed")
            except Exception as e:
                self._consecutive_failures += 1
                logger.error(f"Docker health check failed ({self._consecutive_failures}/{self._max_failures}): {e}")
                
                if self._consecutive_failures >= self._max_failures:
                    self._is_healthy = False
                    self.attempt_recovery()
            
            self._last_check = now
            return self._is_healthy
    
    def attempt_recovery(self):
        logger.warning("Attempting Docker recovery...")
        try:
            if self._client:
                try:
                    self._client.close()
                except:
                    pass
            self._client = None
            
            try:
                self._client = docker.from_env(timeout=30)
                self._client.ping()
                self._is_healthy = True
                self._consecutive_failures = 0
                logger.info("Docker recovery successful")
                return True
            except Exception as e:
                logger.error(f"Docker recovery failed: {e}")
                return False
        except Exception as e:
            logger.error(f"Docker recovery error: {e}")
            return False
    
    def cleanup_stale_containers(self):
        try:
            client = self.get_client()
            containers = client.containers.list(
                all=True,
                filters={'name': 'oj_submission_'}
            )
            
            cleanup_count = 0
            for container in containers:
                try:
                    container_name = container.name
                    created_at = container.attrs.get('Created', '')
                    
                    try:
                        created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        age_seconds = (datetime.now(created_time.tzinfo) - created_time).total_seconds()
                        
                        if age_seconds > 300:
                            container.remove(force=True)
                            cleanup_count += 1
                            logger.info(f"Cleaned up stale container: {container_name}")
                    except Exception as e:
                        logger.warning(f"Error checking container age: {e}")
                        
                except Exception as e:
                    logger.warning(f"Error removing container: {e}")
            
            if cleanup_count > 0:
                logger.info(f"Cleaned up {cleanup_count} stale containers")
            
            return cleanup_count
        except Exception as e:
            logger.error(f"Error during container cleanup: {e}")
            return 0
    
    def check_image_availability(self, image_name):
        try:
            client = self.get_client()
            client.images.get(image_name)
            return True
        except docker.errors.ImageNotFound:
            logger.warning(f"Image {image_name} not found locally, will try to pull")
            return False
        except Exception as e:
            logger.error(f"Error checking image {image_name}: {e}")
            return False
    
    def pull_image(self, image_name):
        try:
            client = self.get_client()
            logger.info(f"Pulling image: {image_name}")
            client.images.pull(image_name)
            logger.info(f"Successfully pulled image: {image_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to pull image {image_name}: {e}")
            return False


class CodeFile:
    def __init__(self, language, code):
        self.language = language
        self.code = code
        self.temp_dir = None
        self.source_file = None
        self.executable_file = None
        
    def create_temp_files(self):
        self.temp_dir = tempfile.mkdtemp(prefix='oj_')
        
        file_extensions = {
            'cpp': 'cpp',
            'c': 'c',
            'java': 'java',
            'python': 'py',
        }
        
        ext = file_extensions.get(self.language, 'txt')
        filename = f"main.{ext}"
        
        if self.language == 'java':
            class_name = self._extract_class_name()
            filename = f"{class_name}.{ext}" if class_name else f"Main.{ext}"
        
        self.source_file = os.path.join(self.temp_dir, filename)
        
        with open(self.source_file, 'w', encoding='utf-8') as f:
            f.write(self.code)
        
        return self.source_file
    
    def _extract_class_name(self):
        import re
        match = re.search(r'public\s+class\s+(\w+)', self.code)
        if match:
            return match.group(1)
        return None
    
    def cleanup(self):
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                shutil.rmtree(self.temp_dir, ignore_errors=True)
            except Exception as e:
                logger.warning(f"Error cleaning up temp directory: {e}")
    
    def __enter__(self):
        self.create_temp_files()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()


class DockerJudger:
    def __init__(self):
        self.health_checker = DockerHealthChecker()
        self.client = None
        self.images = {
            'cpp': 'gcc:latest',
            'c': 'gcc:latest',
            'java': 'openjdk:11',
            'python': 'python:3.11',
        }
        self._initialize_client()
    
    def _initialize_client(self):
        if not self.health_checker.check_docker_health():
            raise RuntimeError("Docker is not available")
        self.client = self.health_checker.get_client()
    
    def ensure_image_available(self, language):
        image_name = self.images.get(language)
        if not image_name:
            return False
        
        if not self.health_checker.check_image_availability(image_name):
            return self.health_checker.pull_image(image_name)
        return True
    
    def get_container_name(self, submission_id):
        return f"oj_submission_{submission_id}_{int(time.time())}"
    
    def compile_cpp(self, source_path, temp_dir):
        if not self.ensure_image_available('cpp'):
            return False, "Docker image gcc:latest not available"
        
        try:
            container = self.client.containers.run(
                self.images['cpp'],
                command=f"g++ -o /code/main -O2 -Wall -std=c++17 /code/{os.path.basename(source_path)}",
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                detach=False,
                remove=True,
                mem_limit='512m',
                cpu_period=100000,
                cpu_quota=100000,
                network_disabled=True,
            )
            return True, None
        except docker.errors.ContainerError as e:
            return False, e.stderr.decode('utf-8', errors='ignore')
        except docker.errors.APIError as e:
            logger.error(f"Docker API error during C++ compile: {e}")
            self.health_checker._is_healthy = False
            return False, f"Docker API error: {str(e)}"
        except Exception as e:
            logger.error(f"Unexpected error during C++ compile: {e}")
            return False, str(e)
    
    def compile_c(self, source_path, temp_dir):
        if not self.ensure_image_available('c'):
            return False, "Docker image gcc:latest not available"
        
        try:
            container = self.client.containers.run(
                self.images['c'],
                command=f"gcc -o /code/main -O2 -Wall -std=c11 /code/{os.path.basename(source_path)}",
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                detach=False,
                remove=True,
                mem_limit='512m',
                cpu_period=100000,
                cpu_quota=100000,
                network_disabled=True,
            )
            return True, None
        except docker.errors.ContainerError as e:
            return False, e.stderr.decode('utf-8', errors='ignore')
        except docker.errors.APIError as e:
            logger.error(f"Docker API error during C compile: {e}")
            self.health_checker._is_healthy = False
            return False, f"Docker API error: {str(e)}"
        except Exception as e:
            logger.error(f"Unexpected error during C compile: {e}")
            return False, str(e)
    
    def compile_java(self, source_path, temp_dir):
        if not self.ensure_image_available('java'):
            return False, "Docker image openjdk:11 not available"
        
        try:
            container = self.client.containers.run(
                self.images['java'],
                command=f"javac -d /code /code/{os.path.basename(source_path)}",
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                detach=False,
                remove=True,
                mem_limit='512m',
                cpu_period=100000,
                cpu_quota=100000,
                network_disabled=True,
            )
            return True, None
        except docker.errors.ContainerError as e:
            return False, e.stderr.decode('utf-8', errors='ignore')
        except docker.errors.APIError as e:
            logger.error(f"Docker API error during Java compile: {e}")
            self.health_checker._is_healthy = False
            return False, f"Docker API error: {str(e)}"
        except Exception as e:
            logger.error(f"Unexpected error during Java compile: {e}")
            return False, str(e)
    
    def run_executable(self, temp_dir, language, input_data, time_limit, memory_limit):
        if not self.health_checker.check_docker_health():
            return {
                'status': 'IE',
                'output': 'Docker service unavailable',
                'execution_time': 0,
                'memory_used': 0,
                'error': 'Docker health check failed',
            }
        
        if not self.ensure_image_available(language):
            return {
                'status': 'IE',
                'output': f'Docker image {self.images[language]} not available',
                'execution_time': 0,
                'memory_used': 0,
                'error': 'Image not available',
            }
        
        time_limit_sec = time_limit / 1000.0
        
        input_file = os.path.join(temp_dir, 'input.txt')
        output_file = os.path.join(temp_dir, 'output.txt')
        
        with open(input_file, 'w', encoding='utf-8') as f:
            f.write(input_data)
        
        commands = {
            'cpp': '/code/main',
            'c': '/code/main',
            'java': 'java -cp /code Main',
            'python': 'python /code/main.py',
        }
        
        if language == 'python':
            source_files = [f for f in os.listdir(temp_dir) if f.endswith('.py')]
            if source_files:
                commands['python'] = f"python /code/{source_files[0]}"
        
        if language == 'java':
            class_files = [f for f in os.listdir(temp_dir) if f.endswith('.class')]
            if class_files:
                class_name = class_files[0].replace('.class', '')
                commands['java'] = f"java -cp /code {class_name}"
        
        run_command = f"sh -c 'timeout {time_limit_sec + 2} {commands[language]} < /code/input.txt > /code/output.txt 2>&1'"
        
        start_time = time.time()
        container = None
        
        try:
            container = self.client.containers.run(
                self.images[language],
                command=run_command,
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                detach=True,
                mem_limit=f"{memory_limit}m",
                cpu_period=100000,
                cpu_quota=int(time_limit_sec * 100000),
                network_disabled=True,
                read_only=False,
            )
            
            wait_result = container.wait(timeout=time_limit_sec + 5)
            execution_time = (time.time() - start_time) * 1000
            
            if os.path.exists(output_file):
                with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
                    output = f.read()
            else:
                output = ''
            
            exit_code = wait_result.get('StatusCode', 0)
            
            if exit_code == 137 or exit_code == 124:
                return {
                    'status': 'TLE',
                    'output': output,
                    'execution_time': execution_time,
                    'memory_used': 0,
                }
            
            if exit_code != 0:
                try:
                    logs = container.logs(stderr=True, stdout=False).decode('utf-8', errors='ignore')
                except:
                    logs = ''
                
                if 'MemoryError' in logs or 'java.lang.OutOfMemoryError' in logs or 'Killed' in logs:
                    return {
                        'status': 'MLE',
                        'output': logs,
                        'execution_time': execution_time,
                        'memory_used': 0,
                    }
                
                return {
                    'status': 'RE',
                    'output': logs or output,
                    'execution_time': execution_time,
                    'memory_used': 0,
                }
            
            return {
                'status': 'AC',
                'output': output,
                'execution_time': execution_time,
                'memory_used': 0,
            }
            
        except docker.errors.APIError as e:
            logger.error(f"Docker API error during execution: {e}")
            self.health_checker._is_healthy = False
            return {
                'status': 'IE',
                'output': f'Docker API error: {str(e)}',
                'execution_time': (time.time() - start_time) * 1000,
                'memory_used': 0,
                'error': str(e),
            }
        except Exception as e:
            logger.error(f"Unexpected error during execution: {e}")
            return {
                'status': 'IE',
                'output': str(e),
                'execution_time': (time.time() - start_time) * 1000,
                'memory_used': 0,
                'error': str(e),
            }
        finally:
            if container:
                try:
                    container.remove(force=True)
                except Exception as e:
                    logger.warning(f"Error removing container: {e}")
    
    def compile(self, language, source_path, temp_dir):
        if language == 'cpp':
            return self.compile_cpp(source_path, temp_dir)
        elif language == 'c':
            return self.compile_c(source_path, temp_dir)
        elif language == 'java':
            return self.compile_java(source_path, temp_dir)
        elif language == 'python':
            return True, None
        else:
            return False, f"Unsupported language: {language}"
    
    def judge(self, submission, test_cases):
        if not self.health_checker.check_docker_health():
            return {
                'status': 'IE',
                'error_message': 'Docker service is not available. Please contact administrator.',
                'score': 0,
                'execution_time': 0,
                'memory_used': 0,
                'test_case_results': [],
            }
        
        self.health_checker.cleanup_stale_containers()
        
        results = []
        total_score = 0
        max_time = 0
        max_memory = 0
        
        with CodeFile(submission.language, submission.code) as code_file:
            compile_success, compile_error = self.compile(
                submission.language, 
                code_file.source_file, 
                code_file.temp_dir
            )
            
            if not compile_success:
                return {
                    'status': 'CE',
                    'error_message': compile_error,
                    'score': 0,
                    'execution_time': 0,
                    'memory_used': 0,
                    'test_case_results': [],
                }
            
            problem = submission.problem
            time_limit = problem.time_limit
            memory_limit = problem.memory_limit
            
            for idx, test_case in enumerate(test_cases, 1):
                run_result = self.run_executable(
                    code_file.temp_dir,
                    submission.language,
                    test_case.input_data,
                    time_limit,
                    memory_limit
                )
                
                actual_output = run_result['output'].rstrip()
                expected_output = test_case.expected_output.rstrip()
                
                if run_result['status'] == 'AC':
                    if actual_output == expected_output:
                        status = 'AC'
                        total_score += test_case.points
                    elif actual_output.replace(' ', '').replace('\n', '') == expected_output.replace(' ', '').replace('\n', ''):
                        status = 'PE'
                    else:
                        status = 'WA'
                else:
                    status = run_result['status']
                
                max_time = max(max_time, run_result['execution_time'])
                max_memory = max(max_memory, run_result['memory_used'])
                
                results.append({
                    'test_case': test_case,
                    'test_case_order': idx,
                    'status': status,
                    'execution_time': run_result['execution_time'],
                    'memory_used': run_result['memory_used'],
                    'actual_output': run_result['output'][:1000] if run_result['output'] else '',
                    'expected_output': test_case.expected_output[:1000] if test_case.expected_output else '',
                    'error_message': run_result.get('error', '')[:500] if 'error' in run_result else '',
                    'points': test_case.points if status == 'AC' else 0,
                })
                
                if status in ['TLE', 'MLE', 'RE', 'IE']:
                    for remaining in test_cases[idx:]:
                        results.append({
                            'test_case': remaining,
                            'test_case_order': idx + 1,
                            'status': 'PD',
                            'execution_time': 0,
                            'memory_used': 0,
                            'actual_output': '',
                            'expected_output': remaining.expected_output[:1000] if remaining.expected_output else '',
                            'error_message': '因前置测试用例失败，未执行',
                            'points': 0,
                        })
                        idx += 1
                    break
        
        final_status = 'AC' if all(r['status'] == 'AC' for r in results) else results[-1]['status']
        
        if all(r['status'] == 'AC' for r in results):
            final_status = 'AC'
        elif any(r['status'] in ['CE', 'IE'] for r in results):
            final_status = 'CE' if any(r['status'] == 'CE' for r in results) else 'IE'
        elif any(r['status'] == 'TLE' for r in results):
            final_status = 'TLE'
        elif any(r['status'] == 'MLE' for r in results):
            final_status = 'MLE'
        elif any(r['status'] == 'RE' for r in results):
            final_status = 'RE'
        elif any(r['status'] == 'WA' for r in results):
            final_status = 'WA'
        elif any(r['status'] == 'PE' for r in results):
            final_status = 'PE'
        
        return {
            'status': final_status,
            'error_message': compile_error if not compile_success else None,
            'score': total_score,
            'execution_time': max_time,
            'memory_used': max_memory,
            'test_case_results': results,
        }


def judge_submission(submission):
    from submissions.models import SubmissionTestCase
    from datetime import datetime
    
    try:
        judger = DockerJudger()
    except RuntimeError as e:
        return {
            'status': 'IE',
            'error_message': str(e),
            'score': 0,
            'execution_time': 0,
            'memory_used': 0,
            'test_case_results': [],
        }
    
    test_cases = list(submission.problem.test_cases.all())
    
    if not test_cases:
        return {
            'status': 'IE',
            'error_message': '题目没有测试用例',
            'score': 0,
            'execution_time': 0,
            'memory_used': 0,
            'test_case_results': [],
        }
    
    result = judger.judge(submission, test_cases)
    
    for tc_result in result['test_case_results']:
        SubmissionTestCase.objects.create(
            submission=submission,
            test_case=tc_result['test_case'],
            test_case_order=tc_result['test_case_order'],
            status=tc_result['status'],
            execution_time=tc_result['execution_time'],
            memory_used=tc_result['memory_used'],
            actual_output=tc_result['actual_output'],
            expected_output=tc_result['expected_output'],
            error_message=tc_result['error_message'],
            points=tc_result['points'],
        )
    
    return result
