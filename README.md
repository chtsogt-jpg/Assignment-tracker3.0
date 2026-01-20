# Assignment Tracker

A Streamlit web application for tracking assignments with Moodle integration, due dates, reminders, and priority sorting.

## Features

- **Moodle Calendar Sync** - Auto-import assignments from your school's Moodle
- **Due Date Reminders** - Visual color-coded indicators:
  - 🔴 Overdue
  - 🟠 Due Today
  - 🟡 Due Soon (within 3 days)
  - 🟢 On Track
- **Priority Sorting** - Sort by High, Medium, or Low priority
- **Multiple Sort Options** - Sort by due date, priority, subject, or name
- **Filter View** - Filter by active/completed and Moodle/Manual
- **Auto-sync** - Automatically sync with Moodle on page load

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/assignment-tracker.git
cd assignment-tracker
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the app:
```bash
streamlit run app.py
```

## Moodle Setup

1. Login to your Moodle (e.g., https://online.aum.edu.mn/)
2. Go to **Calendar** → **Export calendar**
3. Select **All events** → Click **Get calendar URL**
4. Copy the URL and paste it in the app sidebar
5. Click **Sync Now**

## Usage

- **🎓** = Assignment from Moodle
- **✏️** = Manually added assignment
- Add manual assignments using the sidebar form
- Check the box to mark assignments as complete
- Enable "Auto-sync" to sync Moodle on every page load

## Tech Stack

- Python 3.8+
- Streamlit
- Pandas
- icalendar
- Requests

## License

MIT License
