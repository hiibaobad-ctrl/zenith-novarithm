"""Typed, JSON-exportable evidence graph."""
from dataclasses import asdict, dataclass
from enum import Enum


class NodeKind(str, Enum):
    PRODUCT = "product"
    CLAIM = "claim"
    LISTING = "listing_attribute"
    SHOP = "shop_history"
    MARKET = "market_observation"
    ATTESTATION = "buyer_attestation"
    PREDICTION = "commercial_prediction"
    DECISION = "recommendation"


class Relation(str, Enum):
    ASSESSED = "assessed_for"
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    CONTEXT = "context"
    CONSIDERED = "considered_for"


@dataclass(frozen=True)
class Node:
    id: str
    kind: NodeKind
    data: dict


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    relation: Relation

    def export(self):
        return {"from": self.source, "to": self.target, "relation": self.relation}


def export_graph(product, claims, conclusion, prediction):
    nodes = [Node("product", NodeKind.PRODUCT, {"item_id": product.get("item_id")}),
             Node("conclusion", NodeKind.DECISION, {"decision": conclusion})]
    edges = []
    for finding in claims:
        claim_id = finding["id"]
        nodes.append(Node(claim_id, NodeKind.CLAIM, {
            "statement": finding["claim"], "status": finding["status"],
        }))
        edges.append(Edge("product", claim_id, Relation.ASSESSED))
        if finding["status"] != "context":
            edges.append(Edge(claim_id, "conclusion", Relation.CONSIDERED))
        for index, evidence in enumerate(finding["evidence"]):
            evidence_id = f"{claim_id}:evidence:{index}"
            nodes.append(Node(evidence_id, evidence["kind"], evidence))
            edges.append(Edge(evidence_id, claim_id, evidence["relation"]))
    if prediction:
        nodes.append(Node("prediction", NodeKind.PREDICTION, prediction))
        edges.append(Edge("prediction", "product", Relation.CONTEXT))
    return {"nodes": [asdict(node) for node in nodes],
            "edges": [edge.export() for edge in edges]}
