import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import json
import os
import requests
from icalendar import Calendar

# Page config
st.set_page_config(
    page_title="Assignment Tracker",
    page_icon="📚",
    layout="wide"
)

# Data file paths
DATA_FILE = "assignments.json"
CONFIG_FILE = "config.json"

def load_config():
    """Load configuration (Moodle URL, etc.)"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {"moodle_calendar_url": ""}

def save_config(config):
    """Save configuration"""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

def load_assignments():
    """Load assignments from JSON file"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return []

def save_assignments(assignments):
    """Save assignments to JSON file"""
    with open(DATA_FILE, "w") as f:
        json.dump(assignments, f, indent=2)

def fetch_moodle_calendar(calendar_url):
    """Fetch and parse Moodle calendar"""
    try:
        response = requests.get(calendar_url, timeout=10)
        response.raise_for_status()
        cal = Calendar.from_ical(response.content)

        moodle_assignments = []
        for component in cal.walk():
            if component.name == "VEVENT":
                # Get event details
                summary = str(component.get('summary', ''))
                dtstart = component.get('dtstart')
                description = str(component.get('description', ''))
                uid = str(component.get('uid', ''))

                # Parse due date
                if dtstart:
                    dt = dtstart.dt
                    if hasattr(dt, 'date'):
                        due_date = dt.date()
                    else:
                        due_date = dt

                    # Extract course name from summary or description
                    course = "Moodle"
                    if " is due" in summary:
                        parts = summary.split(" is due")
                        summary = parts[0]

                    # Check if it's an assignment (Moodle typically marks these)
                    is_assignment = any(keyword in summary.lower() or keyword in description.lower()
                                       for keyword in ['assignment', 'quiz', 'submission', 'due', 'даалгавар'])

                    moodle_assignments.append({
                        "id": f"moodle_{uid}",
                        "name": summary,
                        "subject": course,
                        "due_date": due_date.strftime("%Y-%m-%d"),
                        "priority": "Medium",
                        "notes": description[:200] if description else "",
                        "completed": False,
                        "source": "moodle",
                        "moodle_uid": uid
                    })

        return moodle_assignments, None
    except requests.exceptions.RequestException as e:
        return [], f"Failed to fetch calendar: {str(e)}"
    except Exception as e:
        return [], f"Error parsing calendar: {str(e)}"

def get_status_color(due_date_str):
    """Get status color based on due date"""
    due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
    today = datetime.now().date()
    days_until = (due_date - today).days

    if days_until < 0:
        return "🔴", "Overdue", "#ff4b4b"
    elif days_until == 0:
        return "🟠", "Due Today", "#ffa500"
    elif days_until <= 3:
        return "🟡", "Due Soon", "#ffd700"
    else:
        return "🟢", "On Track", "#00cc00"

def get_priority_value(priority):
    """Convert priority to numeric value for sorting"""
    priority_map = {"High": 3, "Medium": 2, "Low": 1}
    return priority_map.get(priority, 0)

# Initialize session state
if "assignments" not in st.session_state:
    st.session_state.assignments = load_assignments()
if "config" not in st.session_state:
    st.session_state.config = load_config()
if "moodle_assignments" not in st.session_state:
    st.session_state.moodle_assignments = []

# Title
st.title("📚 Assignment Tracker")
st.markdown("Track your assignments with due dates, reminders, and Moodle sync")

# Sidebar
st.sidebar.header("🔗 Moodle Sync")

# Moodle Calendar URL input
moodle_url = st.sidebar.text_input(
    "Moodle Calendar URL",
    value=st.session_state.config.get("moodle_calendar_url", ""),
    placeholder="https://online.aum.edu.mn/calendar/export_execute.php?...",
    help="Get this from Moodle: Calendar → Export → Get URL"
)

# Save URL if changed
if moodle_url != st.session_state.config.get("moodle_calendar_url", ""):
    st.session_state.config["moodle_calendar_url"] = moodle_url
    save_config(st.session_state.config)

