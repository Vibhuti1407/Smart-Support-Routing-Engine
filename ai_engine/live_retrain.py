from ai_engine.model import EmailClassifierPipeline
from ai_engine.pretrain_new import load_all_datasets
from database.connection import get_db_session
from database.models import Feedback, Ticket
import threading

_RETRAIN_LOCK = threading.Lock()

def execute_live_reinforcement_tuning(min_feedback: int = 5, base_sample_size: int = 1500):
    if not _RETRAIN_LOCK.acquire(blocking=False):
        print("⏳ Retraining already in progress; skipping duplicate trigger.")
        return

    try:   
        print("🔄 Initiating Live Reinforcement Retraining Loop...")
        session = get_db_session()
        try:
            feedback_logs = session.query(Feedback).all()
            if len(feedback_logs) < min_feedback:
                print(
                    f"ℹ Retraining skipped. Only {len(feedback_logs)} updates found."
                    f" Need at least {min_feedback}."
                )
                return

            texts, depts, prios = [], [], []
            seen_ticket_ids = set()

            for log in feedback_logs:
                if log.ticket_id in seen_ticket_ids:
                    continue
                ticket = session.query(Ticket).filter_by(ticket_id=log.ticket_id).first()
                if ticket and ticket.body:
                    seen_ticket_ids.add(log.ticket_id)
                    texts.append(ticket.body)
                    depts.append(log.human_corrected_dept)
                    prios.append(ticket.priority or "Medium")
        finally:
            session.close()

        # Mix in baseline dataset rows to prevent catastrophic forgetting
        try:
            base_df = load_all_datasets()
            if not base_df.empty:
                sample_n = min(len(base_df), base_sample_size)
                sampled = base_df.sample(n=sample_n, random_state=42)
                texts.extend(sampled["text"].tolist())
                depts.extend(sampled["department"].tolist())
                prios.extend(sampled["priority"].tolist())
        except Exception as e:
            print(f"⚠️ Could not load baseline dataset for replay mix: {e}")

        if not texts:
            print("⚠️ No training samples available; skipping retrain.")
            return

        pipeline = EmailClassifierPipeline()
        pipeline.train(texts, depts, prios)
        pipeline.save_model()
        print("🎯 Reinforcement optimization loop completed. Live weights updated.")
    finally:
        _RETRAIN_LOCK.release()

if __name__ == "__main__":
  execute_live_reinforcement_tuning()