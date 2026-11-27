import os
import pandas as pd
from ai_engine.model import EmailClassifierPipeline

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Tweak filename based on your chosen Kaggle download naming schema
KAGGLE_DATA_PATH = os.path.join(BASE_DIR, "data", "raw", "support_tickets_dataset.csv")

def run_pretraining_pipeline():
    print("⏳ Beginning Supervised Pre-Training Stage...")
    
    if not os.path.exists(KAGGLE_DATA_PATH):
        raise FileNotFoundError(f"Missing base dataset! Please deposit Kaggle CSV to: {KAGGLE_DATA_PATH}")

    # Load dataset
    df = pd.read_csv(KAGGLE_DATA_PATH)
    
    # --- MOCK PREPARATION FOR DEMO PURPOSES ---
    # Ensure columns match expected nomenclature. Adjust these mappings based on your dataset columns.
    # We expect text field input column, department labels column, and priority target maps.
    text_col = 'issue_description'
    dept_col = 'issue_category'
    prio_col = 'priority'

    # Clean rows with missing data
    df = df.dropna(subset=[text_col, dept_col, prio_col])

    # Standardize system target maps to match your database structure
    # This prevents naming discrepancies across your Streamlit application dropdown options   
    dept_mapping = {
        'Product Defect': 'Technical Support',
        'Damaged in Transit': 'Logistic',
        'Warranty Claim': 'Technical Support',
        'Billing Issue': 'Billing & Finance',
        'Late Delivery': 'Logistic',
        'Wrong Item Delivered': 'Logistic',
        'Size/Fit Mismatch': 'Sales',
        'Not as Described': 'Sales',
        'Other': 'Customer Service'
    }
        
    df[dept_col] = df[dept_col].map(dept_mapping).fillna('Customer Service')
    df[prio_col] = df[prio_col].fillna('Medium')

    texts = df[text_col].astype(str).tolist()
    depts = df[dept_col].tolist()
    prios = df[prio_col].tolist()

    # Instantiate, train, and serialize model
    pipeline = EmailClassifierPipeline()
    pipeline.train(texts, depts, prios)
    pipeline.save_model()
    print("🚀 Initial baseline AI Pre-Training complete. Ready for live inferences.")

if __name__ == "__main__":
    run_pretraining_pipeline()