# Sync button
col_sync1, col_sync2 = st.sidebar.columns(2)
with col_sync1:
    if st.button("🔄 Sync Now", use_container_width=True):
        if moodle_url:
            with st.spinner("Syncing with Moodle..."):
                moodle_data, error = fetch_moodle_calendar(moodle_url)
                if error:
                    st.sidebar.error(error)
                else:
                    st.session_state.moodle_assignments = moodle_data
                    st.sidebar.success(f"Synced {len(moodle_data)} events!")
                    st.rerun()
        else:
            st.sidebar.warning("Enter Moodle calendar URL first")

with col_sync2:
    auto_sync = st.checkbox("Auto-sync", value=st.session_state.config.get("auto_sync", False))
    if auto_sync != st.session_state.config.get("auto_sync", False):
        st.session_state.config["auto_sync"] = auto_sync
        save_config(st.session_state.config)

# Auto-sync on page load
if auto_sync and moodle_url and not st.session_state.moodle_assignments:
    moodle_data, error = fetch_moodle_calendar(moodle_url)
    if not error:
        st.session_state.moodle_assignments = moodle_data

st.sidebar.divider()

# Add new assignment section
st.sidebar.header("➕ Add Manual Assignment")

with st.sidebar.form("add_assignment", clear_on_submit=True):
    name = st.text_input("Assignment Name")
    subject = st.text_input("Subject/Course")
    due_date = st.date_input("Due Date", min_value=datetime.now().date())
    priority = st.selectbox("Priority", ["High", "Medium", "Low"])
    notes = st.text_area("Notes (optional)")

    submitted = st.form_submit_button("Add Assignment", use_container_width=True)

    if submitted and name:
        new_assignment = {
            "id": f"manual_{len(st.session_state.assignments) + 1}_{datetime.now().timestamp()}",
            "name": name,
            "subject": subject,
            "due_date": due_date.strftime("%Y-%m-%d"),
            "priority": priority,
            "notes": notes,
            "completed": False,
            "source": "manual",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        st.session_state.assignments.append(new_assignment)
        save_assignments(st.session_state.assignments)
        st.sidebar.success(f"Added: {name}")
        st.rerun()

# Combine manual and Moodle assignments
all_assignments = st.session_state.assignments.copy()

# Add Moodle assignments (avoid duplicates)
existing_moodle_ids = {a.get("moodle_uid") for a in all_assignments if a.get("source") == "moodle"}
for ma in st.session_state.moodle_assignments:
    if ma.get("moodle_uid") not in existing_moodle_ids:
        all_assignments.append(ma)

# Main content - Stats
col1, col2, col3, col4 = st.columns(4)

active_assignments = [a for a in all_assignments if not a.get("completed", False)]
completed_assignments = [a for a in all_assignments if a.get("completed", False)]
overdue = [a for a in active_assignments if datetime.strptime(a["due_date"], "%Y-%m-%d").date() < datetime.now().date()]
moodle_count = len([a for a in all_assignments if a.get("source") == "moodle"])

with col1:
    st.metric("📋 Active", len(active_assignments))
with col2:
    st.metric("✅ Completed", len(completed_assignments))
with col3:
    st.metric("🔴 Overdue", len(overdue))
with col4:
    st.metric("🎓 From Moodle", moodle_count)

st.divider()

# Sorting and filtering options
col_sort1, col_sort2, col_sort3 = st.columns(3)
with col_sort1:
    sort_by = st.selectbox("Sort by", ["Due Date", "Priority", "Subject", "Name"])
with col_sort2:
    filter_status = st.selectbox("Status", ["Active", "Completed", "All"])
with col_sort3:
    filter_source = st.selectbox("Source", ["All", "Moodle Only", "Manual Only"])

# Filter assignments
if filter_status == "Active":
    display_assignments = [a for a in all_assignments if not a.get("completed", False)]
elif filter_status == "Completed":
    display_assignments = [a for a in all_assignments if a.get("completed", False)]
else:
    display_assignments = all_assignments.copy()

# Filter by source
if filter_source == "Moodle Only":
    display_assignments = [a for a in display_assignments if a.get("source") == "moodle"]
elif filter_source == "Manual Only":
    display_assignments = [a for a in display_assignments if a.get("source") == "manual"]

# Sort assignments
if sort_by == "Due Date":
    display_assignments.sort(key=lambda x: x["due_date"])
elif sort_by == "Priority":
    display_assignments.sort(key=lambda x: get_priority_value(x.get("priority", "Medium")), reverse=True)
elif sort_by == "Subject":
    display_assignments.sort(key=lambda x: x.get("subject", "").lower())
else:
    display_assignments.sort(key=lambda x: x["name"].lower())

# Display assignments
if not display_assignments:
    st.info("No assignments found. Add one manually or sync with Moodle!")
else:
    for assignment in display_assignments:
        emoji, status, color = get_status_color(assignment["due_date"])
        source_badge = "🎓" if assignment.get("source") == "moodle" else "✏️"

        with st.container():
            col_check, col_info, col_actions = st.columns([0.5, 8, 1.5])

            with col_check:
                # Only allow checking manual assignments
                if assignment.get("source") == "manual":
                    completed = st.checkbox(
                        "Done",
                        value=assignment.get("completed", False),
                        key=f"check_{assignment['id']}",
                        label_visibility="collapsed"
                    )
                    if completed != assignment.get("completed", False):
                        for a in st.session_state.assignments:
                            if a["id"] == assignment["id"]:
                                a["completed"] = completed
                        save_assignments(st.session_state.assignments)
                        st.rerun()
                else:
                    st.write(source_badge)

            with col_info:
                priority_badges = {"High": "🔥", "Medium": "⚡", "Low": "📝"}
                title_style = "text-decoration: line-through; color: gray;" if assignment.get("completed") else ""
                priority = assignment.get("priority", "Medium")

                st.markdown(f"""
                <div style="padding: 10px; border-left: 4px solid {color}; background-color: #f0f2f6; border-radius: 5px; margin-bottom: 10px;">
                    <h4 style="{title_style} margin: 0;">{emoji} {assignment['name']} {source_badge}</h4>
                    <p style="margin: 5px 0; color: #666;">
                        📖 {assignment.get('subject', 'N/A')} |
                        📅 {assignment['due_date']} ({status}) |
                        {priority_badges.get(priority, '📝')} {priority} Priority
                    </p>
                    {f"<p style='margin: 5px 0; font-size: 0.9em;'>📝 {assignment['notes']}</p>" if assignment.get('notes') else ""}
                </div>
                """, unsafe_allow_html=True)

            with col_actions:
                if assignment.get("source") == "manual":
                    if st.button("🗑️", key=f"del_{assignment['id']}", help="Delete"):
                        st.session_state.assignments = [a for a in st.session_state.assignments if a["id"] != assignment["id"]]
                        save_assignments(st.session_state.assignments)
                        st.rerun()

# Reminders section
st.divider()
st.subheader("⏰ Upcoming Reminders")

upcoming = [a for a in active_assignments if not a.get("completed", False)]
upcoming.sort(key=lambda x: x["due_date"])

if upcoming:
    for assignment in upcoming[:5]:
        emoji, status, color = get_status_color(assignment["due_date"])
        source_badge = "🎓" if assignment.get("source") == "moodle" else "✏️"
        due_date = datetime.strptime(assignment["due_date"], "%Y-%m-%d").date()
        days_until = (due_date - datetime.now().date()).days

        if days_until < 0:
            reminder_text = f"**OVERDUE by {abs(days_until)} day(s)!**"
        elif days_until == 0:
            reminder_text = "**Due TODAY!**"
        elif days_until == 1:
            reminder_text = "Due tomorrow"
        else:
            reminder_text = f"Due in {days_until} days"

        st.markdown(f"{emoji} {source_badge} **{assignment['name']}** ({assignment.get('subject', 'N/A')}) - {reminder_text}")
else:
    st.success("No upcoming assignments!")

# Footer
st.divider()
col_foot1, col_foot2 = st.columns(2)
with col_foot1:
    st.caption("Assignment Tracker | Built with Streamlit")
with col_foot2:
    st.caption("🎓 = Moodle | ✏️ = Manual")
