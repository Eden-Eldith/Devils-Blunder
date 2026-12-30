"""
Application outside chess: Fault-Tree Analysis, Attack-Defense Trees, and
Network Reliability Polynomials via De Morgan Semiring Lifting.

Directly lifts P. C. O'Brien's De Morgan quantifier equations from `mate_algebra.py`:
    OR-node  (Attacker / Parallel Redundancy):  f = 1 - prod_i (1 - f_i)
    AND-node (Defender / Series Dependency):    f = prod_i f_i

Over {0, 1} this computes exact discrete reachability / forced compromise.
Over [0, 1] this computes exact Moore-Shannon system reliability / attack
success probability.
Over (R u {+inf}, min, max, +) this computes minimum attack cost / depth.
Over (N, +, *) this counts minimal strategy / proof trees.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from blunderbust.mate import (
    BooleanAlgebra,
    ProofCountAlgebra,
    QuantifierAlgebra,
    ReliabilityAlgebra,
    TropicalAlgebra,
)


@dataclass
class AttackDefenseNode:
    """Node in an alternating Attack-Defense Tree / Fault Tree.

    kind:
      - 'OR':   attacker choice / parallel redundancy (1 - prod(1 - v_i))
      - 'AND':  defender requirement / series dependency (prod(v_i))
      - 'LEAF': basic event with boolean truth `active`, probability `prob`,
                and cost `cost`.
    """

    name: str
    kind: str  # 'OR', 'AND', 'LEAF'
    children: List["AttackDefenseNode"] = field(default_factory=list)
    active: bool = True
    prob: float = 0.5
    cost: float = 1.0


def evaluate_adtree(node: AttackDefenseNode, mode: str = "reliability", p_override: Optional[float] = None):
    """Evaluate an Attack-Defense / Fault Tree across any of the four algebraic carriers."""
    if node.kind == "LEAF":
        if mode == "boolean":
            return 1 if node.active else 0
        if mode == "reliability":
            return (p_override if p_override is not None else node.prob) if node.active else 0.0
        if mode == "tropical":
            return node.cost if node.active else float("inf")
        if mode == "count":
            return 1 if node.active else 0
        raise ValueError(f"Unknown mode: {mode}")

    vals = [evaluate_adtree(ch, mode=mode, p_override=p_override) for ch in node.children]
    alg: QuantifierAlgebra
    if mode == "boolean":
        alg = BooleanAlgebra()
    elif mode == "reliability":
        alg = ReliabilityAlgebra()
    elif mode == "tropical":
        alg = TropicalAlgebra()
    elif mode == "count":
        alg = ProofCountAlgebra()
    else:
        raise ValueError(f"Unknown mode: {mode}")

    if node.kind == "OR":
        if mode == "tropical":
            return min(vals) if vals else float("inf")
        return alg.combine_attacker(vals)
    if node.kind == "AND":
        if mode == "tropical":
            return sum(vals) if all(v != float("inf") for v in vals) else float("inf")
        return alg.combine_defender(vals)
    raise ValueError(f"Unknown node kind: {node.kind}")


def reliability_curve(
    root: AttackDefenseNode,
    grid: Sequence[float] = (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0),
) -> List[Tuple[float, float]]:
    """Evaluate exact Moore-Shannon reliability polynomial R(p) across p in grid."""
    return [(float(p), float(evaluate_adtree(root, mode="reliability", p_override=float(p)))) for p in grid]


def example_cyber_defense_tree() -> AttackDefenseNode:
    """Construct a realistic 3-tier Cyber-Physical Attack-Defense Tree."""
    return AttackDefenseNode(
        "Compromise Critical Actuator",
        "OR",
        children=[
            AttackDefenseNode(
                "Remote Network Intrusion",
                "AND",
                children=[
                    AttackDefenseNode("Bypass Perimeter Firewall", "OR", children=[
                        AttackDefenseNode("VPN Zero-Day", "LEAF", active=True, prob=0.15, cost=8.0),
                        AttackDefenseNode("Phished Operator Creds", "LEAF", active=True, prob=0.35, cost=3.0),
                    ]),
                    AttackDefenseNode("Pivot to OT Subnet", "LEAF", active=True, prob=0.40, cost=4.0),
                    AttackDefenseNode("Inject Signed Command", "LEAF", active=True, prob=0.25, cost=6.0),
                ],
            ),
            AttackDefenseNode(
                "Supply-Chain Firmware Implant",
                "AND",
                children=[
                    AttackDefenseNode("Compromise Build Server", "LEAF", active=True, prob=0.12, cost=10.0),
                    AttackDefenseNode("Bypass Secure Boot", "LEAF", active=True, prob=0.20, cost=9.0),
                ],
            ),
            AttackDefenseNode(
                "Physical Maintenance Port",
                "AND",
                children=[
                    AttackDefenseNode("Unescorted Facility Entry", "LEAF", active=True, prob=0.18, cost=5.0),
                    AttackDefenseNode("Unlocked Debug Header", "LEAF", active=True, prob=0.60, cost=2.0),
                ],
            ),
        ],
    )
