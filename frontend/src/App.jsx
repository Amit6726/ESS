
import { useEffect, useMemo, useState } from "react";
import "./App.css";

const API = "/api/v1";

async function apiRequest(url, options = {}) {
  const response = await fetch(url, options);

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "API request failed");
  }

  return data;
}

function App() {
  const [meetings, setMeetings] = useState([]);
  const [summary, setSummary] = useState({});
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [selectedMeeting, setSelectedMeeting] = useState(null);

  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [error, setError] = useState("");
  const [lastSync, setLastSync] = useState(null);

  async function loadDashboard() {
    const [meetingData, summaryData] = await Promise.all([
      apiRequest(`${API}/meetings`),
      apiRequest(`${API}/summary`),
    ]);

    setMeetings(meetingData.meetings || []);
    setSummary(summaryData);
  }

  useEffect(() => {
    loadDashboard()
      .catch((err) => setError(err.message))
      .finally(() => setInitialLoading(false));
  }, []);

  async function handleSync() {
    setLoading(true);
    setError("");

    try {
      await apiRequest(`${API}/sync`, {
        method: "POST",
      });

      await loadDashboard();

      setLastSync(new Date().toLocaleString());
      setSelectedMeeting(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const filteredMeetings = useMemo(() => {
    return meetings.filter((meeting) => {
      const title =
        meeting.crm?.title ||
        meeting.calendar?.title ||
        "";

      const sourceId = meeting.id || "";

      const matchesSearch = `${title} ${sourceId}`
        .toLowerCase()
        .includes(search.toLowerCase());

      const matchesStatus =
        status === "all" ||
        meeting.match_status === status;

      return matchesSearch && matchesStatus;
    });
  }, [meetings, search, status]);

  function getMeetingTitle(meeting) {
    return (
      meeting.crm?.title ||
      meeting.calendar?.title ||
      "Untitled meeting"
    );
  }

  function formatValue(value) {
    if (value === null || value === undefined) {
      return "-";
    }

    if (typeof value === "object") {
      return JSON.stringify(value);
    }

    return String(value);
  }

  if (initialLoading) {
    return (
      <div className="loading-screen">
        Loading Event Sync Service...
      </div>
    );
  }

  return (
    <div className="app-container">
      <header className="topbar">
        <div>
          <h1>Event Sync Service</h1>
          <p>CRM and Calendar Reconciliation Dashboard</p>
        </div>

        <button
          className="primary-button"
          onClick={handleSync}
          disabled={loading}
        >
          {loading ? "Synchronizing..." : "Sync Events"}
        </button>
      </header>

      {error && (
        <div className="error-message">
          {error}
        </div>
      )}

      {lastSync && (
        <p className="last-sync">
          Last synchronized: {lastSync}
        </p>
      )}

      <section className="stats-grid">
        <StatCard
          title="CRM Events"
          value={summary.total_crm}
        />

        <StatCard
          title="Calendar Events"
          value={summary.total_calendar}
        />

        <StatCard
          title="Matched"
          value={summary.matched}
        />

        <StatCard
          title="Unmatched CRM"
          value={summary.unmatched_crm}
        />

        <StatCard
          title="Unmatched Calendar"
          value={summary.unmatched_calendar}
        />

        <StatCard
          title="Conflicts"
          value={summary.conflicts}
        />

        <StatCard
          title="Needs Review"
          value={summary.needs_review}
        />
      </section>

      <section className="panel">
        <div className="section-header">
          <div>
            <h2>Meetings</h2>
            <p>{filteredMeetings.length} meetings found</p>
          </div>
        </div>

        <div className="filters">
          <input
            type="text"
            placeholder="Search by meeting title or ID..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />

          <select
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="all">All statuses</option>
            <option value="strong_match">Strong Match</option>
            <option value="probable_match">Probable Match</option>
            <option value="needs_review">Needs Review</option>
            <option value="unmatched_crm">Unmatched CRM</option>
            <option value="unmatched_calendar">
              Unmatched Calendar
            </option>
          </select>
        </div>

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Meeting</th>
                <th>Source ID</th>
                <th>Status</th>
                <th>Confidence</th>
                <th>Conflicts</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {filteredMeetings.map((meeting) => (
                <tr key={meeting.id}>
                  <td>{getMeetingTitle(meeting)}</td>
                  <td>{meeting.id}</td>

                  <td>
                    <span
                      className={`status ${meeting.match_status}`}
                    >
                      {meeting.match_status.replaceAll("_", " ")}
                    </span>
                  </td>

                  <td>
                    {Math.round(
                      (meeting.confidence || 0) * 100
                    )}%
                  </td>

                  <td>
                    {meeting.conflicts?.length || 0}
                  </td>

                  <td>
                    <button
                      className="secondary-button"
                      onClick={() => setSelectedMeeting(meeting)}
                    >
                      View Details
                    </button>
                  </td>
                </tr>
              ))}

              {filteredMeetings.length === 0 && (
                <tr>
                  <td colSpan="6" className="empty-state">
                    No meetings found. Run synchronization first.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {selectedMeeting && (
        <section className="panel details-panel">
          <div className="section-header">
            <div>
              <h2>{getMeetingTitle(selectedMeeting)}</h2>
              <p>Meeting ID: {selectedMeeting.id}</p>
            </div>

            <button
              className="secondary-button"
              onClick={() => setSelectedMeeting(null)}
            >
              Close
            </button>
          </div>

          <div className="details-grid">
            <div>
              <h3>CRM Record</h3>
              <pre>
                {JSON.stringify(
                  selectedMeeting.crm,
                  null,
                  2
                ) || "No CRM record"}
              </pre>
            </div>

            <div>
              <h3>Calendar Record</h3>
              <pre>
                {JSON.stringify(
                  selectedMeeting.calendar,
                  null,
                  2
                ) || "No Calendar record"}
              </pre>
            </div>
          </div>

          <h3>Conflict Details</h3>

          {selectedMeeting.conflicts?.length > 0 ? (
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Field</th>
                    <th>CRM Value</th>
                    <th>Calendar Value</th>
                    <th>Resolution</th>
                  </tr>
                </thead>

                <tbody>
                  {selectedMeeting.conflicts.map(
                    (conflict, index) => (
                      <tr key={`${conflict.field}-${index}`}>
                        <td>{conflict.field}</td>
                        <td>{formatValue(conflict.crm_value)}</td>
                        <td>
                          {formatValue(conflict.calendar_value)}
                        </td>
                        <td>{conflict.resolution}</td>
                      </tr>
                    )
                  )}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="empty-state">
              No conflicts detected.
            </p>
          )}

          <h3>Field Provenance</h3>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Field</th>
                  <th>CRM Value</th>
                  <th>Calendar Value</th>
                  <th>Selected Source</th>
                </tr>
              </thead>

              <tbody>
                {Object.entries(
                  selectedMeeting.provenance || {}
                ).map(([field, item]) => (
                  <tr key={field}>
                    <td>{field}</td>
                    <td>{formatValue(item.values?.CRM)}</td>
                    <td>
                      {formatValue(item.values?.CALENDAR)}
                    </td>
                    <td>{item.selected_source || "None"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}

function StatCard({ title, value }) {
  return (
    <div className="stat-card">
      <p>{title}</p>
      <h2>{value ?? 0}</h2>
    </div>
  );
}

export default App;
