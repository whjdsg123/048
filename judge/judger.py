import os
import tempfile
import time
import subprocess
import shutil
from pathlib import Path
from django.conf import settings
import docker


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
            shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def __enter__(self):
        self.create_temp_files()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()


class DockerJudger:
    def __init__(self):
        self.client = docker.from_env()
        self.images = {
            'cpp': 'gcc:latest',
            'c': 'gcc:latest',
            'java': 'openjdk:11',
            'python': 'python:3.11',
        }
    
    def get_container_name(self, submission_id):
        return f"oj_submission_{submission_id}_{int(time.time())}"
    
    def compile_cpp(self, source_path, temp_dir):
        container_name = self.get_container_name(os.getpid())
        executable_path = os.path.join(temp_dir, 'main')
        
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
            )
            return True, None
        except docker.errors.ContainerError as e:
            return False, e.stderr.decode('utf-8', errors='ignore')
        except Exception as e:
            return False, str(e)
    
    def compile_c(self, source_path, temp_dir):
        container_name = self.get_container_name(os.getpid())
        executable_path = os.path.join(temp_dir, 'main')
        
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
            )
            return True, None
        except docker.errors.ContainerError as e:
            return False, e.stderr.decode('utf-8', errors='ignore')
        except Exception as e:
            return False, str(e)
    
    def compile_java(self, source_path, temp_dir):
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
            )
            return True, None
        except docker.errors.ContainerError as e:
            return False, e.stderr.decode('utf-8', errors='ignore')
        except Exception as e:
            return False, str(e)
    
    def run_executable(self, temp_dir, language, input_data, time_limit, memory_limit):
        time_limit_sec = time_limit / 1000.0
        memory_limit_bytes = memory_limit * 1024 * 1024
        
        input_file = os.path.join(temp_dir, 'input.txt')
        output_file = os.path.join(temp_dir, 'output.txt')
        
        with open(input_file, 'w', encoding='utf-8') as f:
            f.write(input_data)
        
        commands = {
            'cpp': '/code/main',
            'c': '/code/main',
            'java': 'java -cp /code Main',
            'python': f"python /code/{os.path.basename(os.path.join(temp_dir, 'main.py'))}",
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
        
        run_command = f"sh -c 'timeout {time_limit_sec + 1} {commands[language]} < /code/input.txt > /code/output.txt 2>&1'"
        
        start_time = time.time()
        
        try:
            container = self.client.containers.run(
                self.images[language],
                command=run_command,
                volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
                detach=False,
                remove=True,
                mem_limit=f"{memory_limit}m",
                cpu_period=100000,
                cpu_quota=int(time_limit_sec * 100000),
                network_disabled=True,
                read_only=False,
            )
            execution_time = (time.time() - start_time) * 1000
            
            if os.path.exists(output_file):
                with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
                    output = f.read()
            else:
                output = ''
            
            return {
                'status': 'AC',
                'output': output,
                'execution_time': execution_time,
                'memory_used': 0,
            }
            
        except docker.errors.ContainerError as e:
            execution_time = (time.time() - start_time) * 1000
            
            if e.exit_status == 137:
                return {
                    'status': 'TLE',
                    'output': '',
                    'execution_time': execution_time,
                    'memory_used': 0,
                }
            
            stderr = e.stderr.decode('utf-8', errors='ignore') if e.stderr else ''
            
            if 'MemoryError' in stderr or 'java.lang.OutOfMemoryError' in stderr:
                return {
                    'status': 'MLE',
                    'output': stderr,
                    'execution_time': execution_time,
                    'memory_used': 0,
                }
            
            if 'timed out' in stderr.lower() or 'timeout' in str(e).lower():
                return {
                    'status': 'TLE',
                    'output': stderr,
                    'execution_time': execution_time,
                    'memory_used': 0,
                }
            
            return {
                'status': 'RE',
                'output': stderr,
                'execution_time': execution_time,
                'memory_used': 0,
            }
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            return {
                'status': 'IE',
                'output': str(e),
                'execution_time': execution_time,
                'memory_used': 0,
            }
    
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
    
    judger = DockerJudger()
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
