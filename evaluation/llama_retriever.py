"""Score stored product rankings with the installed LlamaIndex APIs."""
from llama_index.core.evaluation import RetrieverEvaluator
from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle, TextNode


class RankedProductsRetriever(BaseRetriever):
    def __init__(self, rankings):
        super().__init__()
        self.rankings = rankings

    def _retrieve(self, query_bundle: QueryBundle) -> list[NodeWithScore]:
        return [NodeWithScore(node=TextNode(id_=str(product_id), text=str(product_id)))
                for product_id in self.rankings[query_bundle.query_str]]


def evaluate_rankings(rankings, expected, cutoff=5):
    retriever = RankedProductsRetriever({key: value[:cutoff] for key, value in rankings.items()})
    evaluator = RetrieverEvaluator.from_metric_names(['hit_rate', 'mrr'], retriever=retriever)
    return {key: evaluator.evaluate(query=key, expected_ids=list(map(str, ids))).metric_vals_dict
            for key, ids in expected.items() if ids}
