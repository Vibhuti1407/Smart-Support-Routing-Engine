import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from services.gmail_sender import send_resolution_email
import threading
from ai_engine.live_retrain import execute_live_reinforcement_tuning

def render_department_view(db_session, Ticket, Feedback, user_department):
    st.markdown("""
        <style>
        .block-container { 
            padding-top: 2rem; 
            padding-bottom: 1rem; 
            padding-left: 4rem; 
            padding-right: 4rem; 
            max-width: 100%; 
        }
        .stMetric { 
            border: 1px solid #d1d5db; 
            padding: 15px; 
            border-radius: 12px; 
            background-color: white; 
        }
        div[data-testid="stMetric"] { 
            background-color: #0c0d0d; 
            border: 1px solid #5E5E5E; 
            padding: 15px; 
            border-radius: 10px;
            height: 152px;
        } 
        [data-testid="stMetricLabel"] {
            color: white !important;            
        }
        [data-testid="stMetricLabel"] p{
            font-size: 17px;
        }
        [data-testid="stMetricValue"] {
            color: white !important;
            font-weight: bold;
            font-size: 45px;
            padding:5px;
        }
        .stTabs [data-baseweb="tab-list"] button {
            margin-right: 15px; 
            padding: 10px 30px ; 
        }
        .stTabs [data-baseweb="tab-list"] button [data-testid="stMarkdownContainer"] p {
            font-size: 17px; 
        }
        </style>
    """, unsafe_allow_html=True)
    
    
    # --------------- Page Header ---------------
    st.title(f"🏢 {user_department} Queue Control")
    st.markdown("<div style='margin-bottom: 15px;'></div>", unsafe_allow_html=True)


    # --------------- Fetch Department Data ---------------
    tickets = db_session.query(Ticket).filter_by(assigned_department=user_department).all()
    data = [{
        "id": t.ticket_id, "sender": t.sender, "subject": t.subject, "body": t.body,
        "priority": t.priority, "status": t.status, "arrival_time": t.arrival_time
    } for t in tickets]
    df_raw = pd.DataFrame(data)
    if df_raw.empty:
        st.success(f"🎉 Zero items remaining in the {user_department} operational pipeline.")
        return


    # --------------- Global Sidebar Filters ---------------
    st.sidebar.header("🔍 Global Filters")    
    priorities = ["All"] + ["Critical", "High", "Medium", "Low"]
    selected_prio = st.sidebar.selectbox("Filter by Priority", priorities)
        
    # Apply Filters
    df = df_raw.copy()
    if selected_prio != "All":
        df = df[df["priority"] == selected_prio]

    date_range = st.sidebar.date_input("Date Range", value=(datetime.now() - timedelta(days=7), datetime.now()) )
    if len(date_range) == 2:
        start_date, end_date = date_range
        df["arrival_date"] = pd.to_datetime(df["arrival_time"]).dt.date
        df = df[(df["arrival_date"] >= start_date) & (df["arrival_date"] <= end_date)]
        df = df.drop(columns=["arrival_date"]) 
    elif len(date_range) == 1:
        # if user only selected a single date
        start_date = date_range[0]
        df["arrival_date"] = pd.to_datetime(df["arrival_time"]).dt.date
        df = df[df["arrival_date"] == start_date]
        df = df.drop(columns=["arrival_date"])



    # --------------- Calculated Core KPIs ---------------
    now = datetime.now()
    twenty_four_hours_ago = now - timedelta(hours=24)
    
    cnt_new = len(df_raw[df_raw["status"] == "Assigned"])
    cnt_pending = len(df_raw[df_raw["status"] == "Pending"])
    cnt_sla_breach = len(df_raw[(df_raw["status"].isin(["Assigned", "Pending"])) & (df_raw["arrival_time"] < twenty_four_hours_ago)])

    kpi1, kpi2, kpi3, kpi4 = st.columns(4, gap="medium")
    with kpi1:
        st.metric("New Unassigned", cnt_new)
    with kpi2:
        st.metric("In Progress", cnt_pending)
    with kpi3:
        st.metric(label="Department SLA Violations",
            value=cnt_sla_breach,
            delta=f"{cnt_sla_breach} Breached" if cnt_sla_breach > 0 else "0 Risk",
            delta_color="inverse" if cnt_sla_breach > 0 else "normal"
        )
    with kpi4:
        st.metric("Channel Health", "Optimal" if cnt_sla_breach == 0 else "Action Required")



    # --------------- Tabbed Layout (The Enterprise Approach) ---------------
    st.markdown("<div style='margin-bottom: 30px;'></div>", unsafe_allow_html=True)
    tab_new, tab_pending, tab_completed = st.tabs(["🆕 New / Assigned Queue", "⏳ Pending / In-Progress", "✅ Completed Registry"])

    # Create dynamic sub-tables for the tabs
    df_new = df_raw[df_raw["status"] == "Assigned"].reset_index(drop=True)
    df_pend = df_raw[df_raw["status"] == "Pending"].reset_index(drop=True)
    df_comp = df_raw[df_raw["status"] == "Completed"].reset_index(drop=True)
    
    selected_id = None
    active_lookup_df = None


    # --------------- Tab 1: Assigned Queue ---------------
    with tab_new:
        st.subheader('🆕 New / Assigned Queue')
        if not df_new.empty:
            event_new = st.dataframe(
                df_new[["id", "sender", "subject", "priority", "arrival_time"]],
                use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row", key="grid_new"
            )
            rows_new = event_new.get("selection", {}).get("rows", [])
            if rows_new:
                active_lookup_df = df_new
                selected_id = df_new.loc[rows_new[0], "id"]
        else:
            st.info("No unassigned backlog tickets found.")



    # --------------- Tab 2: Pending Tickets ---------------
    with tab_pending:
        st.subheader('⏳ Pending / In-Progress')
        if not df_pend.empty:
            event_pend = st.dataframe(
                df_pend[["id", "sender", "subject", "priority", "arrival_time"]],
                use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row", key="grid_pend"
            )
            rows_pend = event_pend.get("selection", {}).get("rows", [])
            if rows_pend:
                active_lookup_df = df_pend
                selected_id = df_pend.loc[rows_pend[0], "id"]
        else:
            st.info("No active pending tickets on workspace.")



    # --------------- Tab 3: Completed Tickets ---------------
    with tab_completed:
        st.subheader('✅ Completed Registry')
        if not df_comp.empty:
            st.dataframe(
                df_comp[["id", "sender", "subject", "priority", "arrival_time"]],
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No tickets closed during this monitoring sequence.")



    # --------------- 4. Integrated Agent Action Center ---------------
    if selected_id and active_lookup_df is not None:
        # Cast tracking IDs cleanly to prevent type evaluation drops
        try:
            db_target_id = int(selected_id)
        except ValueError:
            db_target_id = str(selected_id)

        target_ticket = db_session.query(Ticket).filter(Ticket.ticket_id == db_target_id).first()

        if target_ticket is not None:
            st.markdown("---")
            st.subheader(f"⚡ Processing Unit: Ticket #{selected_id}")
            
            # Isolated key tracking string prevents frame context collision bugs
            ui_suffix = f"__dept_action_{selected_id}"

            st.info(f"**From:** {target_ticket.sender} | **Subject:** {target_ticket.subject}")
            st.text_area("Inbound Message Body Payload", value=target_ticket.body, height=140, disabled=True, key=f"body_{ui_suffix}")

            col_action, col_reassign = st.columns(2)

            with col_action:
                st.markdown("#### 📝 Workflow Management")
                next_status = st.selectbox("Assign State Token:", ["Pending", "Completed"], key=f"status_{ui_suffix}")
                reason = st.text_area("Resolution Narrative / CRM Log Entries:", placeholder="Provide details to append onto the response pipeline...", key=f"notes_{ui_suffix}")
                
                if st.button("Commit Status Execution", type="primary", key=f"commit_{ui_suffix}"):
                    target_ticket.status = next_status
                    if next_status == "Completed":
                        target_ticket.completion_time = datetime.now()
                        target_ticket.resolution_notes = reason
                        sent = send_resolution_email(target_ticket.sender, target_ticket.subject, reason)
                        if sent:
                            st.toast(f"📧 Resolution email sent to {target_ticket.sender}!", icon="✨")
                        else:
                            st.toast("Ticket completed; email logged/simulated (check SMTP config).",icon="📝",)                        
                    db_session.commit()
                    st.success(f"Ticket context #{selected_id} updated successfully.")
                    st.rerun()

            with col_reassign:
                st.markdown("#### 🔀 AI Routing Discrepancy (Escalation)")
                departments = ["Technical Support", "Billing & Payments", "Human Resources", "Sales"]
                destinations = [d for d in departments if d != user_department]
                wrong_dept_target = st.selectbox("Redirect Destination Pipeline:", destinations, key=f"target_{ui_suffix}")
                
                if st.button("Bounce Assignment", key=f"bounce_{ui_suffix}"):
                    fb_entry = Feedback(
                        ticket_id=target_ticket.ticket_id,
                        ai_predicted_dept=user_department,
                        human_corrected_dept=wrong_dept_target,
                        reward_score=-1.0
                    )
                    db_session.add(fb_entry)
                    
                    target_ticket.assigned_department = wrong_dept_target
                    target_ticket.status = "Assigned"
                    db_session.commit()
                    
                    def trigger_retrain_in_background():
                        worker = threading.Thread(target=execute_live_reinforcement_tuning, daemon=True)
                        worker.start()
                    
                    trigger_retrain_in_background()
                    
                    st.toast(f"Negative feedback weight cached. Ticket reassigned to {wrong_dept_target}.", icon="🤖")
                    st.rerun()
    else:
        st.markdown("---")
        st.info("💡 **Agent Helpdesk:** Click and select an active row inside either the 'New' or 'Pending' queue tables above to load execution controls.")