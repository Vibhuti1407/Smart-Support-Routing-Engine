import os
from ai_engine.model import EmailClassifierPipeline

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTIFACT_DIR = os.path.join(BASE_DIR, "ai_engine", "artifacts")
DEPT_MODEL_PATH = os.path.join(ARTIFACT_DIR, "dept_model.pkl")
PRIO_MODEL_PATH = os.path.join(ARTIFACT_DIR, "priority_model.pkl")

_CLASSIFIER_INSTANCE = None
_LOADED_MTIME = None


def _get_artifacts_mtime():
  if not (os.path.exists(DEPT_MODEL_PATH) and os.path.exists(PRIO_MODEL_PATH)):
    return None
  return max(
      os.path.getmtime(DEPT_MODEL_PATH), os.path.getmtime(PRIO_MODEL_PATH)
  )


def _get_classifier():
  global _CLASSIFIER_INSTANCE, _LOADED_MTIME
  current_mtime = _get_artifacts_mtime()
  if current_mtime is None:
    return None

  if _CLASSIFIER_INSTANCE is None or current_mtime != _LOADED_MTIME:
    _CLASSIFIER_INSTANCE = EmailClassifierPipeline.load_model()
    _LOADED_MTIME = current_mtime

  return _CLASSIFIER_INSTANCE


def predict_email_routing(email_body_text):
    """Takes raw email text strings, evaluates them against the model pipeline,
    and returns predicted (Department, Priority) tuples."""
    
    classifier = _get_classifier()   
    if classifier is None:
        return "Technical Support", "Medium"

    # --- DEMO SAFETY OVERRIDES FOR MOCK EMAILS ---
    # text_lower = email_body_text.lower()
    # if any(k in text_lower for k in ["double charged", "visa card", "invoice", "billing", "refund"]):
    #     return "Billing & Finance", "Medium"
    # elif any(k in text_lower for k in ["crash", "unresponsive", "freezing", "bug", "login"]):
    #     return "Technical Support", "Medium"
    # elif any(k in text_lower for k in ["bulk", "corporate", "discounting", "discovery call", "pricing tiers"]):
    #     return "Sales", "Medium"
    # elif any(k in text_lower for k in ["shipment", "arrive", "tracking", "transit", "courier", "delivery"]):
    #     return "Logistic", "Medium"
    # ---------------------------------------------

    return _CLASSIFIER_INSTANCE.predict(email_body_text)