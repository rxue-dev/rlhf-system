"""Seed script: generates synthetic annotations for quality metrics testing.

Creates multiple labelers with enough annotations to produce meaningful metrics,
including 2-3 intentionally anomalous labelers. Then triggers recomputation.

Usage:
    cd annotator/backend
    python seed_quality.py
"""

import random
from datetime import datetime, timezone, timedelta

from database import get_connection, init_db

LABELERS = [
    "alice",
    "bob",
    "carol",
    "dave",
    "eve",
    "frank",
    "grace",
]

ANOMALOUS_HIGH_POSITIVE = "eve"
ANOMALOUS_LOW_KAPPA = "frank"
ANOMALOUS_ALWAYS_B = "grace"

ANNOTATIONS_PER_LABELER = 60


def seed_annotations():
    init_db()
    conn = get_connection()

    pairs = conn.execute("SELECT id FROM prompt_pairs").fetchall()
    pair_ids = [r["id"] for r in pairs]

    if len(pair_ids) < ANNOTATIONS_PER_LABELER:
        print(f"Need at least {ANNOTATIONS_PER_LABELER} prompt pairs for meaningful metrics. Seeding additional pairs...")
        now = datetime.now(timezone.utc).isoformat()
        topics = [
            "machine learning", "Docker containers", "REST APIs", "Git version control",
            "database indexes", "recursion", "TCP/IP networking", "microservices",
            "CI/CD pipelines", "OAuth authentication", "design patterns", "Big O notation",
            "Kubernetes", "event-driven architecture", "load balancers", "caching strategies",
            "GraphQL vs REST", "serverless computing", "message queues", "database sharding",
            "API rate limiting", "WebSockets", "DNS resolution", "TLS/SSL encryption",
            "consensus algorithms", "bloom filters", "hash tables", "binary search trees",
            "dynamic programming", "graph algorithms", "sorting algorithms", "concurrency models",
            "garbage collection", "virtual memory", "process scheduling", "file systems",
            "network protocols", "distributed transactions", "CAP theorem tradeoffs",
            "eventual consistency", "leader election", "service mesh", "observability",
            "chaos engineering", "feature flags", "A/B testing", "blue-green deployments",
            "canary releases", "infrastructure as code", "immutable infrastructure",
            "zero-trust security", "data serialization", "protocol buffers",
            "compiler design", "JIT compilation", "memory allocation", "thread safety",
            "lock-free data structures", "actor model", "coroutines", "async/await patterns",
        ]
        needed = ANNOTATIONS_PER_LABELER - len(pair_ids)
        for i in range(needed):
            topic = topics[i % len(topics)]
            conn.execute(
                "INSERT INTO prompt_pairs (prompt, response_a, response_b, model_a, model_b, created_at) VALUES (?,?,?,?,?,?)",
                (
                    f"Explain {topic} in simple terms.",
                    f"Response A about {topic}: a concise and practical explanation focusing on real-world usage.",
                    f"Response B about {topic}: a detailed technical explanation with theoretical background.",
                    "claude-3-sonnet", "gpt-4o", now,
                ),
            )
        conn.commit()
        pairs = conn.execute("SELECT id FROM prompt_pairs").fetchall()
        pair_ids = [r["id"] for r in pairs]

    existing = conn.execute("SELECT COUNT(*) FROM annotations").fetchone()[0]
    print(f"Existing annotations: {existing}")

    base_time = datetime.now(timezone.utc) - timedelta(days=7)
    inserted = 0

    for labeler in LABELERS:
        existing_for_labeler = conn.execute(
            "SELECT pair_id FROM annotations WHERE annotator_id = ?", (labeler,)
        ).fetchall()
        already_done = {r["pair_id"] for r in existing_for_labeler}

        available = [pid for pid in pair_ids if pid not in already_done]
        random.shuffle(available)
        target_count = ANNOTATIONS_PER_LABELER - len(already_done)
        if target_count <= 0:
            continue

        to_annotate = available[:target_count]
        if len(to_annotate) < target_count:
            to_annotate = available

        for i, pid in enumerate(to_annotate):
            ts = (base_time + timedelta(hours=i * 2, minutes=random.randint(0, 59))).isoformat()

            if labeler == ANOMALOUS_HIGH_POSITIVE:
                preferred = "response_a" if random.random() < 0.92 else "response_b"
            elif labeler == ANOMALOUS_LOW_KAPPA:
                preferred = random.choice(["response_a", "response_b", "tie"])
            elif labeler == ANOMALOUS_ALWAYS_B:
                preferred = "response_b" if random.random() < 0.93 else "response_a"
            else:
                r = random.random()
                if r < 0.55:
                    preferred = "response_a"
                elif r < 0.90:
                    preferred = "response_b"
                else:
                    preferred = "tie"

            shown_as = random.choice(["A", "B"])
            conn.execute(
                """INSERT INTO annotations (pair_id, annotator_id, preferred, rationale, response_a_shown_as, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (pid, labeler, preferred, None, shown_as, ts),
            )
            inserted += 1

    conn.commit()
    print(f"Inserted {inserted} synthetic annotations across {len(LABELERS)} labelers")
    print(f"Anomalous labelers: {ANOMALOUS_HIGH_POSITIVE} (high positive rate), "
          f"{ANOMALOUS_LOW_KAPPA} (random/low kappa), {ANOMALOUS_ALWAYS_B} (always picks B)")

    # Trigger recomputation
    print("\nRecomputing quality metrics...")
    conn.close()

    from routers.quality import recompute_metrics
    result = recompute_metrics()
    print(f"Done: {result.labelers_updated} labelers updated at {result.recomputed_at}")


if __name__ == "__main__":
    seed_annotations()
