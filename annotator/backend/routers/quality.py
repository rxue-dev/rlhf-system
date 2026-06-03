from typing import Optional, List, Dict
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime, timezone
import math

from database import get_connection

router = APIRouter(prefix="/api/quality", tags=["quality"])


class SummaryResponse(BaseModel):
    total_labelers: int
    total_annotations: int
    flagged_count: int
    avg_kappa: Optional[float]
    last_computed_at: Optional[str]


class LabelerMetric(BaseModel):
    labeler_id: str
    total_annotations: int
    agreement_rate: float
    cohens_kappa: float
    positive_rate: float
    z_score: float
    is_anomalous: bool
    anomaly_reason: Optional[str]
    computed_at: str


class LabelerAnnotationDetail(BaseModel):
    pair_id: int
    prompt_excerpt: str
    preferred: str
    rationale: Optional[str]
    created_at: str


class LabelerDetailResponse(BaseModel):
    labeler_id: str
    total_annotations: int
    is_anomalous: bool
    anomaly_reason: Optional[str]
    metrics_history: List[LabelerMetric]
    recent_annotations: List[LabelerAnnotationDetail]


class AnomalyEntry(BaseModel):
    labeler_id: str
    cohens_kappa: float
    positive_rate: float
    z_score: float
    anomaly_reason: Optional[str]


class RecomputeResponse(BaseModel):
    recomputed_at: str
    labelers_updated: int


@router.get("/summary", response_model=SummaryResponse)
def get_summary():
    conn = get_connection()
    total_labelers = conn.execute(
        "SELECT COUNT(DISTINCT labeler_id) FROM quality_metrics"
    ).fetchone()[0]
    total_annotations = conn.execute("SELECT COUNT(*) FROM annotations").fetchone()[0]
    flagged_count = conn.execute(
        "SELECT COUNT(DISTINCT labeler_id) FROM quality_metrics WHERE is_anomalous = 1"
    ).fetchone()[0]
    avg_row = conn.execute(
        "SELECT AVG(cohens_kappa) FROM quality_metrics"
    ).fetchone()
    avg_kappa = avg_row[0] if avg_row[0] is not None else None
    last_row = conn.execute(
        "SELECT MAX(computed_at) FROM quality_metrics"
    ).fetchone()
    last_computed_at = last_row[0] if last_row else None
    conn.close()
    return SummaryResponse(
        total_labelers=total_labelers,
        total_annotations=total_annotations,
        flagged_count=flagged_count,
        avg_kappa=round(avg_kappa, 4) if avg_kappa is not None else None,
        last_computed_at=last_computed_at,
    )


@router.get("/labelers", response_model=List[LabelerMetric])
def get_labelers():
    conn = get_connection()
    rows = conn.execute("""
        SELECT qm.* FROM quality_metrics qm
        INNER JOIN (
            SELECT labeler_id, MAX(computed_at) as max_computed
            FROM quality_metrics
            GROUP BY labeler_id
        ) latest ON qm.labeler_id = latest.labeler_id AND qm.computed_at = latest.max_computed
        ORDER BY qm.labeler_id
    """).fetchall()
    conn.close()
    return [
        LabelerMetric(
            labeler_id=r["labeler_id"],
            total_annotations=r["total_annotations"],
            agreement_rate=r["agreement_rate"],
            cohens_kappa=r["cohens_kappa"],
            positive_rate=r["positive_rate"],
            z_score=r["z_score"],
            is_anomalous=bool(r["is_anomalous"]),
            anomaly_reason=r["anomaly_reason"],
            computed_at=r["computed_at"],
        )
        for r in rows
    ]


@router.get("/labelers/{labeler_id}", response_model=LabelerDetailResponse)
def get_labeler_detail(labeler_id: str):
    conn = get_connection()

    metrics_rows = conn.execute(
        "SELECT * FROM quality_metrics WHERE labeler_id = ? ORDER BY computed_at ASC",
        (labeler_id,),
    ).fetchall()

    if not metrics_rows:
        conn.close()
        raise HTTPException(status_code=404, detail="Labeler not found in quality metrics")

    latest = metrics_rows[-1]

    annotation_rows = conn.execute(
        """
        SELECT a.pair_id, p.prompt, a.preferred, a.rationale, a.created_at
        FROM annotations a
        JOIN prompt_pairs p ON p.id = a.pair_id
        WHERE a.annotator_id = ?
        ORDER BY a.created_at DESC
        LIMIT 20
        """,
        (labeler_id,),
    ).fetchall()
    conn.close()

    return LabelerDetailResponse(
        labeler_id=labeler_id,
        total_annotations=latest["total_annotations"],
        is_anomalous=bool(latest["is_anomalous"]),
        anomaly_reason=latest["anomaly_reason"],
        metrics_history=[
            LabelerMetric(
                labeler_id=r["labeler_id"],
                total_annotations=r["total_annotations"],
                agreement_rate=r["agreement_rate"],
                cohens_kappa=r["cohens_kappa"],
                positive_rate=r["positive_rate"],
                z_score=r["z_score"],
                is_anomalous=bool(r["is_anomalous"]),
                anomaly_reason=r["anomaly_reason"],
                computed_at=r["computed_at"],
            )
            for r in metrics_rows
        ],
        recent_annotations=[
            LabelerAnnotationDetail(
                pair_id=r["pair_id"],
                prompt_excerpt=r["prompt"][:80],
                preferred=r["preferred"],
                rationale=r["rationale"],
                created_at=r["created_at"],
            )
            for r in annotation_rows
        ],
    )


