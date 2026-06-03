import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ResponsiveContainer } from "recharts";
import type { QualitySummary, LabelerMetric } from "../qualityApi";
import { fetchQualitySummary, fetchQualityLabelers, triggerRecompute } from "../qualityApi";
import styles from "./QualityOverview.module.css";

type SortKey = "labeler_id" | "total_annotations" | "agreement_rate" | "cohens_kappa" | "positive_rate" | "is_anomalous";

export default function QualityOverview() {
  const navigate = useNavigate();
  const [summary, setSummary] = useState<QualitySummary | null>(null);
  const [labelers, setLabelers] = useState<LabelerMetric[]>([]);
  const [loading, setLoading] = useState(true);
  const [recomputing, setRecomputing] = useState(false);
  const [sortKey, setSortKey] = useState<SortKey>("labeler_id");
  const [sortAsc, setSortAsc] = useState(true);

  async function loadData() {
    const [s, l] = await Promise.all([fetchQualitySummary(), fetchQualityLabelers()]);
    setSummary(s);
    setLabelers(l);
    setLoading(false);
  }

  useEffect(() => { loadData(); }, []);

  async function handleRecompute() {
    setRecomputing(true);
    await triggerRecompute();
    await loadData();
    setRecomputing(false);
  }

  function handleSort(key: SortKey) {
    if (sortKey === key) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(true);
    }
  }

  const sorted = [...labelers].sort((a, b) => {
    const av = a[sortKey];
    const bv = b[sortKey];
    if (typeof av === "string" && typeof bv === "string") {
      return sortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
    }
    const an = Number(av);
    const bn = Number(bv);
    return sortAsc ? an - bn : bn - an;
  });

  const chartData = labelers.map((l) => ({
    name: l.labeler_id,
    kappa: parseFloat(l.cohens_kappa.toFixed(3)),
    fill: l.is_anomalous ? "#ef4444" : "#6c8cff",
  }));

  if (loading) return <div className={styles.loading}>Loading quality data...</div>;

  if (!summary || labelers.length === 0) {
    return (
      <div className={styles.container}>
        <div className={styles.header}>
          <h2 className={styles.title}>Quality Dashboard</h2>
          <div className={styles.headerActions}>
            <button className={styles.recomputeBtn} onClick={handleRecompute} disabled={recomputing}>
              {recomputing ? "Computing..." : "Recompute Metrics"}
            </button>
            <button className={styles.backBtn} onClick={() => navigate("/")}>Back</button>
          </div>
        </div>
        <div className={styles.empty}>
          No quality metrics computed yet. Click "Recompute Metrics" to generate them.
        </div>
      </div>
    );
  }

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <h2 className={styles.title}>Quality Dashboard</h2>
        <div className={styles.headerActions}>
          <button className={styles.recomputeBtn} onClick={handleRecompute} disabled={recomputing}>
            {recomputing ? "Computing..." : "Recompute Metrics"}
          </button>
          <button className={styles.backBtn} onClick={() => navigate("/")}>Back</button>
        </div>
      </div>

      <div className={styles.summary}>
        <div className={styles.card}>
          <div className={styles.cardValue}>{summary.total_labelers}</div>
          <div className={styles.cardLabel}>Total Labelers</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardValue}>{summary.total_annotations}</div>
          <div className={styles.cardLabel}>Total Annotations</div>
        </div>
        <div className={styles.card}>
          <div className={summary.flagged_count > 0 ? styles.cardValueWarning : styles.cardValue}>
            {summary.flagged_count}
          </div>
          <div className={styles.cardLabel}>Flagged Labelers</div>
        </div>
        <div className={styles.card}>
          <div className={styles.cardValue}>
            {summary.avg_kappa !== null ? summary.avg_kappa.toFixed(2) : "—"}
          </div>
          <div className={styles.cardLabel}>Avg Cohen's Kappa</div>
        </div>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            <th onClick={() => handleSort("labeler_id")}>Name {sortKey === "labeler_id" ? (sortAsc ? "▲" : "▼") : ""}</th>
            <th onClick={() => handleSort("total_annotations")}>Annotations {sortKey === "total_annotations" ? (sortAsc ? "▲" : "▼") : ""}</th>
            <th onClick={() => handleSort("agreement_rate")}>Agreement {sortKey === "agreement_rate" ? (sortAsc ? "▲" : "▼") : ""}</th>
            <th onClick={() => handleSort("cohens_kappa")}>Kappa {sortKey === "cohens_kappa" ? (sortAsc ? "▲" : "▼") : ""}</th>
            <th onClick={() => handleSort("positive_rate")}>Positive Rate {sortKey === "positive_rate" ? (sortAsc ? "▲" : "▼") : ""}</th>
            <th onClick={() => handleSort("is_anomalous")}>Status {sortKey === "is_anomalous" ? (sortAsc ? "▲" : "▼") : ""}</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((l) => (
            <tr
              key={l.labeler_id}
              className={styles.clickableRow}
              onClick={() => navigate(`/quality/labelers/${encodeURIComponent(l.labeler_id)}`)}
            >
              <td>{l.labeler_id}</td>
              <td>{l.total_annotations}</td>
              <td>{(l.agreement_rate * 100).toFixed(1)}%</td>
              <td>{l.cohens_kappa.toFixed(2)}</td>
              <td>{(l.positive_rate * 100).toFixed(1)}%</td>
              <td>
                {l.is_anomalous ? (
                  <span className={styles.badgeFlagged}>Flagged</span>
                ) : (
                  <span className={styles.badgeGood}>Good</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className={styles.chartContainer}>
        <div className={styles.chartTitle}>Cohen's Kappa by Labeler</div>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={chartData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis dataKey="name" stroke="var(--text-muted)" fontSize={12} />
            <YAxis stroke="var(--text-muted)" fontSize={12} />
            <Tooltip
              contentStyle={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 6 }}
              labelStyle={{ color: "var(--text)" }}
            />
            <ReferenceLine y={0} stroke="var(--border)" />
            <Bar dataKey="kappa" fill="#6c8cff" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
