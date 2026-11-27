import os
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "ai_engine", "artifacts")

# Ensure artifacts directory exists to save model weights
os.makedirs(MODEL_DIR, exist_ok=True)

class EmailClassifierPipeline:
    def __init__(self):
        # We build two distinct internal sub-pipelines for both targets
        # self.dept_pipeline = Pipeline([
        #     ('tfidf', TfidfVectorizer(stop_words='english', max_features=5000, ngram_range=(1, 2))),
        #     ('clf', LogisticRegression(max_iter=1000, solver='lbfgs'))
        # ])
        
        self.dept_pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(stop_words='english', max_features=15000, ngram_range=(1, 3), sublinear_tf=True )),
            ('clf', LogisticRegression( max_iter=1000, class_weight='balanced', C=2.0 ))
        ])
        
        self.priority_pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(stop_words='english', max_features=3000, ngram_range=(1, 2))),
            ('clf', LogisticRegression(max_iter=1000, solver='lbfgs'))
        ])

    def train(self, texts, dept_labels, priority_labels):
        """Fits both model layers concurrently on clean dataset input maps."""
        self.dept_pipeline.fit(texts, dept_labels)
        self.priority_pipeline.fit(texts, priority_labels)

    def predict(self, text):
        """Outputs explicit string predictions for a given input email string."""
        dept_pred = self.dept_pipeline.predict([text])[0]
        priority_pred = self.priority_pipeline.predict([text])[0]
        return dept_pred, priority_pred

    def save_model(self):
        """Saves current state weights securely to model artifact files."""
        joblib.dump(self.dept_pipeline, os.path.join(MODEL_DIR, "dept_model.pkl"))
        joblib.dump(self.priority_pipeline, os.path.join(MODEL_DIR, "priority_model.pkl"))
        print("✔ AI Model state pipelines saved to artifacts disk paths.")

    @classmethod
    def load_model(cls):
        """Loads and instantiates active persistent pipeline states from files."""
        instance = cls()
        dept_path = os.path.join(MODEL_DIR, "dept_model.pkl")
        priority_path = os.path.join(MODEL_DIR, "priority_model.pkl")
        
        if os.path.exists(dept_path) and os.path.exists(priority_path):
            instance.dept_pipeline = joblib.load(dept_path)
            instance.priority_pipeline = joblib.load(priority_path)
            return instance
        else:
            return None