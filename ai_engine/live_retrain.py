import os
import pandas as pd
from database.connection import get_db_session
from database.models import Feedback, Ticket
from ai_engine.model import EmailClassifierPipeline

def execute_live_reinforcement_tuning():
    print("🔄 Initiating Live Reinforcement Retraining Loop...")
    session = get_db_session()
    
    # 1. Fetch historical human corrections from the RL feedback table
    feedback_logs = session.query(Feedback).all()
    
    if len(feedback_logs) < 5: 
        # Safety gate: Wait until we have enough corrections to avoid overfitting to a single sample
        print(f"ℹ Retraining skipped. Only {len(feedback_logs)} updates found. Need at least 5 corrections.")
        session.close()
        return

    print(f"📈 Extracting {len(feedback_logs)} human overrides to recalculate reward weights...")

    corrected_texts = []
    corrected_depts = []
    corrected_prios = []

    for log in feedback_logs:
        # Retrieve the original text associated with the flagged mistake
        ticket = session.query(Ticket).filter_by(ticket_id=log.ticket_id).first()
        if ticket:
            corrected_texts.append(ticket.body)
            # Use the corrected choice provided by the human manager
            corrected_depts.append(log.human_corrected_dept)
            corrected_prios.append(ticket.priority)

    session.close()

    # 2. Re-instantiate the model pipeline
    pipeline = EmailClassifierPipeline.load_model()
    if not pipeline:
        pipeline = EmailClassifierPipeline()

    # 3. Dynamic Fine-Tuning 
    # For a production setup, you would mix these new corrections back into a balanced subset of your 
    # original Kaggle training data to prevent catastrophic forgetting.
    pipeline.train(corrected_texts, corrected_depts, corrected_prios)
    pipeline.save_model()
    
    print("🎯 Reinforcement optimization loop completed successfully. Live weights updated.")

if __name__ == "__main__":
    execute_live_reinforcement_tuning()