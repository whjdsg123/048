import re
from collections import Counter
from difflib import SequenceMatcher
from submissions.models import Submission, PlagiarismCheck


class JaccardPlagiarismChecker:
    def __init__(self, threshold=0.7, ngram_size=3):
        self.threshold = threshold
        self.ngram_size = ngram_size
    
    def preprocess_code(self, code, language):
        code = self._remove_comments(code, language)
        code = self._remove_whitespace(code)
        code = self._normalize_identifiers(code)
        return code
    
    def _remove_comments(self, code, language):
        if language in ['cpp', 'c', 'java']:
            code = re.sub(r'//.*?(\n|$)', '', code)
            code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
        elif language == 'python':
            code = re.sub(r'#.*?(\n|$)', '', code)
            code = re.sub(r'""".*?"""', '', code, flags=re.DOTALL)
            code = re.sub(r"'''.*?'''", '', code, flags=re.DOTALL)
        return code
    
    def _remove_whitespace(self, code):
        code = re.sub(r'\s+', ' ', code)
        return code.strip()
    
    def _normalize_identifiers(self, code):
        identifiers = set(re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', code))
        keywords = {
            'if', 'else', 'while', 'for', 'return', 'break', 'continue',
            'int', 'char', 'float', 'double', 'void', 'bool', 'string',
            'class', 'struct', 'public', 'private', 'protected', 'static',
            'const', 'final', 'new', 'delete', 'null', 'true', 'false',
            'and', 'or', 'not', 'in', 'is', 'def', 'lambda', 'import',
            'from', 'as', 'with', 'try', 'except', 'finally', 'raise',
            'print', 'input', 'len', 'range', 'enumerate', 'zip', 'map',
            'filter', 'sorted', 'reversed', 'sum', 'min', 'max', 'abs',
            'include', 'define', 'using', 'namespace', 'template', 'typename'
        }
        
        user_identifiers = [id for id in identifiers if id.lower() not in keywords]
        
        for i, identifier in enumerate(sorted(user_identifiers)):
            code = code.replace(identifier, f'VAR_{i}')
        
        return code
    
    def get_ngrams(self, text, n):
        return [text[i:i+n] for i in range(len(text) - n + 1)]
    
    def calculate_jaccard_similarity(self, code1, code2):
        ngrams1 = set(self.get_ngrams(code1, self.ngram_size))
        ngrams2 = set(self.get_ngrams(code2, self.ngram_size))
        
        if not ngrams1 and not ngrams2:
            return 1.0
        if not ngrams1 or not ngrams2:
            return 0.0
        
        intersection = ngrams1.intersection(ngrams2)
        union = ngrams1.union(ngrams2)
        
        return len(intersection) / len(union)
    
    def calculate_sequence_similarity(self, code1, code2):
        return SequenceMatcher(None, code1, code2).ratio()
    
    def check_similarity(self, submission1, submission2):
        code1 = submission1.code
        code2 = submission2.code
        language = submission1.language
        
        processed1 = self.preprocess_code(code1, language)
        processed2 = self.preprocess_code(code2, language)
        
        jaccard_similarity = self.calculate_jaccard_similarity(processed1, processed2)
        sequence_similarity = self.calculate_sequence_similarity(processed1, processed2)
        
        combined_similarity = (jaccard_similarity * 0.6 + sequence_similarity * 0.4)
        
        return {
            'similarity': combined_similarity,
            'jaccard_similarity': jaccard_similarity,
            'sequence_similarity': sequence_similarity,
            'is_similar': combined_similarity >= self.threshold,
            'submission1_id': submission1.id,
            'submission2_id': submission2.id,
        }


def check_plagiarism_for_submission(submission, threshold=0.7):
    checker = JaccardPlagiarismChecker(threshold=threshold)
    
    problem = submission.problem
    similar_submissions = Submission.objects.filter(
        problem=problem,
        language=submission.language,
        status='AC'
    ).exclude(id=submission.id).select_related('user')
    
    results = []
    
    for other_submission in similar_submissions:
        if other_submission.user == submission.user:
            continue
        
        similarity_result = checker.check_similarity(submission, other_submission)
        
        if similarity_result['is_similar']:
            PlagiarismCheck.objects.create(
                submission1=submission,
                submission2=other_submission,
                similarity=similarity_result['similarity'],
                check_method='jaccard',
                is_flagged=True
            )
            
            results.append(similarity_result)
    
    return results


def check_plagiarism_batch(submissions, threshold=0.7):
    checker = JaccardPlagiarismChecker(threshold=threshold)
    
    results = []
    submissions = list(submissions)
    
    for i in range(len(submissions)):
        for j in range(i + 1, len(submissions)):
            sub1 = submissions[i]
            sub2 = submissions[j]
            
            if sub1.language != sub2.language:
                continue
            if sub1.user == sub2.user:
                continue
            
            similarity_result = checker.check_similarity(sub1, sub2)
            
            if similarity_result['is_similar']:
                PlagiarismCheck.objects.get_or_create(
                    submission1=min(sub1, sub2, key=lambda x: x.id),
                    submission2=max(sub1, sub2, key=lambda x: x.id),
                    defaults={
                        'similarity': similarity_result['similarity'],
                        'check_method': 'jaccard',
                        'is_flagged': True
                    }
                )
                
                results.append(similarity_result)
    
    return results
