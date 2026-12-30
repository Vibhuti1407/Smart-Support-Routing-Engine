import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from app.components.charts import render_analytics_dashboard
import threading
from ai_engine.live_retrain import execute_live_reinforcement_tuning

def render_manager_view(db_session, Ticket, Feedback):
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
    
    
    # --------------- Page Header & Styling ---------------
    st.title("👨🏻‍💼 Executive Manager Dashboard")
    st.markdown("<div style='margin-bottom: 15px;'></div>", unsafe_allow_html=True)
    
        
    # --------------- Fetch data from DB ---------------
    tickets = db_session.query(Ticket).all()
    data = [{
        "id": t.ticket_id, "sender": t.sender, "subject": t.subject, "body": t.body,
        "assigned_department": t.assigned_department, "priority": t.priority,
        "status": t.status, "arrival_time": t.arrival_time
    } for t in tickets]
    df_raw = pd.DataFrame(data)
    if df_raw.empty:
        st.info("No tickets currently logged in the database.")
        return


    # --------------- Global Sidebar Filters ---------------
    st.sidebar.header("🔍 Global Filters")    
    departments = ["All"] + ["Technical Support", "Returns & Warehouse", "Logistics", "Billing & Finance", "Sales"]
    selected_dept = st.sidebar.selectbox("Filter by Department", departments)    
    priorities = ["All"] + ["Critical", "High", "Medium", "Low"]
    selected_prio = st.sidebar.selectbox("Filter by Priority", priorities)
        
    # Apply Filters
    df = df_raw.copy()
    if selected_dept != "All":
        df = df[df["assigned_department"] == selected_dept]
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


    # --------------- Calculated Core Metrics ---------------
    now = datetime.now()
    twenty_four_hours_ago = now - timedelta(hours=24)
    
    active_statuses = ["Assigned", "Pending"]
    total_processed = len(df)
    active_count = len(df[df["status"].isin(active_statuses)])
    
    # SLA calculation against filtered dataset
    sla_breaches = df[(df["status"].isin(active_statuses)) & (df["arrival_time"] < twenty_four_hours_ago)]
    sla_count = len(sla_breaches)
    
    total_feedbacks = db_session.query(Feedback).count()
    if total_processed > 0:
        # Assuming each feedback entry represents a misrouted ticket correction
        accuracy_val = max(0.0, ((total_processed - total_feedbacks) / total_processed) * 100)
        accuracy_str = f"{accuracy_val:.1f}%"
    else:
        accuracy_str = "0.0%"

    # High-level summary metrics
    m1, m2, m3, m4 = st.columns(4, gap="medium")
    with m1:
        st.metric("Total Tickets Processed", total_processed)
    with m2:
        st.metric("Active Queue (Pending/Assigned)", active_count)
    with m3:
        # Real managers need visual flags for risk items
        st.metric(
            label="SLA Breaches (>24h)", 
            value=sla_count, 
            delta=f"{sla_count} Critical" if sla_count > 0 else "0 Risk",
            delta_color="inverse" if sla_count > 0 else "normal"
        )
    with m4:
        st.metric("AI Routing Accuracy", accuracy_str, delta="+1.4% MoM")

    # Dynamic Alert Banner for Critical Issues
    if sla_count > 0:
        st.error(f"🚨 **Action Required:** {sla_count} active tickets have breached the 24-hour SLA window.")



    # --------------- Tabbed Layout (The Enterprise Approach) ---------------
    st.markdown("<div style='margin-bottom: 30px;'></div>", unsafe_allow_html=True)
    tab_analytics, tab_queue, tab_ai_override = st.tabs([
        "📈 Analytics & Insights", 
        "📋 Ticket Explorer", 
        "✨ AI Routing & Feedback Loop"
    ])



    # --------------- Tab 1: Analytics ---------------
    with tab_analytics:
        st.subheader("📊 Performance & Distribution Analytics")
        if not df.empty:
            render_analytics_dashboard(df)
        else:
            st.warning("No data matching current filters to render charts.")



    # --------------- Tab 2: Ticket Explorer ---------------
    with tab_queue:
        st.subheader("Operational Ticket Queue")
        status_filter = st.multiselect("Status Filter:", ["Assigned", "Pending", "Completed"], default=["Assigned", "Pending"])        
        display_df = df[df["status"].isin(status_filter)] if status_filter else df
        if not display_df.empty:
            st.dataframe(
                display_df[["id", "sender", "subject", "assigned_department", "priority", "status", "arrival_time"]],
                width='stretch',
                hide_index=True
            )
        else:
            st.info("No tickets match the selected status filter.")



    # --------------- Tab 3: AI Feedback Loop ---------------
    with tab_ai_override:
        st.subheader("🛠️ Model Re-alignment & Routing Intervention")        
        active_df = df[df["status"].str.title() != "Completed"]
        lookup_df = active_df[["id", "subject", "assigned_department", "priority"]].reset_index(drop=True)
        
        if lookup_df.empty:
            st.info("All tickets are currently completed! No active tickets in the queue.")
        else:
            st.write("#### Select Ticket from Active Queue")
            # display a slimmed down dataframe with row selection enabled
            event = st.dataframe(lookup_df, use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row")
            selected_row = event.get("selection", {}).get("rows", [])

            if selected_row:
                row_index = selected_row[0]
                raw_id = lookup_df.loc[row_index, "id"]                
                try:
                    selected_id = int(raw_id)
                except ValueError:
                    selected_id = str(raw_id)                
                
                target_ticket = db_session.query(Ticket).filter(Ticket.ticket_id==selected_id).first()
                if target_ticket is not None:
                    unique_suffix = f"__override_{selected_id}"
                    with st.expander(f"⚙️ Modifying Ticket #{selected_id}: {target_ticket.subject}", expanded=True):
                        st.text_area("Original Text Payload", value=target_ticket.body, disabled=True, height=150)
                        
                        col_dept, col_prio = st.columns(2)
                        with col_dept:
                            all_depts = ["Technical Support", "Billing & Finance", "Return & Warehouse","Logistics","Return & Warehouse", "Sales"]
                            # current_dept_idx = all_depts.index(target_ticket.assigned_department) if target_ticket.assigned_department in all_depts else 0
                            depts_list = [d for d in all_depts if d != target_ticket.assigned_department]
                            new_dept = st.selectbox("Reassign Department Pipeline:", depts_list, index=0)
                        with col_prio:
                            prios_list = ["Critical", "High", "Medium", "Low"] 
                            current_prio_idx = prios_list.index(target_ticket.priority) if target_ticket.priority in prios_list else 0
                            new_prio = st.selectbox("Override Priority Level:", prios_list, index=current_prio_idx)

                        if st.button("Commit Human Override & Train AI", type="primary", key=f"btn_{unique_suffix}"):
                            dept_changed = target_ticket.assigned_department != new_dept
                            if dept_changed:
                                fb_entry = Feedback(
                                    ticket_id=target_ticket.ticket_id,
                                    ai_predicted_dept=target_ticket.assigned_department,
                                    human_corrected_dept=new_dept,
                                    reward_score=-1.0
                                )
                                db_session.add(fb_entry)
                            
                            target_ticket.assigned_department = new_dept
                            target_ticket.priority = new_prio
                            db_session.commit()
                            
                            if dept_changed:
                                def trigger_retrain_in_background():
                                    worker = threading.Thread(target=execute_live_reinforcement_tuning, daemon=True)
                                    worker.start()
                                
                                trigger_retrain_in_background()
                            
                            st.toast(f"Ticket #{selected_id} updated. Penalty reward pushed to training stack.", icon="🚀")
                            st.rerun()
                else:
                    st.warning("⚠️ The selected ticket could not be fetched from the active database session. It may have been updated or removed.")
                
