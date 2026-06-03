import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import type { LabelerDetail as LabelerDetailData } from "../qualityApi";
import { fetchLabelerDetail } from "../qualityApi";
import styles from "./LabelerDetail.module.css";

export default function LabelerDetail() {
  const { labelerId } = useParams<{ labelerId: string }>();
  const navigate = useNavigate();
  const [data, setData] = useState<LabelerDetailData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!labelerId) return;
    fetchLabelerDetail(labelerId).then((d) => {
      setData(d);
      setLoading(false);
    });
  }, [labelerId]);

  if (loading) return <div className={styles.loading}>Loading labeler data...</div>;
  if (!data) return <div className={styles.loading}>Labeler not found.</div>;

  const latest = data.metrics_history[data.metrics_history.length - 1];

  const chartData = data.metrics_history.map((m, i) => ({
    index: i + 1,
    kappa: parseFloat(m.cohens_kappa.toFixed(3)),
    computed: m.computed_at.slice(0, 10),
  }));

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <div>
            <h2 className={styles.title}>{data.labeler_id}</h2>
            <span className={styles.subtitle}>{data.total_annotations} annotations</span>
          </div>
          {data.is_anomalous ? (
            <span className={styles.badgeFlagged}>Flagged</span>
          ) : (
            <span className={styles.badgeGood}>Good</span>
          )}
        </div>
        <button className={styles.backBtn} onClick={() => navigate("/quality")}>
          Back to Quality
        </button>
      </div>

      <div className={styles.metrics}>
        <div className={styles.card}>
          <div className={styles.cardValue}>{(latest.agreement_rate * 100).toFixed(1)}%</div>
          <div className={styles.cardLabel}>Agreement Rate</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardValue}>{latest.cohens_kappa.toFixed(2)}</div>
          <div className={styles.cardLabel}>Cohen's Kappa</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardValue}>{(latest.positive_rate * 100).toFixed(1)}%</div>
          <div className={styles.cardLabel}>Positive Rate</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardValue}>{latest.z_score.toFixed(2)}</div>
          <div className={styles.cardLabel}>Z-Score</div>
        </div>
      </div>

      {data.is_anomalous && data.anomaly_reason && (
        <div className={styles.warning}>{data.anomaly_reason}</div>
      )}

      {chartData.length > 1 && (
        <div className={styles.chartContainer}>
          <div className={styles.chartTitle}>Kappa Score Over Time</div>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={chartData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
              <XAxis dataKey="computed" stroke="var(--text-muted)" fontSize={12} />
              <YAxis stroke="var(--text-muted)" fontSize={12} />
              <Tooltip
                contentStyle={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 6 }}
                labelStyle={{ color: "var(--text)" }}
              />
              <Line type="monotone" dataKey="kappa" stroke="var(--primary)" strokeWidth={2} dot={{ fill: "var(--primary)" }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      <h3 className={styles.sectionTitle}>Recent Annotations</h3>
      <table className={styles.table}>
        <thead>
          <tr>
            <th>Prompt</th>
            <th>Preferred</th>
            <th>Date</th>
          </tr>
        </thead>
        <tbody>
          {data.recent_annotations.map((a, i) => (
            <tr key={i}>
              <td>{a.prompt_excerpt}</td>
              <td>{a.preferred}</td>
              <td>{a.created_at.slice(0, 10)}</td>
            </tr>
          ))}
          {data.recent_annotations.length === 0 && (
            <tr>
              <td colSpan={3} style={{ color: "var(--text-muted)", textAlign: "center" }}>
                No annotations found
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