@router.get("/anomalies", response_model=List[AnomalyEntry])
def get_anomalies():
    conn = get_connection()
    rows = conn.execute("""
        SELECT qm.* FROM quality_metrics qm
        INNER JOIN (
            SELECT labeler_id, MAX(computed_at) as max_computed
            FROM quality_metrics
            GROUP BY labeler_id
        ) latest ON qm.labeler_id = latest.labeler_id AND qm.computed_at = latest.max_computed
        WHERE qm.is_anomalous = 1
        ORDER BY qm.z_score DESC
    """).fetchall()
    conn.close()
    return [
        AnomalyEntry(
            labeler_id=r["labeler_id"],
            cohens_kappa=r["cohens_kappa"],
            positive_rate=r["positive_rate"],
            z_score=r["z_score"],
            anomaly_reason=r["anomaly_reason"],
        )
        for r in rows
    ]


@router.post("/recompute", response_model=RecomputeResponse)
def recompute_metrics():
    conn = get_connection()
    now = datetime.now(timezone.utc).isoformat()

    labelers = conn.execute(
        "SELECT DISTINCT annotator_id FROM annotations"
    ).fetchall()
    labeler_ids = [r["annotator_id"] for r in labelers]

    if not labeler_ids:
        conn.close()
        return RecomputeResponse(recomputed_at=now, labelers_updated=0)

    all_annotations = conn.execute("""
        SELECT pair_id, annotator_id, preferred FROM annotations
    """).fetchall()

    pair_annotations: Dict[int, List[Dict]] = {}
    for a in all_annotations:
        pid = a["pair_id"]
        if pid not in pair_annotations:
            pair_annotations[pid] = []
        pair_annotations[pid].append({"annotator_id": a["annotator_id"], "preferred": a["preferred"]})

    # Compute majority vote for each pair (only pairs with multiple annotations)
    majority_votes: Dict[int, str] = {}
    for pid, anns in pair_annotations.items():
        if len(anns) < 2:
            continue
        votes: Dict[str, int] = {}
        for a in anns:
            votes[a["preferred"]] = votes.get(a["preferred"], 0) + 1
        majority_votes[pid] = max(votes, key=lambda k: votes[k])

    labeler_metrics: List[Dict] = []

    for labeler_id in labeler_ids:
        labeler_anns = [a for a in all_annotations if a["annotator_id"] == labeler_id]
        total = len(labeler_anns)

        agreements = 0
        comparable = 0
        positive_count = 0

        for a in labeler_anns:
            if a["preferred"] == "response_a":
                positive_count += 1

            if a["pair_id"] in majority_votes:
                comparable += 1
                if a["preferred"] == majority_votes[a["pair_id"]]:
                    agreements += 1

        agreement_rate = agreements / comparable if comparable > 0 else 0.0
        positive_rate = positive_count / total if total > 0 else 0.0

        # Cohen's kappa: (Po - Pe) / (1 - Pe)
        po = agreement_rate
        p_a = positive_rate
        p_b = 1.0 - positive_rate
        pe = p_a * p_a + p_b * p_b
        if pe < 1.0:
            cohens_kappa = (po - pe) / (1.0 - pe)
        else:
            cohens_kappa = 1.0 if po == 1.0 else 0.0

        labeler_metrics.append({
            "labeler_id": labeler_id,
            "total_annotations": total,
            "agreement_rate": agreement_rate,
            "cohens_kappa": cohens_kappa,
            "positive_rate": positive_rate,
        })

    kappas = [m["cohens_kappa"] for m in labeler_metrics]
    mean_kappa = sum(kappas) / len(kappas) if kappas else 0.0
    if len(kappas) > 1:
        variance = sum((k - mean_kappa) ** 2 for k in kappas) / len(kappas)
        std_kappa = math.sqrt(variance)
    else:
        std_kappa = 0.0

    for m in labeler_metrics:
        if std_kappa > 0:
            m["z_score"] = (m["cohens_kappa"] - mean_kappa) / std_kappa
        else:
            m["z_score"] = 0.0

        reasons = []
        if abs(m["z_score"]) > 2.0:
            reasons.append(f"Kappa z-score of {m['z_score']:.2f} is more than 2 standard deviations from the mean")
        if m["positive_rate"] > 0.85:
            reasons.append(f"Very high positive rate ({m['positive_rate']:.1%}) — consistently picks response A")
        if m["positive_rate"] < 0.15:
            reasons.append(f"Very low positive rate ({m['positive_rate']:.1%}) — consistently picks response B")

        m["is_anomalous"] = len(reasons) > 0
        m["anomaly_reason"] = "; ".join(reasons) if reasons else None

    conn.execute("DELETE FROM quality_metrics")
    for m in labeler_metrics:
        conn.execute(
            """INSERT INTO quality_metrics
               (labeler_id, computed_at, total_annotations, agreement_rate, cohens_kappa,
                positive_rate, z_score, is_anomalous, anomaly_reason)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                m["labeler_id"], now, m["total_annotations"], m["agreement_rate"],
                m["cohens_kappa"], m["positive_rate"], m["z_score"],
                1 if m["is_anomalous"] else 0, m["anomaly_reason"],
            ),
        )
    conn.commit()
    conn.close()

    return RecomputeResponse(recomputed_at=now, labelers_updated=len(labeler_metrics))
