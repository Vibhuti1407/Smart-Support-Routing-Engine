import streamlit as st
import plotly.express as px

def render_analytics_dashboard(df):    
    if df.empty:
        st.info("No data available to generate charts.")
        return

    col1, col2, col3 = st.columns([4.5,2,4.5])

    with col1:
        st.write("#### Ticket Volume by Department & Status")
        
        dept_counts = df.groupby(["assigned_department", "status"]).size().reset_index(name="count")
        fig_dept = px.bar(dept_counts, x="assigned_department", y="count", color="status",
            text="count",  # Display exact counts on top of bars
            barmode="stack",
            labels={"assigned_department": "Department", "count": "Tickets", "status": "Status"},
            color_discrete_map={"Assigned": "#0151A7", "Pending": "#F97316", "Completed": "#4D7C0F"}
        )
        
        fig_dept.update_layout(height=350, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=10, t=20, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.15, xanchor="right", x=1, font=dict(color="white") )
        )
        
        fig_dept.update_yaxes( dtick=1, 
            title_font=dict(color='white'),
            tickfont=dict(color='white'),
            showgrid=True,
            gridcolor='#333333'
        )
        fig_dept.update_xaxes( title_font=dict(color='white'), tickfont=dict(color='white') )
        st.plotly_chart(fig_dept, use_container_width=True)

  
    with col3:
        st.write("#### Priority Distribution")
        # Calculate priority value counts
        priority_counts = df["priority"].value_counts().reset_index()
        priority_counts.columns = ["priority", "count"]

        # Donut chart configuration
        fig_pie = px.pie( priority_counts, values="count", names="priority", 
            hole=0.5,  # Creates the donut style
            color="priority",
            color_discrete_map={
                "Low": "#4D7C0F",        # Muted Green
                "Medium": "#EAB308",     # Yellow/Amber
                "High": "#F97316",       # Orange
                "Critical": "#EF4444"    # Red
            }
        )

        # Display values directly on the chart segments
        fig_pie.update_traces(textinfo="percent+label", textposition="inside", showlegend=False, insidetextfont=dict(color="#111827") )

        # Layout adjustment for dark theme and responsiveness
        fig_pie.update_layout( height=350,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=10, t=20, b=10),
            legend=dict( orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(color="white") )
        )

        st.plotly_chart(fig_pie, use_container_width=True)