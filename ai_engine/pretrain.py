import os
import pandas as pd
from ai_engine.model import EmailClassifierPipeline

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DATA_DIR = os.path.join(BASE_DIR, "data", "raw")

DATASET_FILES = {
    "primary": os.path.join(RAW_DATA_DIR, "support_tickets_dataset.csv"),
    "clean_tickets": os.path.join(RAW_DATA_DIR, "customer_support_tickets_clean.csv"),
    "multi_lang": os.path.join(RAW_DATA_DIR, "dataset-tickets-multi-lang-4-20k.csv"),
    "raw_tickets": os.path.join(RAW_DATA_DIR, "customer_support_tickets.csv"),
}

DEPT_MAPPING = {
    # From support_tickets_dataset.csv (issue_category)
    "Product Defect": "Technical Support",
    "Warranty Claim": "Technical Support",
    "Damaged in Transit": "Returns & Warehouse",
    "Not as Described": "Returns & Warehouse",
    "Size/Fit Mismatch": "Returns & Warehouse",
    "Late Delivery": "Logistic / Delivery",
    "Wrong Item Delivered": "Logistic / Delivery",
    "Billing Issue": "Billing & Finance",
    "Other": "Sales / Pre-order",

    # From customer_support_tickets_clean.csv & customer_support_tickets.csv (Ticket Type)
    "Technical issue": "Technical Support",
    "Billing inquiry": "Billing & Finance",
    "Refund request": "Billing & Finance",
    "Cancellation request": "Returns & Warehouse",
    "Product inquiry": "Sales / Pre-order",

    # From dataset-tickets-multi-lang-4-20k.csv (queue)
    "Technical Support": "Technical Support",
    "Product Support": "Technical Support",
    "IT Support": "Technical Support",
    "Service Outages and Maintenance": "Technical Support",
    "Returns and Exchanges": "Returns & Warehouse",
    "Billing and Payments": "Billing & Finance",
    "Sales and Pre-Sales": "Sales / Pre-order",
    "Customer Service": "Sales / Pre-order",
    "General Inquiry": "Sales / Pre-order",
}

VALID_PRIORITIES = {"Critical", "High", "Medium", "Low"}


def _normalize_priority(val) -> str:
    if pd.isna(val):
        return "Medium"
    cleaned = str(val).strip().capitalize()
    return cleaned if cleaned in VALID_PRIORITIES else "Medium"


def _combine_text(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    present = [c for c in cols if c in df.columns]
    if not present:
        raise ValueError(f"None of the expected text columns {cols} found in dataframe.")
    combined = df[present].fillna("").astype(str).agg(" ".join, axis=1)
    return combined.str.replace(r"\s+", " ", regex=True).str.strip()


def load_primary_dataset(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    out = pd.DataFrame({
        "text": _combine_text(df, ["product_name", "issue_category", "issue_description"]),
        "department": df["issue_category"].map(DEPT_MAPPING),
        "priority": df["priority"].apply(_normalize_priority),
    })
    return out


def load_clean_tickets_dataset(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    out = pd.DataFrame({
        "text": _combine_text(df, ["Product Purchased", "Ticket Subject", "Ticket Description"]),
        "department": df["Ticket Type"].map(DEPT_MAPPING),
        "priority": df["Ticket Priority"].apply(_normalize_priority),
    })
    return out


def load_multilang_dataset(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "language" in df.columns:
        df = df[df["language"].astype(str).str.lower() == "en"].copy()
    out = pd.DataFrame({
        "text": _combine_text(df, ["subject", "body"]),
        "department": df["queue"].map(DEPT_MAPPING),
        "priority": df["priority"].apply(_normalize_priority),
    })
    return out


def load_raw_tickets_dataset(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    out = pd.DataFrame({
        "text": _combine_text(df, ["Product Purchased", "Ticket Subject", "Ticket Description"]),
        "department": df["Ticket Type"].map(DEPT_MAPPING),
        "priority": df["Ticket Priority"].apply(_normalize_priority),
    })
    return out


LOADERS = {
    "primary": load_primary_dataset,
    "clean_tickets": load_clean_tickets_dataset,
    "multi_lang": load_multilang_dataset,
    "raw_tickets": load_raw_tickets_dataset,
}


def load_all_datasets() -> pd.DataFrame:
    frames = []
    missing_files = []

    for key, path in DATASET_FILES.items():
        if not os.path.exists(path):
            missing_files.append(path)
            continue
        loader = LOADERS[key]
        part = loader(path)
        part["source_dataset"] = key
        print(f"  Loaded '{os.path.basename(path)}' -> {len(part)} rows")
        frames.append(part)

    if not frames:
        raise FileNotFoundError(f"No datasets found in: {RAW_DATA_DIR}")

    if missing_files:
        print("⚠️ Skipped missing files:", missing_files)

    merged = pd.concat(frames, ignore_index=True)
    merged = merged.dropna(subset=["text", "department", "priority"])
    merged = merged[merged["text"].str.len() > 0]
    merged = merged.drop_duplicates(subset=["text", "department"]).reset_index(drop=True)
    merged = merged.sample(frac=1.0, random_state=42).reset_index(drop=True)
    return merged


def run_pretraining_pipeline():
    print("⏳ Beginning Supervised Pre-Training Stage across datasets...")
    df = load_all_datasets()
    print(f"✅ Combined clean training rows: {len(df)}")
    print("Department distribution:\n", df["department"].value_counts().to_dict())
    print("Priority distribution:\n", df["priority"].value_counts().to_dict())

    texts = df["text"].tolist()
    depts = df["department"].tolist()
    prios = df["priority"].tolist()

    pipeline = EmailClassifierPipeline()
    pipeline.train(texts, depts, prios)
    pipeline.save_model()
    print("🚀 Initial baseline AI Pre-Training complete. Ready for live inferences.")


if __name__ == "__main__":
    run_pretraining_pipeline()