import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import type { AnomalyEntry } from "../qualityApi";
import { fetchAnomalies } from "../qualityApi";
import styles from "./Anomalies.module.css";

export default function Anomalies() {
  const navigate = useNavigate();
  const [anomalies, setAnomalies] = useState<AnomalyEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAnomalies().then((data) => {
      setAnomalies(data);
      setLoading(false);
    });
  }, []);

  if (loading) return <div className={styles.loading}>Loading anomalies...</div>;

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <h2 className={styles.title}>Flagged Labelers</h2>
        <button className={styles.backBtn} onClick={() => navigate("/quality")}>
          Back to Quality
        </button>
      </div>

      {anomalies.length === 0 ? (
        <div className={styles.empty}>No anomalous labelers detected.</div>
      ) : (
        <div className={styles.list}>
          {anomalies.map((a) => (
            <div
              key={a.labeler_id}
              className={styles.entry}
              onClick={() => navigate(`/quality/labelers/${encodeURIComponent(a.labeler_id)}`)}
            >
              <div className={styles.entryHeader}>
                <span className={styles.entryName}>{a.labeler_id}</span>
                <span className={styles.entryBadge}>Flagged</span>
              </div>
              <div className={styles.entryMetrics}>
                <span>Kappa: {a.cohens_kappa.toFixed(2)}</span>
                <span>Positive Rate: {(a.positive_rate * 100).toFixed(1)}%</span>
                <span>Z-Score: {a.z_score.toFixed(2)}</span>
              </div>
              {a.anomaly_reason && (
                <div className={styles.entryReason}>{a.anomaly_reason}</div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
