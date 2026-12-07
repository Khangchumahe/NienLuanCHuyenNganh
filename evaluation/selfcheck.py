"""Check pinned evaluator packages and every API imported by the runner."""
import importlib
import importlib.metadata
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.safety import require_explicit_temp_db

EXPECTED = {'ragas': '0.2.15', 'llama-index-core': '0.12.52'}
SYMBOLS = {
    'ragas': [
        ('ragas', 'evaluate'), ('ragas', 'EvaluationDataset'),
        ('ragas.metrics', 'Faithfulness'), ('ragas.metrics', 'ResponseRelevancy'),
        ('ragas.metrics', 'LLMContextPrecisionWithReference'), ('ragas.metrics', 'LLMContextRecall'),
        ('ragas.metrics', 'ContextEntityRecall'), ('ragas.metrics', 'NoiseSensitivity'),
        ('ragas.run_config', 'RunConfig'), ('ragas.llms', 'LangchainLLMWrapper'),
        ('ragas.embeddings', 'LangchainEmbeddingsWrapper'),
    ],
    'llama-index-core': [
        ('llama_index.core.retrievers', 'BaseRetriever'), ('llama_index.core.schema', 'QueryBundle'),
        ('llama_index.core.schema', 'NodeWithScore'), ('llama_index.core.schema', 'TextNode'),
        ('llama_index.core.evaluation', 'RetrieverEvaluator'),
        ('llama_index.core.evaluation', 'FaithfulnessEvaluator'),
        ('llama_index.core.evaluation', 'RelevancyEvaluator'),
        ('llama_index.core.evaluation', 'CorrectnessEvaluator'),
        ('llama_index.llms.google_genai', 'GoogleGenAI'),
        ('llama_index.llms.ollama', 'Ollama'),
        ('langchain_google_genai', 'ChatGoogleGenerativeAI'),
        ('langchain_google_genai', 'GoogleGenerativeAIEmbeddings'),
        ('langchain_ollama', 'ChatOllama'),
        ('langchain_ollama', 'OllamaEmbeddings'),
    ],
}


def main():
    require_explicit_temp_db()
    report = {'expected_versions': EXPECTED, 'installed_versions': {}, 'missing_apis': [], 'version_mismatches': []}
    for package, expected in EXPECTED.items():
        try:
            actual = importlib.metadata.version(package)
            report['installed_versions'][package] = actual
            if actual != expected:
                report['version_mismatches'].append({'package': package, 'expected': expected, 'actual': actual})
        except importlib.metadata.PackageNotFoundError:
            report['installed_versions'][package] = None
            report['version_mismatches'].append({'package': package, 'expected': expected, 'actual': 'not installed'})
    for package, symbols in SYMBOLS.items():
        for module_name, symbol in symbols:
            try:
                module = importlib.import_module(module_name)
                if not hasattr(module, symbol):
                    report['missing_apis'].append(f'{module_name}.{symbol}')
            except Exception:
                report['missing_apis'].append(f'{module_name}.{symbol}')
    ok = not report['missing_apis'] and not report['version_mismatches']
    report['status'] = 'PASS' if ok else 'FAIL'
    report['install_command'] = 'pip install -r evaluation/requirements-eval.txt'
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not ok:
        print('Cài đúng phiên bản trong evaluation/requirements-eval.txt rồi chạy lại selfcheck.')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
