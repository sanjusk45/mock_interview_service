# app/scripts/recompute_counts.py
#
# One-off maintenance script: the domains.topics_count / domains.questions_count
# and topics.questions_count columns are cached counters that older code never
# updated on create/delete, so existing rows in the database can show "0"
# even though topics/questions exist. This recalculates every counter from
# the actual data and writes the correct values back.
#
# Run once, from the `app` project root, after deploying the counter fix:
#
#     python -m app.scripts.recompute_counts
#
import asyncio
from sqlalchemy import select, func

from app.database.database import AsyncSessionLocal
from app.models.domain_model import Domain
from app.models.topic_model import Topic
from app.models.question_model import Question


async def recompute_counts() -> None:
    async with AsyncSessionLocal() as db:
        domains = (await db.execute(select(Domain))).scalars().all()
        topics = (await db.execute(select(Topic))).scalars().all()

        # question count per topic
        q_counts_by_topic = dict(
            (await db.execute(
                select(Question.topic_id, func.count()).group_by(Question.topic_id)
            )).all()
        )

        # topic count per domain
        t_counts_by_domain = dict(
            (await db.execute(
                select(Topic.domain_id, func.count()).group_by(Topic.domain_id)
            )).all()
        )

        topic_domain = {t.id: t.domain_id for t in topics}

        # question count per domain (sum over its topics)
        q_counts_by_domain: dict = {}
        for topic in topics:
            q_counts_by_domain[topic.domain_id] = (
                q_counts_by_domain.get(topic.domain_id, 0)
                + q_counts_by_topic.get(topic.id, 0)
            )

        updated_topics = 0
        for topic in topics:
            correct = q_counts_by_topic.get(topic.id, 0)
            if topic.questions_count != correct:
                topic.questions_count = correct
                updated_topics += 1

        updated_domains = 0
        for domain in domains:
            correct_topics = t_counts_by_domain.get(domain.id, 0)
            correct_questions = q_counts_by_domain.get(domain.id, 0)
            if domain.topics_count != correct_topics or domain.questions_count != correct_questions:
                domain.topics_count = correct_topics
                domain.questions_count = correct_questions
                updated_domains += 1

        await db.commit()
        print(f"Recomputed counts: {updated_domains} domain(s) and {updated_topics} topic(s) corrected.")


if __name__ == "__main__":
    asyncio.run(recompute_counts())