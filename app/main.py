## Dynamic root path solver
## Looks up one level from 'app/main.py' to find 'Research Project' root
import os
import sys
root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if root_path not in sys.path:
    sys.path.insert(0, root_path)


import streamlit as st
from database.connection import get_db_session  # SQLAlchemy connection builder
from database.models import User, Ticket, Feedback
from app.auth import init_auth, logout
from app.views.manager_dash import render_manager_view
from app.views.dept_dash import render_department_view

# Instantiate DB connection session
db_session = get_db_session()

try:
    # Evaluate User Sessions
    authenticated = init_auth(db_session, User)

    if authenticated:
        # Sidebar
        st.sidebar.title(f"👋 Hello, {st.session_state.username}")
        st.sidebar.info(f"Role Tier: {st.session_state.role}")
        
        # Dynamic Router Map based on database string role-keys
        if st.session_state.role == "Manager":
            render_manager_view(db_session, Ticket, Feedback)
        else:
            render_department_view(db_session, Ticket, Feedback, user_department=st.session_state.role)
            
        st.sidebar.markdown("---")
        logout()
finally:
    db_session.close()